import os
import json
import math
import urllib.parse
import subprocess
import tempfile
import httpx

from shared.llm_router import call_llm
from worker.media_router import synthesize

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

ASS_COLORS = {
    "Жёлтый": "&H0000FFFF",
    "Белый": "&H00FFFFFF",
    "Зелёный": "&H0000FF00",
    "Красный": "&H000000FF",
    "Голубой": "&H00FFFF00",
    "Натуральный": "&H00E8E8E8",
}


def _sb_headers():
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
    }


def update_progress(task_id: int, text: str):
    print(f"[#{task_id}] {text}")
    try:
        httpx.patch(
            f"{SUPABASE_URL}/rest/v1/tasks?id=eq.{task_id}",
            headers=_sb_headers(),
            json={"progress": text[:200]},
            timeout=10,
        )
    except Exception:
        pass


def _send_msg(chat_id: int, text: str):
    try:
        httpx.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data={"chat_id": chat_id, "text": text[:4000]},
            timeout=30,
        )
    except Exception as e:
        print("send_msg error:", e)


def _download_tg_file(file_id: str, out_path: str) -> bool:
    r = httpx.get(
        f"https://api.telegram.org/bot{BOT_TOKEN}/getFile",
        params={"file_id": file_id}, timeout=30
    )
    if r.status_code >= 400:
        return False
    path = r.json().get("result", {}).get("file_path")
    if not path:
        return False
    r2 = httpx.get(f"https://api.telegram.org/file/bot{BOT_TOKEN}/{path}", timeout=60)
    if r2.status_code >= 400:
        return False
    with open(out_path, "wb") as f:
        f.write(r2.content)
    return True


def _download_img(prompt: str, out_path: str, cartoon: bool = False):
    if cartoon:
        prompt = prompt + ", cute 2D cartoon style, vibrant colors, clean lines, animation keyframe"
    try:
        url = (
            f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}"
            f"?width=1080&height=1920&model=flux&nologo=true"
        )
        r = httpx.get(url, timeout=120)
        r.raise_for_status()
        with open(out_path, "wb") as f:
            f.write(r.content)
    except Exception as e:
        print("Image download failed, fallback:", e)
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0x1e293b:s=1080x1920", "-frames:v", "1", out_path],
            check=True,
        )


def _audio_duration(path: str) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ]).decode().strip()
    return float(out)


def _make_scene_video(img_path: str, audio_path: str, out_mp4: str, duration: float):
    dur = max(1.5, duration)
    frames = max(25, int(math.ceil(dur * 25)))
    filter_complex = (
        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        f"crop=1080:1920,boxblur=20:5,"
        f"zoompan=z='min(zoom+0.0006,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={frames}:s=1080x1920:fps=25[bg];"
        f"[1:v]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1,format=yuv420p[v]"
    )
    subprocess.run([
        "ffmpeg", "-y",
        "-i", img_path,
        "-loop", "1", "-i", img_path,
        "-i", audio_path,
        "-filter_complex", filter_complex,
        "-map", "[v]", "-map", "2:a",
        "-t", f"{dur:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "25",
        "-c:a", "aac", "-b:a", "160k",
        "-shortest", out_mp4
    ], check=True)


def _ass_time(t: float) -> str:
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    cs = int(round((t - int(t)) * 100))
    if cs == 100:
        s += 1
        cs = 0
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _write_ass(scenes_with_dur, ass_path: str, color_name: str):
    primary = ASS_COLORS.get(color_name, "&H0000FFFF")
    header = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,DejaVu Sans,58,{primary},&H000000FF,&H00000000,&H64000000,"
        "-1,0,0,0,100,100,0,0,1,3,1,2,60,60,150,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines = []
    cur_t = 0.0
    for text, dur in scenes_with_dur:
        words = (text or "").replace("\n", " ").split()
        if not words:
            cur_t += dur
            continue
        chunks, cur = [], []
        for w in words:
            if sum(len(x) for x in cur) + len(w) + len(cur) > 36 and cur:
                chunks.append(" ".join(cur))
                cur = [w]
            else:
                cur.append(w)
        if cur:
            chunks.append(" ".join(cur))
        total_len = sum(len(c) for c in chunks) or 1
        t = cur_t
        for c in chunks:
            cdur = dur * (len(c) / total_len)
            safe = c.replace("\\", "\\\\").replace("{", "(").replace("}", ")")
            lines.append(
                f"Dialogue: 0,{_ass_time(t)},{_ass_time(t + cdur)},Default,,0,0,0,,{safe}"
            )
            t += cdur
        cur_t += dur
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(lines) + "\n")


