import httpx
from bot.config import SUPABASE_URL, SUPABASE_KEY, DEFAULT_SETTINGS


def _headers():
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }


def get_settings(user_id: int) -> dict:
    url = f"{SUPABASE_URL}/rest/v1/settings?user_id=eq.{user_id}&select=*"
    r = httpx.get(url, headers=_headers(), timeout=15)
    data = r.json() if r.status_code < 400 else []
    if not data:
        row = {**DEFAULT_SETTINGS, "user_id": user_id}
        httpx.post(f"{SUPABASE_URL}/rest/v1/settings", headers=_headers(), json=row, timeout=15)
        return row
    return {**DEFAULT_SETTINGS, **data[0]}


def save_settings(user_id: int, s: dict):
    payload = {**s, "user_id": user_id}
    url = f"{SUPABASE_URL}/rest/v1/settings?user_id=eq.{user_id}"
    httpx.patch(url, headers=_headers(), json=payload, timeout=15)


LANE_BY_TYPE = {
    "clip": "video",
    "photo_video": "video",
    "track_video": "video",
    "song": "audio",
}


def enqueue(user_id: int, task_type: str, payload: dict, priority: int = 5) -> int:
    lane = LANE_BY_TYPE.get(task_type, "video")
    row = {
        "user_id": user_id,
        "type": task_type,
        "lane": lane,
        "mode": task_type,
        "priority": priority,
        "payload": payload,
        "status": "queued",
    }
    r = httpx.post(f"{SUPABASE_URL}/rest/v1/tasks", headers=_headers(), json=row, timeout=15)
    r.raise_for_status()
    return r.json()[0]["id"]


def list_tasks(user_id: int, limit: int = 10) -> list:
    url = f"{SUPABASE_URL}/rest/v1/tasks?user_id=eq.{user_id}&order=id.desc&limit={limit}"
    r = httpx.get(url, headers=_headers(), timeout=15)
    return r.json() if r.status_code < 400 else []
