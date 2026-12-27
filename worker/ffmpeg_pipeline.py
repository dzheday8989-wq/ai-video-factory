import os
import json
import urllib.parse
import subprocess
import tempfile
import httpx

from shared.llm_router import call_llm
from worker.media_router import synthesize

BOT_TOKEN = os.getenv("BOT_TOKEN", "")


def _download_img(prompt: str, out_path: str):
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
        print("Image download failed, using solid fallback:", e)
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


def _make_scene_img_audio(img: str, audio: str, out_mp4: str):
    dur = max(2.0, _audio_duration(audio))
    frames = int(dur * 25)
    vf = (
        f"scale=1080:1920:force_original_aspect_ratio=increase,"
        f"crop=1080:1920,"
        f"zoompan=z='min(zoom+0.0015,1.35)':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={frames}:s=1080x1920:fps=25"
    )
    subprocess.run([
        "ffmpeg", "-y", "-loop", "1", "-i", img, "-i", audio,
        "-vf", vf,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
        "-c:a", "aac", "-b:a", "160k",
        "-pix_fmt", "yuv420p", "-shortest", out_mp4
    ], check=True)


def _send_video(chat_id: int, path: str, caption: str = ""):
    with open(path, "rb") as f:
        httpx.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendVideo",
            data={"chat_id": chat_id, "caption": caption[:1000]},
            files={"video": f},
            timeout=300,
        )


def _send_msg(chat_id: int, text: str):
    httpx.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        data={"chat_id": chat_id, "text": text[:4000]},
        timeout=30,
    )


def render_clip(task: dict) -> str:
    user_id = task["user_id"]
    payload = task["payload"]
    topic = payload.get("topic", "интересный факт")
    settings = payload.get("settings", {})
    scenes_n = int(settings.get("clips", 2) or 2)

    _send_msg(user_id, f"⚙️ Взял задачу #{task['id']} в работу: «{topic}». Пишу сценарий...")

    prompt = (
        f"Ты сценарист коротких видео. Тема: «{topic}».\n"
        f"Верни строго JSON без markdown:\n"
        f"{{\"script\": \"текст для озвучки на русском 30-50 слов\", "
        f"\"images\": [\"english image prompt 1\", \"english image prompt 2\"]}}\n"
        f"Количество промптов: {scenes_n}."
    )
    raw = call_llm(prompt)

    script = f"Интересный факт на тему: {topic}."
    img_prompts = [f"cinematic photo about {topic}, highly detailed"] * scenes_n

    try:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        data = json.loads(raw[start:end])
        script = data.get("script", script)
        images = data.get("images", img_prompts)
        if isinstance(images, list) and images:
            img_prompts = images[:scenes_n]
    except Exception as e:
        print("JSON parse failed, using defaults:", e)

    tmpdir = tempfile.mkdtemp(prefix=f"clip_{task['id']}_")

    full_audio = os.path.join(tmpdir, "voice.mp3")
    synthesize(script, full_audio, voice="filipp")
    total_dur = _audio_duration(full_audio)

    scene_mp4s = []
    part_dur = total_dur / len(img_prompts)

    for i, p in enumerate(img_prompts):
        img = os.path.join(tmpdir, f"img_{i}.jpg")
        _download_img(p, img)

        part_audio = os.path.join(tmpdir, f"a_{i}.mp3")
        subprocess.run([
            "ffmpeg", "-y",
            "-ss", str(i * part_dur),
            "-t", str(part_dur),
            "-i", full_audio,
            "-c", "copy",
            part_audio
        ], check=True)

        sc_mp4 = os.path.join(tmpdir, f"sc_{i}.mp4")
        _make_scene_img_audio(img, part_audio, sc_mp4)
        scene_mp4s.append(sc_mp4)

    listfile = os.path.join(tmpdir, "list.txt")
    with open(listfile, "w", encoding="utf-8") as f:
        for p in scene_mp4s:
            f.write(f"file '{p}'\n")

    final = os.path.join(tmpdir, "final.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listfile,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart", final
    ], check=True)

    _send_video(user_id, final, f"🎬 Клип #{task['id']} готов!\nТема: {topic}")
    return final