def _parse_scenes(raw: str, topic: str, n: int, cartoon: bool, duration_sec: int):
    try:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        data = json.loads(raw[start:end])
        scenes = data.get("scenes")
        if isinstance(scenes, list) and scenes:
            out = []
            for sc in scenes[:n]:
                if isinstance(sc, dict) and sc.get("text"):
                    out.append({
                        "text": str(sc.get("text")).strip(),
                        "image": str(sc.get("image") or f"cinematic photo about {topic}").strip()
                    })
            if out:
                return out, str(data.get("title") or topic).strip()
    except Exception as e:
        print("LLM JSON parse error:", e)

    n = max(1, n)
    style = "cute cartoon animation" if cartoon else "cinematic"
    out = []
    for i in range(n):
        out.append({
            "text": f"Сцена {i+1}. {topic}. Это история, которая захватывает с первых секунд и держит внимание до конца.",
            "image": f"{style} scene about {topic}, high detail, dramatic lighting, vertical composition"
        })
    return out, topic


def _concat_scenes(scene_files, out_path: str, tmpdir: str):
    listfile = os.path.join(tmpdir, "concat.txt")
    with open(listfile, "w", encoding="utf-8") as f:
        for p in scene_files:
            f.write(f"file '{p}'\n")
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listfile,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-c:a", "aac", "-b:a", "160k", out_path
    ], check=True)


def _apply_unique(in_path: str, out_path: str, settings: dict):
    unique = bool(settings.get("unique", True))
    if not unique:
        subprocess.run(["ffmpeg", "-y", "-i", in_path, "-c", "copy", "-map_metadata", "-1", out_path], check=True)
        return
    subprocess.run([
        "ffmpeg", "-y", "-i", in_path,
        "-vf", "hflip,eq=brightness=0.01:saturation=1.03",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-c:a", "copy", "-map_metadata", "-1", out_path
    ], check=True)


def _burn_subs_hook(in_path: str, out_path: str, tmpdir: str, settings: dict, title: str):
    ass_path = os.path.join(tmpdir, "subs.ass")
    vf_parts = []
    if settings.get("subs", True) and os.path.exists(ass_path):
        vf_parts.append(f"ass='{ass_path}'")

    if settings.get("hook", True) and title:
        safe = title.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace("%", "\\%")
        vf_parts.append(
            f"drawtext=text='{safe}':x=(w-text_w)/2:y=110:fontsize=44:fontcolor=yellow:"
            f"box=1:boxcolor=black@0.65:boxborderw=12:enable='between(t,0,3)'"
        )

    if not vf_parts:
        subprocess.run(["ffmpeg", "-y", "-i", in_path, "-c", "copy", out_path], check=True)
        return

    vf = ",".join(vf_parts)
    try:
        subprocess.run([
            "ffmpeg", "-y", "-i", in_path,
            "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
            "-c:a", "copy", out_path
        ], check=True)
        print("[VIDEO] Subs/hook applied:", vf)
    except Exception as e:
        print("Subs/hook burn failed, fallback:", e)
        subprocess.run(["ffmpeg", "-y", "-i", in_path, "-c", "copy", out_path], check=True)


