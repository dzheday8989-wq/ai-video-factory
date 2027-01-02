import httpx
from bot.config import SUPABASE_URL, SUPABASE_KEY, DEFAULT_SETTINGS


def _h():
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }


def get_settings(user_id: int) -> dict:
    r = httpx.get(
        f"{SUPABASE_URL}/rest/v1/settings?user_id=eq.{user_id}&select=*",
        headers=_h(),
        timeout=15,
    )
    data = r.json() if r.status_code < 400 else []
    if not data:
        row = {**DEFAULT_SETTINGS, "user_id": user_id}
        httpx.post(
            f"{SUPABASE_URL}/rest/v1/settings",
            headers=_h(),
            json=row,
            timeout=15,
        )
        return row
    return {**DEFAULT_SETTINGS, **data[0]}


def save_settings(user_id: int, s: dict):
    payload = {**s, "user_id": user_id}
    httpx.patch(
        f"{SUPABASE_URL}/rest/v1/settings?user_id=eq.{user_id}",
        headers=_h(),
        json=payload,
        timeout=15,
    )


LANE_BY_TYPE = {
    "clip": "video",
    "cartoon": "video",
    "blogger_post": "video",
    "streamer_episode": "video",
    "photo_video": "video",
    "track_video": "video",
    "music_video": "video",
    "series": "video",
    "film": "video",
    "song": "audio",
    "tts_only": "audio",
    "model_portrait": "image",
    "export_cloud": "text",
    "publish_job": "text",
}


def enqueue(user_id: int, task_type: str, payload: dict, priority: int = 5) -> int:
    row = {
        "user_id": user_id,
        "type": task_type,
        "lane": LANE_BY_TYPE.get(task_type, "video"),
        "mode": task_type,
        "priority": priority,
        "payload": payload,
        "status": "queued",
    }
    r = httpx.post(
        f"{SUPABASE_URL}/rest/v1/tasks",
        headers=_h(),
        json=row,
        timeout=15,
    )
    r.raise_for_status()
    return r.json()[0]["id"]


def list_tasks(user_id: int, limit: int = 12) -> list:
    r = httpx.get(
        f"{SUPABASE_URL}/rest/v1/tasks?user_id=eq.{user_id}&order=id.desc&limit={limit}",
        headers=_h(),
        timeout=15,
    )
    return r.json() if r.status_code < 400 else []


def cancel_task(task_id: int):
    httpx.patch(
        f"{SUPABASE_URL}/rest/v1/tasks?id=eq.{task_id}",
        headers=_h(),
        json={"status": "cancelled"},
        timeout=15,
    )


def boost_task(task_id: int):
    httpx.patch(
        f"{SUPABASE_URL}/rest/v1/tasks?id=eq.{task_id}",
        headers=_h(),
        json={"priority": 1},
        timeout=15,
    )


def list_artists(user_id: int) -> list:
    r = httpx.get(
        f"{SUPABASE_URL}/rest/v1/artists?user_id=eq.{user_id}&order=id.desc",
        headers=_h(),
        timeout=15,
    )
    return r.json() if r.status_code < 400 else []


def add_artist(user_id: int, name: str, voice: str, style: str) -> dict:
    row = {
        "user_id": user_id,
        "name": name,
        "voice": voice,
        "style": style,
    }
    r = httpx.post(
        f"{SUPABASE_URL}/rest/v1/artists",
        headers=_h(),
        json=row,
        timeout=15,
    )
    r.raise_for_status()
    return r.json()[0]


def list_albums(user_id: int) -> list:
    r = httpx.get(
        f"{SUPABASE_URL}/rest/v1/albums?user_id=eq.{user_id}&order=id.desc",
        headers=_h(),
        timeout=15,
    )
    return r.json() if r.status_code < 400 else []


def add_album(user_id: int, title: str, artist_id=None) -> dict:
    row = {
        "user_id": user_id,
        "title": title,
        "artist_id": artist_id,
    }
    r = httpx.post(
        f"{SUPABASE_URL}/rest/v1/albums",
        headers=_h(),
        json=row,
        timeout=15,
    )
    r.raise_for_status()
    return r.json()[0]


def list_tracks(user_id: int, limit: int = 8) -> list:
    r = httpx.get(
        f"{SUPABASE_URL}/rest/v1/tracks?user_id=eq.{user_id}&order=id.desc&limit={limit}",
        headers=_h(),
        timeout=15,
    )
    return r.json() if r.status_code < 400 else []


