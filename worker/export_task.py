import os
import httpx
from shared.cloud_storage import save_video_to_yandex, save_track_to_yandex

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
}


def _send_message(chat_id: int, text: str):
    try:
        httpx.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data={"chat_id": chat_id, "text": text[:4000]},
            timeout=30,
        )
    except Exception:
        pass


def handle_export_cloud(task: dict):
    payload = task["payload"]
    asset_type = payload.get("asset_type", "video")
    asset_id = payload.get("asset_id")
    user_id = task["user_id"]

    r = httpx.get(
        f"{SUPABASE_URL}/storage/v1/object/list/bot-media",
        headers=HEADERS,
        json={"prefix": f"tasks/{asset_id}/"},
        timeout=30,
    )
    items = r.json() if r.status_code < 400 else []
    if not items:
        _send_message(user_id, f"⚠️ Файл для задачи #{asset_id} не найден в хранилище.")
        return

    name = items[0]["name"]
    public_url = f"{SUPABASE_URL}/storage/v1/object/public/bot-media/tasks/{asset_id}/{name}"
    file_bytes = httpx.get(public_url, timeout=180).content

    if asset_type == "track" or name.lower().endswith(".mp3"):
        res = save_track_to_yandex(file_bytes, name)
    else:
        res = save_video_to_yandex(file_bytes, name)

    url = res.get("public_url") or ""
    _send_message(
        user_id,
        f"☁️ Файл сохранён в Яндекс.Диск:\n{url or 'ссылка недоступна'}"
    )