def _add_progress(in_path: str, out_path: str, total_dur: float):
    dur = max(1.0, total_dur)
    subprocess.run([
        "ffmpeg", "-y",
        "-i", in_path,
        "-f", "lavfi", "-i", "color=c=yellow@0.85:s=1080x14",
        "-filter_complex", f"[0:v][1:v]overlay=x='-W+W*t/{dur:.3f}':y=H-14:shortest=1[v]",
        "-map", "[v]", "-map", "0:a",
        "-t", f"{dur:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-c:a", "copy", out_path
    ], check=True)


def _add_ad(in_path: str, out_path: str, tmpdir: str, settings: dict, total_dur: float):
    if not settings.get("ad", False):
        subprocess.run(["ffmpeg", "-y", "-i", in_path, "-c", "copy", out_path], check=True)
        return

    ad_file_id = settings.get("ad_file_id")
    ad_text = (settings.get("ad_text") or "").strip()
    ad_position = settings.get("ad_position", "corner")
    ad_dur = int(settings.get("ad_duration", 5) or 5)
    ad_opacity = int(settings.get("ad_opacity", 100) or 100) / 100.0
    ad_type = settings.get("ad_type", "photo")

    if settings.get("ad_preroll", False):
        start = 0.0
        end = min(total_dur, float(ad_dur))
    elif settings.get("ad_postroll", False):
        end = total_dur
        start = max(0.0, total_dur - ad_dur)
    else:
        start = max(0.0, total_dur / 2 - ad_dur / 2)
        end = min(total_dur, start + ad_dur)

    pos_map = {
        "corner": "W-w-24:H-h-90",
        "center": "(W-w)/2:(H-h)/2",
        "top": "(W-w)/2:90",
        "bottom": "(W-w)/2:H-h-90",
    }
    xy = pos_map.get(ad_position, pos_map["corner"])

    ad_path = None
    if ad_file_id:
        ext = "mp4" if ad_type == "video" else "png"
        candidate = os.path.join(tmpdir, f"ad_banner.{ext}")
        if _download_tg_file(ad_file_id, candidate):
            ad_path = candidate

    vf_extra = []
    if ad_text:
        safe = ad_text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace("%", "\\%")
        vf_extra.append(
            f"drawtext=text='{safe}':x=(w-text_w)/2:y=h-140:"
            f"fontsize=36:fontcolor=white:box=1:boxcolor=black@0.65:boxborderw=10"
        )

    if not ad_path and not vf_extra:
        subprocess.run(["ffmpeg", "-y", "-i", in_path, "-c", "copy", out_path], check=True)
        return

    try:
        if ad_path and ad_type == "video":
            cmd = [
                "ffmpeg", "-y",
                "-i", in_path,
                "-stream_loop", "-1", "-i", ad_path,
                "-filter_complex",
                f"[1:v]scale=300:-1,format=rgba,colorchannelmixer=aa={ad_opacity}[ad];"
                f"[0:v][ad]overlay={xy}:enable='between(t,{start:.2f},{end:.2f})':shortest=1[v0]"
                + (f";[v0]{','.join(vf_extra)}[v]" if vf_extra else ""),
                "-map", "[v]" if vf_extra else "[v0]", "-map", "0:a",
                "-t", f"{total_dur:.3f}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                "-c:a", "copy", out_path
            ]
            subprocess.run(cmd, check=True)
        elif ad_path:
            cmd = [
                "ffmpeg", "-y",
                "-i", in_path,
                "-loop", "1", "-i", ad_path,
                "-filter_complex",
                f"[1:v]scale=300:-1,format=rgba,colorchannelmixer=aa={ad_opacity}[ad];"
                f"[0:v][ad]overlay={xy}:enable='between(t,{start:.2f},{end:.2f})':shortest=1[v0]"
                + (f";[v0]{','.join(vf_extra)}[v]" if vf_extra else ""),
                "-map", "[v]" if vf_extra else "[v0]", "-map", "0:a",
                "-t", f"{total_dur:.3f}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                "-c:a", "copy", out_path
            ]
            subprocess.run(cmd, check=True)
        else:
            subprocess.run([
                "ffmpeg", "-y", "-i", in_path,
                "-vf", ",".join(vf_extra),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                "-c:a", "copy", out_path
            ], check=True)
    except Exception as e:
        print("Ad pass failed, skip:", e)
        subprocess.run(["ffmpeg", "-y", "-i", in_path, "-c", "copy", out_path], check=True)


