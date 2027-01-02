import os
import json
import httpx
from shared.llm_router import call_llm
from worker.ffmpeg_pipeline import render_clip

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation",
}


def handle_series(task: dict):
    user_id = task["user_id"]
    payload = task["payload"]
    settings = dict(payload.get("settings", {}))
    title = payload.get("title", "Сериал")
    idea = payload.get("idea", "")
    duration_sec = int(payload.get("duration_sec") or settings.get("duration_sec") or 60)
    duration_sec = max(10, min(1800, duration_sec))

    # загружаем библию, если сериал уже есть по title
    bible = {}
    try:
        r = httpx.get(
            f"{SUPABASE_URL}/rest/v1/series?user_id=eq.{user_id}&title=eq.{httpx.QueryParams({'t': title})['t']}&limit=1",
            headers=HEADERS, timeout=15
        )
        rows = r.json() if r.status_code < 400 else []
        if rows:
            bible = rows[0].get("bible") or {}
    except Exception:
        pass

    scenes_n = max(1, min(30, (duration_sec + 9) // 10))

    prompt = (
        f"Ты сценарист сериала/фильма «{title}». Идея: «{idea}».\n"
        f"Библия: {json.dumps(bible, ensure_ascii=False)[:1200]}.\n"
        f"Придумай следующий короткий эпизод на {duration_sec} секунд ({scenes_n} сцен).\n"
        "Верни строго JSON без markdown: "
        "{\"ep_title\": \"...\", \"scenes\": [{\"text\": \"...\", \"image\": \"...\"}], \"bible_update\": {...}}"
    )
    raw = call_llm(prompt)
    try:
        data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
    except Exception:
        data = {"ep_title": title, "scenes": [], "bible_update": {}}

    new_bible = {**bible, **data.get("bible_update", {})}
    try:
        r = httpx.post(
            f"{SUPABASE_URL}/rest/v1/series",
            headers=HEADERS,
            json={"user_id": user_id, "title": title, "kind": "series", "bible": new_bible},
            timeout=15
        )
        if r.status_code >= 400:
            pass
    except Exception:
        pass

    ts = dict(settings)
    ts["duration_sec"] = duration_sec
    ts["clips"] = scenes_n

    new_task = dict(task)
    new_task["type"] = "clip"
    new_task["payload"] = {
        "topic": data.get("ep_title", title),
        "auto": False,
        "settings": ts,
    }
    render_clip(new_task)
