import os
import tempfile
import httpx
from shared.llm_router import call_llm
from worker.media_router import synthesize
from worker.ffmpeg_pipeline import (
    _audio_duration, _make_scene_video, _send_video, _send_msg, update_progress,
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")


def handle_photo_video(task: dict):
    user_id = task["user_id"]
    payload = task["payload"]
    settings = payload.get("settings", {})
    file_id = payload.get("file_id")
    topic = payload.get("topic", "оживление фото")

    if not file_id:
        _send_msg(user_id, "⚠️ Фото не передано.")
        return

    update_progress(task["id"], "Готовлю видео по фото...")
    tmpdir = tempfile.mkdtemp(prefix=f"photo_{task['id']}_")
    img_path = os.path.join(tmpdir, "photo.jpg")

    r = httpx.get(
        f"https://api.telegram.org/bot{BOT_TOKEN}/getFile",
        params={"file_id": file_id},
        timeout=30,
    )
    path = r.json()["result"]["file_path"]
    with open(img_path, "wb") as f:
        f.write(httpx.get(f"https://api.telegram.org/file/bot{BOT_TOKEN}/{path}", timeout=60).content)

    script = call_llm(
        f"Напиши короткий текст (15-20 слов) для озвучки к фото на тему: {topic}"
    )
    audio_path = os.path.join(tmpdir, "voice.mp3")
    synthesize(script, audio_path, voice=settings.get("tts_voice", "dasha"))
    dur = _audio_duration(audio_path)

    out = os.path.join(tmpdir, "photo_video.mp4")
    _make_scene_video(img_path, audio_path, out, dur)

    try:
        from bot.storage import upload_file_to_storage
        with open(out, "rb") as f:
            upload_file_to_storage(f"tasks/{task['id']}/final.mp4", f.read(), "video/mp4")
    except Exception as e:
        print("upload photo final failed:", e)

    _send_video(user_id, out, "🖼 Видео по фото готово!")
