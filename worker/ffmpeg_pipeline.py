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
    ad_dur
