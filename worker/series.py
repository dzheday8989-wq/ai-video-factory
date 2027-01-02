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
    settings = payload.get("settings", {})
    series_id = payload.get("series_id")
    title = payload.get("title", "Сериал")

    if series_id:
        r = httpx.get(
            f"{SUPABASE_URL}/rest/v1/series?id=eq.{series_id}&limit=1",
            headers=HEADERS,
            timeout=15,
        )
        rows = r.json() if r.status_code < 400 else []
        bible = rows[0].get("bible", {}) if rows else {}
    else:
        bible = {}

    prompt = (
        f"Ты сценарист сериала «{title}». Библия: {json.dumps(bible, ensure_ascii=False)[:1500]}.\n"
        "Придумай короткий эпизод (1 минута) с продолжением сюжета. "
        "Верни JSON: {\"title\": \"...\", \"scenes\": [{\"text\": \"...\", \"image\": \"...\"}], \"bible_update\": {...}}"
    )
    raw = call_llm(prompt)
    try:
        data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
    except Exception:
        data = {"title": title, "scenes": [], "bible_update": {}}

    new_bible = {**bible, **data.get("bible_update", {})}
    if series_id:
        httpx.patch(
            f"{SUPABASE_URL}/rest/v1/series?id=eq.{series_id}",
            headers=HEADERS,
            json={"bible": new_bible},
            timeout=15,
        )
    else:
        r = httpx.post(
            f"{SUPABASE_URL}/rest/v1/series",
            headers=HEADERS,
            json={"user_id": user_id, "title": title, "kind": "series", "bible": new_bible},
            timeout=15,
        )
        series_id = r.json()[0]["id"]

    new_task = dict(task)
    new_task["type"] = "clip"
    new_task["payload"] = {
        "topic": data.get("title", title),
        "scenes": data.get("scenes"),
        "settings": settings,
    }
    render_clip(new_task)
