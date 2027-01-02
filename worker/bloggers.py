import os
import httpx
from shared.llm_router import call_llm

BOT_TOKEN = os.getenv("BOT_TOKEN", "")


def _send_msg(chat_id: int, text: str):
    try:
        httpx.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data={"chat_id": chat_id, "text": text[:4000]},
            timeout=30,
        )
    except Exception:
        pass


def handle_blogger_post(task: dict):
    from worker.ffmpeg_pipeline import render_clip

    payload = task["payload"]
    blogger = payload.get("blogger") or {}
    topic = payload.get("topic") or "AUTO"
    auto = bool(payload.get("auto")) or str(topic).upper() == "AUTO"
    settings = dict(payload.get("settings", {}))

    name = blogger.get("name", "Блогер")
    niche = blogger.get("niche", "лайфхаки")
    character = blogger.get("character", "дружелюбный")
    voice = blogger.get("voice") or settings.get("tts_voice", "dasha")

    settings["tts_voice"] = voice

    if auto:
        topic_prompt = (
            f"Ты блогер по имени {name}, ведёшь нишу «{niche}», твой характер: {character}. "
            f"Придумай одну вирусную тему для короткого ролика (Shorts/TikTok) в своей нише. "
            f"Ответь одной строкой на русском без пояснений."
        )
        topic = (call_llm(topic_prompt) or "интересный факт").strip().splitlines()[0][:120]

    _send_msg(
        task["user_id"],
        f"🧑‍💻 {name} ({niche}) готовит ролик на тему: «{topic}»."
    )

    new_payload = {
        "topic": topic,
        "auto": False,
        "settings": settings,
        "blogger": blogger,
    }
    new_task = dict(task)
    new_task["payload"] = new_payload
    new_task["type"] = "clip"
    new_task["mode"] = "clip"

    render_clip(new_task)


def handle_streamer_episode(task: dict):
    from worker.ffmpeg_pipeline import render_clip
    from bot.storage import bump_streamer_episode  # опционально

    payload = task["payload"]
    streamer = payload.get("streamer") or {}
    kind = payload.get("kind", "talk")
    settings = dict(payload.get("settings", {}))

    name = streamer.get("name", "Стример")
    style = streamer.get("style", "стрим-разговор")
    topics = streamer.get("topics", "игры, новости")
    voice = streamer.get("voice") or settings.get("tts_voice", "dasha")

    settings["tts_voice"] = voice

    kind_note = "музыкальный стрим" if kind == "music" else "разговорный эпизод стрима"
    prompt = (
        f"Ты ИИ-стример по имени {name}. Стиль: {style}. Темы: {topics}. "
        f"Придумай одну цепляющую тему для короткого {kind_note} (Shorts/TikTok). "
        f"Ответь одной строкой на русском без пояснений."
    )
    topic = (call_llm(prompt) or "стрим-эпизод").strip().splitlines()[0][:120]

    _send_msg(
        task["user_id"],
        f"🎥 {name}: запускаю {kind_note}. Тема: «{topic}»."
    )

    new_payload = {
        "topic": topic,
        "auto": False,
        "settings": settings,
        "streamer": streamer,
    }
    new_task = dict(task)
    new_task["payload"] = new_payload
    new_task["type"] = "clip"
    new_task["mode"] = "clip"

    render_clip(new_task)

    try:
        if streamer.get("id"):
            bump_streamer_episode(int(streamer["id"]))
    except Exception:
        pass
