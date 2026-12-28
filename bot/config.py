import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
PORT = int(os.getenv("PORT", "8000"))

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

GIGACHAT_KEY = os.getenv("GIGACHAT_KEY", "")
YANDEX_KEY = os.getenv("YANDEX_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
GROK_KEY = os.getenv("GROK_KEY", "")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")

DEFAULT_SETTINGS = {
    "clips": 2,
    "crop": "Умный центр (Face)",
    "subs": True,
    "color": "Жёлтый",
    "style": "Классика",
    "speed": 1.0,
    "hook": True,
    "progress": False,
    "translate": True,
    "tts": True,
    "tts_voice": "dasha",
    "tts_speed": 1.0,
    "unique": True,
    "ad": True,
    "ad_file_id": None,
    "ad_type": "photo",
    "ad_text": "",
    "ad_position": "corner",
    "ad_duration": 5,
    "ad_opacity": 100,
    "aspect_ratio": "9:16",
    "resolution": "720p",
    "scene_duration": "5 сек",
    "camera_motion": "Ken Burns",
    "upscale": False,
    "fps_boost": False,
    "bot_mood": "neutral",
    "bot_gender": "female",
    "notify_style": "all",
    "persona_length": "short",
    "language": "ru",
}
