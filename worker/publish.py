import os
import httpx
from shared.cloud_storage import save_video_to_yandex, save_track_to_yandex

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")


def handle_publish(task: dict):
    payload = task["payload"]
    user_id = task["user_id"]
    asset_id = payload.get("asset_id")

    r = httpx.get(
        f"{SUPABASE_URL}/storage/v1/object/list/bot-media",
        headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"},
        json={"prefix": f"tasks/{asset_id}/"},
        timeout=30,
    )
    items = r.json() if r.status_code < 400 else []
    if not items:
        httpx.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data={"chat_id": user_id, "text": f"⚠️ Файл для #{asset_id} не найден."},
            timeout=30,
        )
        return

    name = items[0]["name"]
    url = f"{SUPABASE_URL}/storage/v1/object/public/bot-media/tasks/{asset_id}/{name}"
    data = httpx.get(url, timeout=180).content

    if name.endswith(".mp3"):
        res = save_track_to_yandex(data, name)
    else:
        res = save_video_to_yandex(data, name)

    httpx.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        data={"chat_id": user_id, "text": f"📤 Файл сохранён:\n{res.get('public_url') or url}"},
        timeout=30,
    )