def _make_thumbnail(video_path: str, out_jpg: str, title: str, tmpdir: str):
    raw = os.path.join(tmpdir, "thumb_raw.jpg")
    subprocess.run(["ffmpeg", "-y", "-ss", "1.0", "-i", video_path, "-frames:v", "1", raw], check=True)
    safe = title.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace("%", "\\%")
    try:
        subprocess.run([
            "ffmpeg", "-y", "-i", raw,
            "-vf",
            f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            f"drawtext=text='{safe}':x=(w-text_w)/2:y=140:fontsize=68:fontcolor=yellow:"
            f"box=1:boxcolor=black@0.7:boxborderw=18",
            "-frames:v", "1", out_jpg
        ], check=True)
    except Exception as e:
        print("Thumbnail text draw failed, use raw frame:", e)
        os.replace(raw, out_jpg)


def _send_photo(chat_id: int, path: str, caption: str = ""):
    try:
        with open(path, "rb") as f:
            httpx.post(
                f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto",
                data={"chat_id": chat_id, "caption": caption[:1000]},
                files={"photo": f},
                timeout=120,
            )
    except Exception as e:
        print("send_photo error:", e)


def _send_video(chat_id: int, path: str, caption: str = ""):
    size_mb = os.path.getsize(path) / (1024 * 1024)
    send_path = path
    if size_mb > 44.0:
        small = path.replace(".mp4", "_small.mp4")
        subprocess.run([
            "ffmpeg", "-y", "-i", path,
            "-vf", "scale=-2:720",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "29",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", small
        ], check=True)
        if os.path.exists(small):
            send_path = small
    with open(send_path, "rb") as f:
        httpx.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendVideo",
            data={"chat_id": chat_id, "caption": caption[:1000]},
            files={"video": f},
            timeout=300,
        )


