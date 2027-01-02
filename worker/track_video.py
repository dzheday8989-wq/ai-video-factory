import os
import tempfile
import subprocess
import httpx
from worker.ffmpeg_pipeline import (
    _download_img, _make_scene_video, _concat_scenes, _audio_duration,
    _send_video, _send_msg, update_progress,
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")


def handle_track_video(task: dict):
    user_id = task["user_id"]
    payload = task["payload"]
    settings = payload.get("settings", {})
    audio_url = payload.get("audio_url") or ""
    if not audio_url:
        _send_msg(user_id, "⚠️ Ссылка на трек не передана.")
        return

    update_progress(task["id"], "Готовлю видео под трек...")
    tmpdir = tempfile.mkdtemp(prefix=f"track_{task['id']}_")
    audio_path = os.path.join(tmpdir, "track.mp3")
    with open(audio_path, "wb") as f:
        f.write(httpx.get(audio_url, timeout=180).content)
    dur = _audio_duration(audio_path)

    n = 4
    scenes = [
        {"text": f"Сцена {i+1}", "image": f"music visual scene {i+1}, cinematic, vibrant"}
        for i in range(n)
    ]
    part = dur / n
    files = []
    for i, sc in enumerate(scenes):
        img = os.path.join(tmpdir, f"img_{i}.jpg")
        _download_img(sc["image"], img)
        a = os.path.join(tmpdir, f"a_{i}.mp3")
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(i * part), "-t", str(part),
             "-i", audio_path, "-c", "copy", a],
            check=True,
        )
        sc_mp4 = os.path.join(tmpdir, f"sc_{i}.mp4")
        _make_scene_video(img, a, sc_mp4, part)
        files.append(sc_mp4)

    joined = os.path.join(tmpdir, "joined.mp4")
    _concat_scenes(files, joined, tmpdir)

    try:
        from bot.storage import upload_file_to_storage
        with open(joined, "rb") as f:
            upload_file_to_storage(f"tasks/{task['id']}/final.mp4", f.read(), "video/mp4")
    except Exception as e:
        print("upload track final failed:", e)

    _send_video(user_id, joined, "🎵 Видео под трек готово!")
