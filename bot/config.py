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

DEFAULT_SETTINGS = {
    "clips": 6,
    "duration_sec": 60,
    "duration_min": 1,
    "duration_custom": None,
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
    "ad": False,
    "ad_file_id": None,
    "ad_type": "photo",
    "ad_text": "",
    "ad_position": "corner",
    "ad_duration": 5,
    "ad_opacity": 100,
    "ad_preset": "soft",
    "ad_link": "",
    "ad_preroll": False,
    "ad_midroll": False,
    "ad_postroll": False,
    "thumbnail": True,
    "cartoon_style": "Pixar 3D",
    "character_ref": "",
    "character_consistency": 0.8,
    "camera_motion": "Ken Burns",
    "scene_emotion": "нейтрально",
    "scene_duration": "10 сек",
    "negative_prompt": "",
    "seed": None,
    "aspect_ratio": "9:16",
    "resolution": "720p",
    "fps": 25,
    "upscale": False,
    "fps_boost": False,
    "bot_mood": "neutral",
    "bot_gender": "female",
    "notify_style": "all",
    "persona_length": "short",
    "language": "ru",
    "conlang_rules": "",
    "song_genre": "Поп",
    "song_mood": "Весёлое",
    "song_bpm": 100,
    "song_key": "Авто",
    "song_vocal_type": "solo",
    "song_language": "ru",
    "song_structure": "auto",
    "song_instruments": "",
    "song_duration_sec": 60,
    "song_seed": None,
    "song_guidance": 7.5,
    "song_artist_id": None,
    "voice_profile_id": None,
    "make_clip": False,
    "active_blogger_id": None,
    "active_streamer_id": None,
    "streamer_series_len": 3,
}