def render_clip(task: dict) -> str:
    user_id = task["user_id"]
    payload = task["payload"]
    topic = payload.get("topic", "интересный факт")
    settings = payload.get("settings", {})
    cartoon = task.get("mode") == "cartoon" or task.get("type") == "cartoon"
    cartoon_style = settings.get("cartoon_style", "Pixar 3D")

    duration_sec = int(settings.get("duration_sec") or 60)
    duration_sec = max(5, min(1800, duration_sec))

    scenes_n = int(settings.get("clips") or max(1, (duration_sec + 9) // 10))
    scenes_n = max(1, min(60, scenes_n))

    auto_mode = bool(payload.get("auto")) or str(topic).upper() == "AUTO"

    update_progress(task["id"], "Пишу сценарий...")
    _send_msg(
        user_id,
        f"⚙️ Взял задачу #{task['id']} ({'мультик' if cartoon else 'клип'}). "
        f"{'🤖 Сам выбираю трендовую тему...' if auto_mode else f'Тема: «{topic}».'} Пишу сценарий..."
    )

    if auto_mode:
        prompt = (
            "Ты вирусный продюсер Shorts/TikTok. Проанализируй, какие темы сейчас максимально популярны "
            "(интригующие факты, тайны, неожиданные повороты, лайфхаки, фантастика, милые животные, исторические загадки). "
            "Сам выбери самую цепляющую идею и придумай заголовок.\n"
            f"Сделай ровно {scenes_n} сцен. Общая длительность озвучки примерно {duration_sec} секунд.\n"
            "Каждая сцена: 2-3 предложения для озвучки (20-35 слов) и подробный английский промпт для картинки.\n"
            "Верни строго JSON без markdown:\n"
            "{\"title\": \"цепляющий заголовок на русском\", "
            "\"scenes\": [{\"text\": \"русский текст\", \"image\": \"english image prompt\"}]}"
        )
    else:
        style_note = f"Стиль мультика: {cartoon_style}." if cartoon else "Стиль: кинематографичный."
        prompt = (
            f"Ты сценарист коротких видео на русском. Тема: «{topic}». {style_note}\n"
            f"Сделай ровно {scenes_n} сцен. Общая длительность озвучки примерно {duration_sec} секунд.\n"
            "Каждая сцена: 2-3 предложения для озвучки (20-35 слов) и подробный английский промпт для картинки.\n"
            "Верни строго JSON без markdown:\n"
            "{\"title\": \"цепляющий заголовок на русском\", "
            "\"scenes\": [{\"text\": \"русский текст\", \"image\": \"english image prompt\"}]}"
        )

    raw = call_llm(prompt)
    scenes, title = _parse_scenes(raw, topic if not auto_mode else "трендовая тема", scenes_n, cartoon, duration_sec)

    tmpdir = tempfile.mkdtemp(prefix=f"clip_{task['id']}_")
    voice = (settings.get("tts_voice") or "dasha").lower()
    speed = float(settings.get("speed", 1.0) or 1.0) * float(settings.get("tts_speed", 1.0) or 1.0)
    speed = max(0.8, min(1.4, speed))

    scene_files = []
    scenes_with_dur = []

    for i, sc in enumerate(scenes):
        update_progress(task["id"], f"Сцена {i+1}/{len(scenes)}: озвучка + картинка")
        audio_path = os.path.join(tmpdir, f"scene_{i}.mp3")
        synthesize(sc["text"], audio_path, voice=voice, speed=speed)
        dur = _audio_duration(audio_path)

        img_path = os.path.join(tmpdir, f"img_{i}.jpg")
        _download_img(sc["image"], img_path, cartoon=cartoon)

        sc_mp4 = os.path.join(tmpdir, f"scene_{i}.mp4")
        _make_scene_video(img_path, audio_path, sc_mp4, dur)
        scene_files.append(sc_mp4)
        scenes_with_dur.append((sc["text"], dur))

    update_progress(task["id"], "Склеиваю сцены...")
    joined = os.path.join(tmpdir, "joined.mp4")
    _concat_scenes(scene_files, joined, tmpdir)
    total_dur = sum(d for _, d in scenes_with_dur)

    ass_path = os.path.join(tmpdir, "subs.ass")
    _write_ass(scenes_with_dur, ass_path, settings.get("color", "Жёлтый"))

    update_progress(task["id"], "Уникализация...")
    step_unique = os.path.join(tmpdir, "step_unique.mp4")
    _apply_unique(joined, step_unique, settings)

    update_progress(task["id"], "Субтитры и хук-баннер...")
    step_subs = os.path.join(tmpdir, "step_subs.mp4")
    _burn_subs_hook(step_unique, step_subs, tmpdir, settings, title)

    current = step_subs
    if settings.get("progress", False):
        update_progress(task["id"], "Прогресс-бар...")
        step_prog = os.path.join(tmpdir, "step_prog.mp4")
        _add_progress(current, step_prog, total_dur)
        current = step_prog

    update_progress(task["id"], "Реклама...")
    final = os.path.join(tmpdir, "final.mp4")
    _add_ad(current, final, tmpdir, settings, total_dur)

    try:
        from bot.storage import upload_file_to_storage
        with open(final, "rb") as f:
            upload_file_to_storage(f"tasks/{task['id']}/final.mp4", f.read(), "video/mp4")
    except Exception as e:
        print("upload final to storage failed:", e)

    if settings.get("thumbnail", True):
        thumb = os.path.join(tmpdir, "thumb.jpg")
        _make_thumbnail(final, thumb, title, tmpdir)
        _send_photo(user_id, thumb, f"🖼 Превью для «{title}»")

    update_progress(task["id"], "Отправляю в Telegram...")
    _send_video(
        user_id, final,
        f"🎬 {'Мультик' if cartoon else 'Клип'} #{task['id']} готов!\n"
        f"Тема: {title if auto_mode else topic}\nДлительность: ~{duration_sec} сек"
    )
    return final