def list_bloggers(user_id: int) -> list:
    r = httpx.get(
        f"{SUPABASE_URL}/rest/v1/bloggers?user_id=eq.{user_id}&order=id.desc",
        headers=_h(),
        timeout=15,
    )
    return r.json() if r.status_code < 400 else []


def add_blogger(
    user_id: int,
    name: str,
    niche: str,
    character: str,
    voice: str,
    avatar_file_id: str = "",
    platform: str = "shorts",
) -> dict:
    row = {
        "user_id": user_id,
        "name": name,
        "niche": niche,
        "character": character,
        "voice": voice,
        "avatar_file_id": avatar_file_id,
        "platform": platform,
    }
    r = httpx.post(
        f"{SUPABASE_URL}/rest/v1/bloggers",
        headers=_h(),
        json=row,
        timeout=15,
    )
    r.raise_for_status()
    return r.json()[0]


def get_blogger(blogger_id: int):
    r = httpx.get(
        f"{SUPABASE_URL}/rest/v1/bloggers?id=eq.{blogger_id}&limit=1",
        headers=_h(),
        timeout=15,
    )
    data = r.json() if r.status_code < 400 else []
    return data[0] if data else None


def list_streamers(user_id: int) -> list:
    r = httpx.get(
        f"{SUPABASE_URL}/rest/v1/streamers?user_id=eq.{user_id}&order=id.desc",
        headers=_h(),
        timeout=15,
    )
    return r.json() if r.status_code < 400 else []


def add_streamer(
    user_id: int,
    name: str,
    style: str,
    topics: str,
    voice: str,
    avatar_file_id: str = "",
) -> dict:
    row = {
        "user_id": user_id,
        "name": name,
        "style": style,
        "topics": topics,
        "voice": voice,
        "avatar_file_id": avatar_file_id,
    }
    r = httpx.post(
        f"{SUPABASE_URL}/rest/v1/streamers",
        headers=_h(),
        json=row,
        timeout=15,
    )
    r.raise_for_status()
    return r.json()[0]


def get_streamer(streamer_id: int):
    r = httpx.get(
        f"{SUPABASE_URL}/rest/v1/streamers?id=eq.{streamer_id}&limit=1",
        headers=_h(),
        timeout=15,
    )
    data = r.json() if r.status_code < 400 else []
    return data[0] if data else None


def bump_streamer_episode(streamer_id: int):
    st = get_streamer(streamer_id)
    if not st:
        return
    httpx.patch(
        f"{SUPABASE_URL}/rest/v1/streamers?id=eq.{streamer_id}",
        headers=_h(),
        json={"episodes": int(st.get("episodes") or 0) + 1},
        timeout=15,
    )


def add_export(
    user_id: int,
    asset_type: str,
    asset_id,
    filename: str,
    provider: str = "yandex",
) -> dict:
    row = {
        "user_id": user_id,
        "asset_type": asset_type,
        "asset_id": asset_id,
        "filename": filename,
        "provider": provider,
        "status": "queued",
    }
    r = httpx.post(
        f"{SUPABASE_URL}/rest/v1/exports",
        headers=_h(),
        json=row,
        timeout=15,
    )
    r.raise_for_status()
    return r.json()[0]


def finish_export(
    export_id: int,
    status: str,
    public_url: str = "",
    error: str = "",
):
    body = {
        "status": status,
        "public_url": public_url,
        "error": error[:500],
    }
    httpx.patch(
        f"{SUPABASE_URL}/rest/v1/exports?id=eq.{export_id}",
        headers=_h(),
        json=body,
        timeout=15,
    )


def list_exports(user_id: int, limit: int = 5) -> list:
    r = httpx.get(
        f"{SUPABASE_URL}/rest/v1/exports?user_id=eq.{user_id}&order=id.desc&limit={limit}",
        headers=_h(),
        timeout=15,
    )
    return r.json() if r.status_code < 400 else []


def upload_file_to_storage(
    path: str,
    data: bytes,
    content_type: str = "application/octet-stream",
) -> str:
    url = f"{SUPABASE_URL}/storage/v1/object/bot-media/{path}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": content_type,
        "x-upsert": "true",
    }
    r = httpx.post(url, headers=headers, content=data, timeout=120)
    r.raise_for_status()
    return f"{SUPABASE_URL}/storage/v1/object/public/bot-media/{path}"
