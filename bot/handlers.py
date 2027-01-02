import re
import time
import httpx
from datetime import datetime, timezone
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from bot.config import ADMIN_ID, BOT_TOKEN
from bot.keyboards import (
    main_menu, settings_menu_kb, video_settings_kb, video_adv_kb, voice_kb,
    song_settings_kb, cartoon_settings_kb, ad_kb, persona_kb,
    cartoon_style_kb, publish_choice_kb, auto_inline_kb, soon_kb,
    blogger_menu_kb, blogger_actions_kb, streamer_menu_kb, streamer_actions_kb,
    voice_choice_kb, cloud_settings_kb, test_kb, series_duration_kb,
    VOICES, CARTOON_STYLES, DURATIONS, SONG_DURATIONS,
    SONG_GENRES, SONG_MOODS, SONG_VOCALS, SONG_LANGS, SONG_STRUCTS,
    RESOLUTIONS, ASPECTS, CAMERAS, EMOTIONS,
    BLOGGER_NICHES, BLOGGER_CHARS, STREAMER_STYLES,
    format_duration,
)
from bot.storage import (
    get_settings, save_settings, enqueue, list_tasks,
    list_artists, add_artist, list_albums, add_album, list_tracks,
    cancel_task, boost_task,
    list_bloggers, add_blogger, get_blogger,
    list_streamers, add_streamer, get_streamer,
    add_export, list_exports, upload_file_to_storage,
)

router = Router()


class States(StatesGroup):
    clip_prompt = State()
    cartoon_prompt = State()
    duration_custom = State()
    ad_text = State()
    ad_photo = State()
    ad_video = State()
    artist_name = State()
    artist_voice = State()
    artist_style = State()
    song_topic = State()
    song_duration_custom = State()
    album_title = State()
    mv_track = State()
    song_instr = State()
    toon_char_ref = State()
    adv_negative = State()
    blogger_name = State()
    blogger_niche = State()
    blogger_char = State()
    blogger_topic = State()
    streamer_name = State()
    streamer_style = State()
    streamer_topics = State()
    photo_wait = State()
    photo_topic = State()
    track_wait = State()
    series_title = State()
    series_duration = State()


MENU_TEXTS = {
    "🎬 Создать клип", "🧸 Мультик", "🎼 Создать песню", "🎤 ИИ-Артист",
    "💿 Альбомы", "🎵 Клип под песню", "🧑‍💻 Блогеры", "🎥 ИИ-Стримеры",
    "🖼 Видео по фото", "🎵 Видео под трек", "🎭 Мои модели", "🎞️ Сериал/Фильм",
    "⚙️ Настройки", "📋 Мои задачи", "🔮 Скоро", "ℹ️ Инфо", "🧪 Тест",
}
AUTO_WORDS = ("придумай", "сам", "авто", "тренд", "популяр", "рандом", "на свой вкус", "любую тему")
CYCLES = {
    "clips": [1, 2, 3, 4, 6, 8, 12, 20],
    "color": ["Жёлтый", "Белый", "Зелёный", "Красный", "Голубой", "Натуральный"],
}
TOGGLES = ["subs", "hook", "thumbnail", "unique", "progress"]


def _cycle(cur, vals):
    try:
        idx = vals.index(cur)
    except ValueError:
        idx = -1
    return vals[(idx + 1) % len(vals)]


def _is_menu_text(text: str) -> bool:
    return (not text) or text.startswith("/") or text in MENU_TEXTS


def _is_auto(text: str) -> bool:
    t = (text or "").strip().lower()
    return (not t) or any(w in t for w in AUTO_WORDS)


def parse_duration(text: str):
    t = (text or "").strip().lower().replace(" ", "")
    if not t:
        return None
    m = re.fullmatch(r"(\d+):(\d{1,2})", t)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    m = re.fullmatch(r"(\d+)(?:м|m|мин|min)(\d+)(?:с|s|сек|sec)?", t)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)(?:м|m|мин|min)?", t)
    if m and ("." in t or "," in t):
        return int(round(float(m.group(1).replace(",", ".")) * 60))
    m = re.fullmatch(r"(\d+)(?:с|s|сек|sec)", t)
    if m:
        return int(m.group(1))
    m = re.fullmatch(r"(\d+)(?:м|m|мин|min)", t)
    if m:
        return int(m.group(1)) * 60
    m = re.fullmatch(r"\d+", t)
    if m:
        return int(t)
    return None


def _task_eta(t: dict) -> str:
    if t.get("status") != "processing":
        return ""
    eta = t.get("eta_seconds")
    started = t.get("started_at")
    if not eta or not started:
        return ""
    try:
        st = datetime.fromisoformat(str(started).replace("Z", "+00:00"))
        left = int((st.timestamp() + int(eta)) - time.time())
        if left > 0:
            return f" · ⏳ ~{left}с"
    except Exception:
        pass
    return ""


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("🚀 AI-видеофабрика запущена. Выбери действие:", reply_markup=main_menu())


@router.message(F.text == "⚙️ Настройки")
async def open_settings(message: Message, state: FSMContext):
    await state.clear()
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("⚙️ Выбери раздел:", reply_markup=settings_menu_kb())


@router.message(F.text == "🔮 Скоро")
async def open_soon(message: Message, state: FSMContext):
    await state.clear()
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("🔮 Эти функции уже в проекте и включатся по мере готовности воркера:", reply_markup=soon_kb())


@router.message(F.text == "🧪 Тест")
async def open_test(message: Message, state: FSMContext):
    await state.clear()
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("🧪 Что тестируем? (создаётся за 5–10 секунд)", reply_markup=test_kb())


@router.callback_query(F.data.startswith("test:"))
async def test_action(call: CallbackQuery):
    what = call.data.split(":")[1]
    s = get_settings(ADMIN_ID)

    if what in ("video", "all"):
        ts = dict(s)
        ts.update({
            "duration_sec": 10, "clips": 1, "subs": False, "hook": False,
            "thumbnail": False, "unique": False, "ad": False,
        })
        tid = enqueue(ADMIN_ID, "clip", {"topic": "Тестовый клип: космос", "auto": False, "settings": ts})
        await call.message.answer(f"🧪 Тест-видео #{tid}: ~10 секунд, ожидание ~15–25 сек.")

    if what in ("song", "all"):
        ts = dict(s)
        ts.update({"song_duration_sec": 10, "make_clip": False})
        tid = enqueue(ADMIN_ID, "song", {"prompt": "тестовая песня", "auto": False, "settings": ts})
        await call.message.answer(f"🧪 Тест-песня #{tid}: ~10 секунд, ожидание ~20–30 сек.")

    await call.answer()


@router.callback_query(F.data == "menu:settings")
async def back_settings(call: CallbackQuery):
    await call.message.edit_text("⚙️ Выбери раздел:", reply_markup=settings_menu_kb())
    await call.answer()


@router.callback_query(F.data == "menu:main")
async def back_main(call: CallbackQuery):
    await call.message.answer("🏠 Главное меню", reply_markup=main_menu())
    await call.answer()


@router.callback_query(F.data == "save:settings")
async def save_settings_cb(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    save_settings(ADMIN_ID, s)
    await call.answer("Сохранено")
    await call.message.answer("✅ Настройки сохранены и будут применяться ко всем новым задачам до следующих изменений.")


@router.callback_query(F.data.startswith("soon:"))
async def soon_callback(call: CallbackQuery, state: FSMContext):
    what = call.data.split(":")[1]
    await state.clear()
    s = get_settings(ADMIN_ID)
    if what == "photo":
        await call.message.answer("🖼 Видео по фото: нажми кнопку «🖼 Видео по фото» в главном меню.")
    elif what == "track":
        await call.message.answer("🎵 Видео под трек: нажми кнопку «🎵 Видео под трек» в главном меню.")
    elif what == "series":
        await call.message.answer("🎞️ Нажми «🎞️ Сериал/Фильм» в главном меню — сначала спросим название, идею и длительность.")
    elif what == "models":
        await call.message.answer("🎭 Мои модели: скоро. Пока референс в «Настройки → Мультики».")
    elif what == "cloud":
        await call.message.answer("☁️ Облако: раздел «Настройки → ☁️ Облако».")
    elif what == "autopost":
        await call.message.answer("🚀 Автопостинг: скоро.")
    await call.answer()


@router.callback_query(F.data == "set:video")
async def open_video(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    await call.message.edit_text("🎬 Видео и длительность:", reply_markup=video_settings_kb(s))
    await call.answer()


@router.callback_query(F.data == "set:video_adv")
async def open_video_adv(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    await call.message.edit_text("🖼 Доп. настройки видео:", reply_markup=video_adv_kb(s))
    await call.answer()


@router.callback_query(F.data.startswith("adv:"))
async def adv_action(call: CallbackQuery, state: FSMContext):
    key = call.data.split(":")[1]
    s = get_settings(ADMIN_ID)
    if key == "aspect":
        s["aspect_ratio"] = _cycle(s.get("aspect_ratio", "9:16"), ASPECTS)
    elif key == "res":
        s["resolution"] = _cycle(s.get("resolution", "720p"), RESOLUTIONS)
    elif key == "fps":
        s["fps"] = _cycle(int(s.get("fps", 25)), [24, 25, 30, 60])
    elif key == "upscale":
        s["upscale"] = not s.get("upscale", False)
    elif key == "camera":
        s["camera_motion"] = _cycle(s.get("camera_motion", "Ken Burns"), CAMERAS)
    elif key == "scdur":
        s["scene_duration"] = _cycle(s.get("scene_duration", "10 сек"), ["5 сек", "8 сек", "10 сек", "15 сек"])
    elif key == "negative":
        await state.set_state(States.adv_negative)
        await call.message.answer("Напиши негативный промпт:")
        await call.answer()
        return
    elif key == "seed":
        s["seed"] = None if s.get("seed") else 42
    save_settings(ADMIN_ID, s)
    await call.message.edit_reply_markup(reply_markup=video_adv_kb(s))
    await call.answer("Сохранено")


@router.message(States.adv_negative)
async def adv_negative_save(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    await state.clear()
    if _is_menu_text(text):
        await message.answer("Отменено.", reply_markup=main_menu())
        return
    s = get_settings(ADMIN_ID)
    s["negative_prompt"] = text
    save_settings(ADMIN_ID, s)
    await message.answer("✅ Негатив-промпт сохранён.")


@router.callback_query(F.data == "cfg:duration")
async def cfg_duration(call: CallbackQuery):
    rows = [[InlineKeyboardButton(text=d, callback_data=f"dur:set:{d}")] for d in DURATIONS]
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="set:video")])
    await call.message.edit_text("⏱ Выбери длительность видео:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await call.answer()


@router.callback_query(F.data.startswith("dur:set:"))
async def dur_set(call: CallbackQuery, state: FSMContext):
    val = call.data.split(":", 2)[2]
    if val == "Своё значение":
        await state.set_state(States.duration_custom)
        await call.message.answer("Введи длительность: 30, 45с, 1м, 1:30, 1м30с, 5 мин.")
        await call.answer()
        return
    seconds = max(5, min(1800, parse_duration(val) or 60))
    s = get_settings(ADMIN_ID)
    s["duration_sec"] = seconds
    s["duration_min"] = max(1, round(seconds / 60))
    s["duration_custom"] = None
    s["clips"] = max(1, min(60, (seconds + 9) // 10))
    save_settings(ADMIN_ID, s)
    await call.message.edit_text("🎬 Видео и длительность:", reply_markup=video_settings_kb(s))
    await call.answer(f"Длительность: {format_duration(seconds)}")


@router.message(States.duration_custom)
async def dur_custom_save(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    await state.clear()
    seconds = parse_duration(text)
    if not seconds:
        await message.answer("Не понял. Примеры: 30, 45с, 1м, 1:30.")
        return
    seconds = max(5, min(1800, seconds))
    s = get_settings(ADMIN_ID)
    s["duration_sec"] = seconds
    s["duration_min"] = max(1, round(seconds / 60))
    s["duration_custom"] = seconds
    s["clips"] = max(1, min(60, (seconds + 9) // 10))
    save_settings(ADMIN_ID, s)
    await message.answer(f"✅ Длительность: {format_duration(seconds)}")


@router.callback_query(F.data.startswith("cfg:"))
async def cfg_toggle(call: CallbackQuery):
    key = call.data.split(":")[1]
    s = get_settings(ADMIN_ID)
    if key in CYCLES:
        s[key] = _cycle(s.get(key), CYCLES[key])
    elif key in TOGGLES:
        s[key] = not s.get(key, False)
    save_settings(ADMIN_ID, s)
    await call.message.edit_reply_markup(reply_markup=video_settings_kb(s))
    await call.answer("Сохранено")


@router.callback_query(F.data == "set:voice")
async def open_voice(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    await call.message.edit_text("🎙️ Выбери голос озвучки:", reply_markup=voice_kb(s))
    await call.answer()


@router.callback_query(F.data.startswith("voice:"))
async def voice_action(call: CallbackQuery):
    parts = call.data.split(":")
    action = parts[1]
    s = get_settings(ADMIN_ID)
    if action == "set":
        s["tts_voice"] = parts[2]
    elif action == "tts":
        s["tts"] = not s.get("tts", True)
    elif action == "speed":
        s["tts_speed"] = _cycle(float(s.get("tts_speed", 1.0)), [0.9, 1.0, 1.1, 1.2, 1.3])
    save_settings(ADMIN_ID, s)
    await call.message.edit_reply_markup(reply_markup=voice_kb(s))
    await call.answer("Сохранено")


@router.callback_query(F.data == "set:song")
async def open_song_settings(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    await call.message.edit_text("🎵 Настройки песен:", reply_markup=song_settings_kb(s))
    await call.answer()


@router.callback_query(F.data.startswith("songcfg:"))
async def song_cfg_action(call: CallbackQuery, state: FSMContext):
    key = call.data.split(":")[1]
    s = get_settings(ADMIN_ID)

    if key == "genre":
        s["song_genre"] = _cycle(s.get("song_genre"), SONG_GENRES)
    elif key == "mood":
        s["song_mood"] = _cycle(s.get("song_mood"), SONG_MOODS)
    elif key == "vocal":
        s["song_vocal_type"] = _cycle(s.get("song_vocal_type"), SONG_VOCALS)
    elif key == "lang":
        s["song_language"] = _cycle(s.get("song_language"), SONG_LANGS)
    elif key == "bpm":
        s["song_bpm"] = _cycle(int(s.get("song_bpm", 100)), [80, 100, 120, 140, 160])
    elif key == "key":
        s["song_key"] = _cycle(s.get("song_key"), ["Авто", "До мажор", "Ля минор", "Ре мажор", "Ми минор"])
    elif key == "struct":
        s["song_structure"] = _cycle(s.get("song_structure"), SONG_STRUCTS)
    elif key == "dur":
        rows = [[InlineKeyboardButton(text=d, callback_data=f"songdur:set:{d}")] for d in SONG_DURATIONS]
        rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="set:song")])
        await call.message.edit_text("⏱ Выбери длительность песни:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
        await call.answer()
        return
    elif key == "guidance":
        s["song_guidance"] = _cycle(float(s.get("song_guidance", 7.5)), [5.0, 7.5, 10.0, 12.0])
    elif key == "seed":
        s["song_seed"] = None if s.get("song_seed") else 42
    elif key == "instr":
        await state.set_state(States.song_instr)
        await call.message.answer("Напиши инструменты через запятую (или «авто»):")
        await call.answer()
        return
    elif key == "makeclip":
        s["make_clip"] = not s.get("make_clip", False)

    save_settings(ADMIN_ID, s)
    await call.message.edit_reply_markup(reply_markup=song_settings_kb(s))
    await call.answer("Сохранено")


@router.callback_query(F.data.startswith("songdur:set:"))
async def song_dur_set(call: CallbackQuery, state: FSMContext):
    val = call.data.split(":", 2)[2]
    if val == "Своё значение":
        await state.set_state(States.song_duration_custom)
        await call.message.answer("Введи длительность песни: 30, 45с, 1м, 1:30, 2 мин.")
        await call.answer()
        return
    seconds = max(10, min(600, parse_duration(val) or 60))
    s = get_settings(ADMIN_ID)
    s["song_duration_sec"] = seconds
    save_settings(ADMIN_ID, s)
    await call.message.edit_text("🎵 Настройки песен:", reply_markup=song_settings_kb(s))
    await call.answer(f"Длительность песни: {format_duration(seconds)}")


@router.message(States.song_duration_custom)
async def song_dur_custom_save(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    await state.clear()
    seconds = parse_duration(text)
    if not seconds:
        await message.answer("Не понял. Примеры: 30, 45с, 1м, 1:30.")
        return
    seconds = max(10, min(600, seconds))
    s = get_settings(ADMIN_ID)
    s["song_duration_sec"] = seconds
    save_settings(ADMIN_ID, s)
    await message.answer(f"✅ Длительность песни: {format_duration(seconds)}")


@router.message(States.song_instr)
async def song_instr_save(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    await state.clear()
    if _is_menu_text(text):
        await message.answer("Отменено.", reply_markup=main_menu())
        return
    s = get_settings(ADMIN_ID)
    s["song_instruments"] = "" if text.lower() == "авто" else text
    save_settings(ADMIN_ID, s)
    await message.answer(f"✅ Инструменты: {s['song_instruments'] or 'авто'}")


@router.callback_query(F.data == "set:cartoon")
async def open_cartoon_settings(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    await call.message.edit_text("🧸 Настройки мультиков:", reply_markup=cartoon_settings_kb(s))
    await call.answer()


@router.callback_query(F.data.startswith("tooncfg:"))
async def toon_cfg_action(call: CallbackQuery, state: FSMContext):
    key = call.data.split(":")[1]
    s = get_settings(ADMIN_ID)
    if key == "style":
        s["cartoon_style"] = _cycle(s.get("cartoon_style"), CARTOON_STYLES)
    elif key == "consist":
        s["character_consistency"] = _cycle(float(s.get("character_consistency", 0.8)), [0.5, 0.7, 0.8, 0.9, 1.0])
    elif key == "camera":
        s["camera_motion"] = _cycle(s.get("camera_motion"), CAMERAS)
    elif key == "emotion":
        s["scene_emotion"] = _cycle(s.get("scene_emotion"), EMOTIONS)
    elif key == "char":
        await state.set_state(States.toon_char_ref)
        await call.message.answer("Пришли фото/референс персонажа или описание:")
        await call.answer()
        return
    save_settings(ADMIN_ID, s)
    await call.message.edit_reply_markup(reply_markup=cartoon_settings_kb(s))
    await call.answer("Сохранено")


@router.message(States.toon_char_ref)
async def toon_char_save(message: Message, state: FSMContext):
    await state.clear()
    s = get_settings(ADMIN_ID)
    if message.photo:
        s["character_ref"] = message.photo[-1].file_id
        save_settings(ADMIN_ID, s)
        await message.answer("✅ Референс персонажа сохранён (фото).")
        return
    text = (message.text or "").strip()
    if _is_menu_text(text):
        await message.answer("Отменено.", reply_markup=main_menu())
        return
    s["character_ref"] = text
    save_settings(ADMIN_ID, s)
    await message.answer(f"✅ Референс персонажа сохранён: {text[:100]}")


@router.callback_query(F.data == "set:ad")
async def open_ad(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    await call.message.edit_text("📢 Настройки рекламы:", reply_markup=ad_kb(s))
    await call.answer()


@router.callback_query(F.data.startswith("ad:"))
async def ad_action(call: CallbackQuery, state: FSMContext):
    parts = call.data.split(":")
    action = parts[1]
    s = get_settings(ADMIN_ID)
    if action == "toggle":
        s["ad"] = not s.get("ad", False)
    elif action == "text":
        await state.set_state(States.ad_text)
        await call.message.answer("Напиши текст/ссылку канала (@my_channel):")
        await call.answer()
        return
    elif action == "photo":
        await state.set_state(States.ad_photo)
        await call.message.answer("Пришли картинку баннера (PNG/JPG):")
        await call.answer()
        return
    elif action == "video":
        await state.set_state(States.ad_video)
        await call.message.answer("Пришли видео-баннер (MP4, до 10 сек):")
        await call.answer()
        return
    elif action == "pos":
        s["ad_position"] = _cycle(s.get("ad_position", "corner"), ["corner", "center", "top", "bottom"])
    elif action == "dur":
        s["ad_duration"] = _cycle(int(s.get("ad_duration", 5)), [3, 5, 10, 15])
    elif action == "opacity":
        s["ad_opacity"] = _cycle(int(s.get("ad_opacity", 100)), [100, 80, 60, 40])
    elif action == "preset":
        s["ad_preset"] = _cycle(s.get("ad_preset", "soft"), ["soft", "aggressive", "native"])
    elif action == "pre":
        s["ad_preroll"] = not s.get("ad_preroll", False)
    elif action == "mid":
        s["ad_midroll"] = not s.get("ad_midroll", False)
    elif action == "post":
        s["ad_postroll"] = not s.get("ad_postroll", False)
    save_settings(ADMIN_ID, s)
    await call.message.edit_reply_markup(reply_markup=ad_kb(s))
    await call.answer("Сохранено")


@router.message(States.ad_text)
async def save_ad_text(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    await state.clear()
    if _is_menu_text(text):
        await message.answer("Отменено.", reply_markup=main_menu())
        return
    s = get_settings(ADMIN_ID)
    s["ad_text"] = text
    save_settings(ADMIN_ID, s)
    await message.answer(f"✅ Текст рекламы сохранён: {text}")


@router.message(States.ad_photo, F.photo)
async def save_ad_photo(message: Message, state: FSMContext):
    await state.clear()
    s = get_settings(ADMIN_ID)
    s["ad_file_id"] = message.photo[-1].file_id
    s["ad_type"] = "photo"
    save_settings(ADMIN_ID, s)
    await message.answer("✅ Фото-баннер сохранён.")


@router.message(States.ad_photo)
async def cancel_ad_photo(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Отменено.", reply_markup=main_menu())


@router.message(States.ad_video, F.video | F.document)
async def save_ad_video(message: Message, state: FSMContext):
    await state.clear()
    s = get_settings(ADMIN_ID)
    file_id = message.video.file_id if message.video else message.document.file_id
    s["ad_file_id"] = file_id
    s["ad_type"] = "video"
    save_settings(ADMIN_ID, s)
    await message.answer("✅ Видео-баннер сохранён.")


@router.message(States.ad_video)
async def cancel_ad_video(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Отменено.", reply_markup=main_menu())


@router.callback_query(F.data == "set:persona")
async def open_persona(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    await call.message.edit_text("🧠 Настрой персонажа бота:", reply_markup=persona_kb(s))
    await call.answer()


@router.callback_query(F.data.startswith("persona:"))
async def persona_set(call: CallbackQuery):
    parts = call.data.split(":")
    field = parts[1]
    s = get_settings(ADMIN_ID)
    if field == "mood":
        s["bot_mood"] = parts[2]
    elif field == "gender":
        s["bot_gender"] = parts[2]
    elif field == "test":
        await call.message.answer("🧪 Тест стиля: скоро.")
        await call.answer()
        return
    save_settings(ADMIN_ID, s)
    await call.message.edit_reply_markup(reply_markup=persona_kb(s))
    await call.answer("Сохранено")


@router.callback_query(F.data == "set:cloud")
async def open_cloud(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    await call.message.edit_text("☁️ Настройки облака:", reply_markup=cloud_settings_kb(s))
    await call.answer()


@router.callback_query(F.data == "cloud:auto")
async def cloud_auto_toggle(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    s["cloud_auto"] = not s.get("cloud_auto", False)
    save_settings(ADMIN_ID, s)
    await call.message.edit_reply_markup(reply_markup=cloud_settings_kb(s))
    await call.answer("Сохранено")


@router.callback_query(F.data == "cloud:provider")
async def cloud_provider_toggle(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    s["cloud_provider"] = "google" if s.get("cloud_provider", "yandex") == "yandex" else "yandex"
    save_settings(ADMIN_ID, s)
    await call.message.edit_reply_markup(reply_markup=cloud_settings_kb(s))
    await call.answer("Сохранено")


@router.callback_query(F.data.startswith("cloud:save:"))
async def cloud_save_click(call: CallbackQuery):
    parts = call.data.split(":")
    asset_type = parts[2]
    asset_id = int(parts[3])
    tid = enqueue(ADMIN_ID, "export_cloud", {"asset_type": asset_type, "asset_id": asset_id, "target": "yandex"})
    await call.message.answer(f"☁️ Экспорт задачи #{asset_id} в Яндекс.Диск запущен (задача #{tid}).")
    await call.answer()


@router.callback_query(F.data.startswith("auto:"))
async def auto_callback(call: CallbackQuery, state: FSMContext):
    mode = call.data.split(":")[1]
    await state.clear()
    s = get_settings(ADMIN_ID)
    if mode == "clip":
        tid = enqueue(ADMIN_ID, "clip", {"topic": "AUTO", "auto": True, "settings": s})
        await call.message.answer(f"🤖 Задача #{tid}: ИИ сам придумает трендовую тему.")
    elif mode == "cartoon":
        tid = enqueue(ADMIN_ID, "cartoon", {"topic": "AUTO", "auto": True, "settings": s})
        await call.message.answer(f"🤖 Задача #{tid}: ИИ сам придумает идею мультика.")
    elif mode == "song":
        tid = enqueue(ADMIN_ID, "song", {"prompt": "AUTO", "auto": True, "settings": s})
        await call.message.answer(f"🤖 Задача #{tid}: ИИ сам придумает тему и текст песни.")
    await call.answer()


@router.message(F.text == "🎬 Создать клип")
async def ask_topic(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(States.clip_prompt)
    await message.answer("Напиши тему или сценарий ролика. Или нажми «Придумай сам»:", reply_markup=auto_inline_kb("clip"))


@router.message(States.clip_prompt)
async def create_clip(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    await state.clear()
    if text in MENU_TEXTS:
        await message.answer("🚀 Выбери действие:", reply_markup=main_menu())
        return
    s = get_settings(ADMIN_ID)
    auto = _is_auto(text)
    topic = "AUTO" if auto else text
    task_id = enqueue(ADMIN_ID, "clip", {"topic": topic, "auto": auto, "settings": s})
    dur = int(s.get("duration_sec") or 60)
    scenes = int(s.get("clips") or max(1, (dur + 9) // 10))
    est = max(15, scenes * 12)
    await message.answer(
        f"🎬 Задача #{task_id} в очереди.\n"
        f"Тема: {'🤖 ИИ придумает сам' if auto else text}\n"
        f"Длительность: {format_duration(dur)}\n"
        f"⏳ Ориентировочно: ~{est} сек."
    )


@router.message(F.text == "🧸 Мультик")
async def ask_cartoon(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(States.cartoon_prompt)
    await message.answer("Напиши идею мультика (сюжет, персонажи) или нажми «Придумай сам»:", reply_markup=auto_inline_kb("cartoon"))


@router.message(States.cartoon_prompt)
async def create_cartoon(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    await state.clear()
    if text in MENU_TEXTS:
        await message.answer("🚀 Выбери действие:", reply_markup=main_menu())
        return
    s = get_settings(ADMIN_ID)
    auto = _is_auto(text)
    topic = "AUTO" if auto else text
    task_id = enqueue(ADMIN_ID, "cartoon", {"topic": topic, "auto": auto, "settings": s})
    await message.answer(
        f"🧸 Мультик в очереди (задача #{task_id}).\n"
        f"Тема: {'🤖 ИИ придумает сам' if auto else text}\nСтиль: {s.get('cartoon_style')}."
    )


@router.message(F.text == "🖼 Видео по фото")
async def ask_photo_video(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(States.photo_wait)
    await message.answer("Пришли фото, затем описание (или напиши «сам»):")


@router.message(States.photo_wait, F.photo)
async def photo_received(message: Message, state: FSMContext):
    await state.update_data(photo_file_id=message.photo[-1].file_id)
    await state.set_state(States.photo_topic)
    await message.answer("Фото принято. Напиши описание/тему (или «сам»):")


@router.message(States.photo_topic)
async def photo_topic_received(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    d = await state.get_data()
    await state.clear()
    file_id = d.get("photo_file_id")
    if not file_id:
        await message.answer("Фото не найдено. Нажми «🖼 Видео по фото» и пришли фото заново.")
        return
    s = get_settings(ADMIN_ID)
    auto = _is_auto(text)
    topic = "AUTO" if auto else text
    tid = enqueue(ADMIN_ID, "photo_video", {"file_id": file_id, "topic": topic, "auto": auto, "settings": s})
    await message.answer(f"🖼 Задача #{tid}: видео по фото. Ожидание ~20–30 сек.")


@router.message(F.text == "🎵 Видео под трек")
async def ask_track_video(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(States.track_wait)
    await message.answer("Пришли аудиофайл или ссылку на трек:")


@router.message(States.track_wait, F.audio | F.document | F.text)
async def track_received(message: Message, state: FSMContext):
    await state.clear()
    s = get_settings(ADMIN_ID)
    audio_url = ""
    if message.audio:
        r = httpx.get(f"https://api.telegram.org/bot{BOT_TOKEN}/getFile", params={"file_id": message.audio.file_id}, timeout=30)
        path = r.json()["result"]["file_path"]
        data = httpx.get(f"https://api.telegram.org/file/bot{BOT_TOKEN}/{path}", timeout=120).content
        audio_url = upload_file_to_storage(f"tracks/{message.audio.file_id}.mp3", data, "audio/mpeg")
    elif message.text:
        audio_url = message.text.strip()
    if not audio_url:
        await message.answer("Не понял трек. Пришли аудио или ссылку.")
        return
    tid = enqueue(ADMIN_ID, "track_video", {"audio_url": audio_url, "settings": s})
    await message.answer(f"🎵 Задача #{tid}: видео под трек. Ожидание ~25–35 сек.")


@router.message(F.text == "🎭 Мои модели")
async def models_menu(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("🎭 Мои модели: скоро. Пока референс в «Настройки → Мультики».")


@router.message(F.text == "🎞️ Сериал/Фильм")
async def series_menu(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(States.series_title)
    await message.answer(
        "🎞️ Сериал/Фильм.\n"
        "Напиши название и идею (например: «Космические коты — коты исследуют галактику»):"
    )


@router.message(States.series_title)
async def series_title_received(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if _is_menu_text(text):
        await state.clear()
        await message.answer("Отменено.", reply_markup=main_menu())
        return
    await state.update_data(series_title=text)
    await state.set_state(States.series_duration)
    await message.answer(f"Идея: {text[:100]}\nВыбери длительность эпизода:", reply_markup=series_duration_kb())


@router.callback_query(F.data.startswith("seriesdur:"))
async def series_dur_set(call: CallbackQuery, state: FSMContext):
    val = call.data.split(":")[1]
    seconds = max(10, min(1800, int(val)))
    d = await state.get_data()
    title = d.get("series_title") or "Сериал"
    await state.clear()
    s = get_settings(ADMIN_ID)
    ts = dict(s)
    ts["duration_sec"] = seconds
    ts["clips"] = max(1, min(30, (seconds + 9) // 10))
    tid = enqueue(ADMIN_ID, "series", {"title": title, "duration_sec": seconds, "settings": ts})
    await call.message.answer(
        f"🎞️ Задача #{tid}: сериал/фильм «{title[:80]}».\n"
        f"Длительность эпизода: {format_duration(seconds)}."
    )
    await call.answer()


@router.message(F.text == "🎤 ИИ-Артист")
async def artist_start(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    artists = list_artists(ADMIN_ID)
    txt = "🎤 Твои ИИ-артисты:\n"
    if artists:
        for a in artists[:10]:
            txt += f"• #{a['id']} {a['name']} — голос: {a['voice']}, стиль: {a['style']}\n"
    else:
        txt += "Пока никого нет.\n"
    txt += "\nНапиши имя нового артиста:"
    await state.set_state(States.artist_name)
    await message.answer(txt)


@router.message(States.artist_name)
async def artist_name_set(message: Message, state: FSMContext):
    name = (message.text or "").strip()
    if _is_menu_text(name):
        await state.clear()
        await message.answer("🚀 Выбери действие:", reply_markup=main_menu())
        return
    await state.update_data(artist_name=name)
    await state.set_state(States.artist_voice)
    await message.answer(f"Имя: {name}. Выбери голос:", reply_markup=voice_choice_kb("artist_voice"))


@router.callback_query(F.data.startswith("artist_voice:"))
async def artist_voice_set(call: CallbackQuery, state: FSMContext):
    voice = call.data.split(":")[1]
    await state.update_data(artist_voice=voice)
    await state.set_state(States.artist_style)
    await call.message.answer("Напиши стиль/жанр артиста (поп, рок, шансон, рэп):")
    await call.answer()


@router.message(States.artist_style)
async def artist_style_set(message: Message, state: FSMContext):
    style = (message.text or "").strip()
    if _is_menu_text(style):
        await state.clear()
        await message.answer("🚀 Выбери действие:", reply_markup=main_menu())
        return
    d = await state.get_data()
    await state.clear()
    artist = add_artist(ADMIN_ID, d["artist_name"], d["artist_voice"], style)
    await message.answer(
        f"✅ Артист создан: #{artist['id']} {artist['name']} (голос {artist['voice']}, стиль {artist['style']})",
        reply_markup=main_menu()
    )


@router.message(F.text == "🎼 Создать песню")
async def song_start(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    s = get_settings(ADMIN_ID)
    await state.set_state(States.song_topic)
    await message.answer(
        "🎼 Напиши тему песни или текст. Или нажми «Придумай сам».\n"
        f"Настройки: {s.get('song_genre')}, {s.get('song_mood')}, BPM {s.get('song_bpm')}, "
        f"вокал {s.get('song_vocal_type')}, длительность {format_duration(int(s.get('song_duration_sec') or 60))}.\n"
        f"Сразу делать клип: {'ВКЛ ✅' if s.get('make_clip') else 'ВЫКЛ ❌'}.",
        reply_markup=auto_inline_kb("song")
    )


@router.message(States.song_topic)
async def song_create(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    await state.clear()
    if text in MENU_TEXTS:
        await message.answer("🚀 Выбери действие:", reply_markup=main_menu())
        return
    s = get_settings(ADMIN_ID)
    auto = _is_auto(text)
    prompt = "AUTO" if auto else text
    task_id = enqueue(ADMIN_ID, "song", {"prompt": prompt, "auto": auto, "settings": s})
    await message.answer(f"🎼 Задача #{task_id} в очереди. Пришлю песню и обложку.")


@router.message(F.text == "🎵 Клип под песню")
async def mv_start(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    tracks = list_tracks(ADMIN_ID, 8)
    if not tracks:
        await message.answer("🎵 Кнопка неактивна: пока нет готовых песен. Сначала нажми «🎼 Создать песню».")
        return
    txt = "🎵 Последние песни (кнопка активна):\n"
    for t in tracks:
        txt += f"• #{t['id']} {t['title']} ({t.get('vocal_type')})\n"
    txt += "\nНапиши id песни:"
    await state.set_state(States.mv_track)
    await message.answer(txt)


@router.message(States.mv_track)
async def mv_create(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    await state.clear()
    if _is_menu_text(text) or not text.isdigit():
        await message.answer("Нужно числовое id.")
        return
    track_id = int(text)
    s = get_settings(ADMIN_ID)
    task_id = enqueue(ADMIN_ID, "music_video", {"track_id": track_id, "settings": s})
    await message.answer(f"🎵 Клип под песню #{track_id} в очереди (задача #{task_id}).")


@router.message(F.text == "💿 Альбомы")
async def albums_start(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    albums = list_albums(ADMIN_ID)
    txt = "💿 Твои альбомы:\n"
    if albums:
        for a in albums[:10]:
            txt += f"• #{a['id']} {a['title']}\n"
    else:
        txt += "Пока нет альбомов.\n"
    txt += "\nНапиши название нового альбома:"
    await state.set_state(States.album_title)
    await message.answer(txt)


@router.message(States.album_title)
async def album_create(message: Message, state: FSMContext):
    title = (message.text or "").strip()
    await state.clear()
    if _is_menu_text(title):
        await message.answer("🚀 Выбери действие:", reply_markup=main_menu())
        return
    album = add_album(ADMIN_ID, title)
    await message.answer(f"✅ Альбом создан: #{album['id']} «{album['title']}»", reply_markup=main_menu())


@router.message(F.text == "🧑‍💻 Блогеры")
async def bloggers_menu(message: Message, state: FSMContext):
    await state.clear()
    if message.from_user.id != ADMIN_ID:
        return
    bloggers = list_bloggers(ADMIN_ID)
    txt = "🧑‍💻 Твои блогеры:\n"
    if bloggers:
        for b in bloggers[:8]:
            txt += f"• #{b['id']} {b['name']} — {b.get('niche')}, голос {b.get('voice')}\n"
    else:
        txt += "Пока никого нет.\n"
    await message.answer(txt + "\nВыбери действия:", reply_markup=blogger_menu_kb(bloggers))


@router.callback_query(F.data == "blogger:list")
async def bloggers_list_cb(call: CallbackQuery):
    bloggers = list_bloggers(ADMIN_ID)
    await call.message.answer("🧑‍💻 Блогеры:", reply_markup=blogger_menu_kb(bloggers))
    await call.answer()


@router.callback_query(F.data == "blogger:new")
async def blogger_new(call: CallbackQuery, state: FSMContext):
    await state.set_state(States.blogger_name)
    await call.message.answer("Введи имя блогера:")
    await call.answer()


@router.message(States.blogger_name)
async def blogger_name_set(message: Message, state: FSMContext):
    name = (message.text or "").strip()
    if _is_menu_text(name):
        await state.clear()
        await message.answer("Отменено.", reply_markup=main_menu())
        return
    await state.update_data(blogger_name=name)
    await state.set_state(States.blogger_niche)
    await message.answer(f"Имя: {name}. Напиши нишу:")


@router.message(States.blogger_niche)
async def blogger_niche_set(message: Message, state: FSMContext):
    niche = (message.text or "").strip()
    if _is_menu_text(niche):
        await state.clear()
        await message.answer("Отменено.", reply_markup=main_menu())
        return
    await state.update_data(blogger_niche=niche)
    await state.set_state(States.blogger_char)
    await message.answer(f"Ниша: {niche}. Опиши характер:")


@router.message(States.blogger_char)
async def blogger_char_set(message: Message, state: FSMContext):
    char = (message.text or "").strip()
    if _is_menu_text(char):
        await state.clear()
        await message.answer("Отменено.", reply_markup=main_menu())
        return
    await state.update_data(blogger_char=char)
    await state.set_state(None)
    await message.answer(f"Характер: {char}. Выбери голос блогера:", reply_markup=voice_choice_kb("blogger_voice"))


@router.callback_query(F.data.startswith("blogger_voice:"))
async def blogger_voice_set(call: CallbackQuery, state: FSMContext):
    voice = call.data.split(":")[1]
    d = await state.get_data()
    await state.clear()
    if not d.get("blogger_name"):
        await call.answer("Сначала создай блогера", show_alert=True)
        return
    b = add_blogger(ADMIN_ID, d["blogger_name"], d.get("blogger_niche", ""), d.get("blogger_char", ""), voice)
    await call.message.answer(
        f"✅ Блогер создан: #{b['id']} {b['name']} ({b['niche']}, {b['character']}, голос {b['voice']})",
        reply_markup=blogger_actions_kb(b["id"])
    )
    await call.answer()


@router.callback_query(F.data.startswith("blogger:use:"))
async def blogger_use(call: CallbackQuery):
    bid = int(call.data.split(":")[2])
    b = get_blogger(bid)
    if not b:
        await call.answer("Не найден", show_alert=True)
        return
    s = get_settings(ADMIN_ID)
    s["active_blogger_id"] = bid
    save_settings(ADMIN_ID, s)
    await call.message.answer(f"🧑‍💻 Активный блогер: {b['name']} ({b['niche']})", reply_markup=blogger_actions_kb(bid))
    await call.answer()


@router.callback_query(F.data.startswith("blogger:del:"))
async def blogger_del(call: CallbackQuery):
    bid = int(call.data.split(":")[2])
    from bot.config import SUPABASE_URL, SUPABASE_KEY
    httpx.delete(f"{SUPABASE_URL}/rest/v1/bloggers?id=eq.{bid}", headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"}, timeout=15)
    await call.answer("Удалён")
    bloggers = list_bloggers(ADMIN_ID)
    await call.message.answer("🧑‍💻 Блогеры:", reply_markup=blogger_menu_kb(bloggers))


@router.callback_query(F.data.startswith("blogger:post:"))
async def blogger_post(call: CallbackQuery, state: FSMContext):
    bid = int(call.data.split(":")[2])
    b = get_blogger(bid)
    if not b:
        await call.answer("Не найден", show_alert=True)
        return
    await state.set_state(States.blogger_topic)
    await state.update_data(blogger_id=bid)
    await call.message.answer(f"🧑‍💻 Пишем пост от {b['name']} ({b['niche']}).\nНапиши тему (или «придумай сам»).")
    await call.answer()


@router.callback_query(F.data.startswith("blogger:auto:"))
async def blogger_auto(call: CallbackQuery):
    bid = int(call.data.split(":")[2])
    b = get_blogger(bid)
    if not b:
        await call.answer("Не найден", show_alert=True)
        return
    s = get_settings(ADMIN_ID)
    task_id = enqueue(ADMIN_ID, "blogger_post", {"blogger": b, "auto": True, "settings": s})
    await call.message.answer(f"🤖 Задача #{task_id}: {b['name']} сам придумает тему и сделает ролик.")
    await call.answer()


@router.message(States.blogger_topic)
async def blogger_topic_create(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    d = await state.get_data()
    await state.clear()
    if _is_menu_text(text):
        await message.answer("Отменено.", reply_markup=main_menu())
        return
    bid = int(d.get("blogger_id") or 0)
    b = get_blogger(bid)
    if not b:
        await message.answer("Блогер не найден.")
        return
    s = get_settings(ADMIN_ID)
    auto = _is_auto(text)
    topic = "AUTO" if auto else text
    task_id = enqueue(ADMIN_ID, "blogger_post", {"blogger": b, "topic": topic, "auto": auto, "settings": s})
    await message.answer(f"🎬 Задача #{task_id}: {b['name']} готовит пост.")


@router.message(F.text == "🎥 ИИ-Стримеры")
async def streamers_menu(message: Message, state: FSMContext):
    await state.clear()
    if message.from_user.id != ADMIN_ID:
        return
    streamers = list_streamers(ADMIN_ID)
    txt = "🎥 Твои ИИ-стримеры:\n"
    if streamers:
        for st in streamers[:8]:
            txt += f"• #{st['id']} {st['name']} — {st.get('style')}, эпизодов: {st.get('episodes')}\n"
    else:
        txt += "Пока никого нет.\n"
    await message.answer(txt + "\nВыбери действия:", reply_markup=streamer_menu_kb(streamers))


@router.callback_query(F.data == "streamer:list")
async def streamers_list_cb(call: CallbackQuery):
    streamers = list_streamers(ADMIN_ID)
    await call.message.answer("🎥 ИИ-Стримеры:", reply_markup=streamer_menu_kb(streamers))
    await call.answer()


@router.callback_query(F.data == "streamer:new")
async def streamer_new(call: CallbackQuery, state: FSMContext):
    await state.set_state(States.streamer_name)
    await call.message.answer("Введи имя стримера:")
    await call.answer()


@router.message(States.streamer_name)
async def streamer_name_set(message: Message, state: FSMContext):
    name = (message.text or "").strip()
    if _is_menu_text(name):
        await state.clear()
        await message.answer("Отменено.", reply_markup=main_menu())
        return
    await state.update_data(streamer_name=name)
    await state.set_state(States.streamer_style)
    await message.answer(f"Имя: {name}. Напиши стиль:")


@router.message(States.streamer_style)
async def streamer_style_set(message: Message, state: FSMContext):
    style = (message.text or "").strip()
    if _is_menu_text(style):
        await state.clear()
        await message.answer("Отменено.", reply_markup=main_menu())
        return
    await state.update_data(streamer_style=style)
    await state.set_state(States.streamer_topics)
    await message.answer(f"Стиль: {style}. Напиши темы/категории:")


@router.message(States.streamer_topics)
async def streamer_topics_set(message: Message, state: FSMContext):
    topics = (message.text or "").strip()
    if _is_menu_text(topics):
        await state.clear()
        await message.answer("Отменено.", reply_markup=main_menu())
        return
    await state.update_data(streamer_topics=topics)
    await state.set_state(None)
    await message.answer(f"Темы: {topics}. Выбери голос стримера:", reply_markup=voice_choice_kb("streamer_voice"))


@router.callback_query(F.data.startswith("streamer_voice:"))
async def streamer_voice_set(call: CallbackQuery, state: FSMContext):
    voice = call.data.split(":")[1]
    d = await state.get_data()
    await state.clear()
    if not d.get("streamer_name"):
        await call.answer("Сначала создай стримера", show_alert=True)
        return
    st = add_streamer(ADMIN_ID, d["streamer_name"], d.get("streamer_style", ""), d.get("streamer_topics", ""), voice)
    await call.message.answer(
        f"✅ Стример создан: #{st['id']} {st['name']} ({st['style']}, голос {st['voice']})",
        reply_markup=streamer_actions_kb(st["id"])
    )
    await call.answer()


@router.callback_query(F.data.startswith("streamer:use:"))
async def streamer_use(call: CallbackQuery):
    sid = int(call.data.split(":")[2])
    st = get_streamer(sid)
    if not st:
        await call.answer("Не найден", show_alert=True)
        return
    s = get_settings(ADMIN_ID)
    s["active_streamer_id"] = sid
    save_settings(ADMIN_ID, s)
    await call.message.answer(f"🎥 Активный стример: {st['name']}", reply_markup=streamer_actions_kb(sid))
    await call.answer()


@router.callback_query(F.data.startswith("streamer:del:"))
async def streamer_del(call: CallbackQuery):
    sid = int(call.data.split(":")[2])
    from bot.config import SUPABASE_URL, SUPABASE_KEY
    httpx.delete(f"{SUPABASE_URL}/rest/v1/streamers?id=eq.{sid}", headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"}, timeout=15)
    await call.answer("Удалён")
    streamers = list_streamers(ADMIN_ID)
    await call.message.answer("🎥 ИИ-Стримеры:", reply_markup=streamer_menu_kb(streamers))


@router.callback_query(F.data.startswith("streamer:episode:"))
async def streamer_episode(call: CallbackQuery):
    sid = int(call.data.split(":")[2])
    st = get_streamer(sid)
    if not st:
        await call.answer("Не найден", show_alert=True)
        return
    s = get_settings(ADMIN_ID)
    task_id = enqueue(ADMIN_ID, "streamer_episode", {"streamer": st, "kind": "talk", "settings": s})
    await call.message.answer(f"🎥 Задача #{task_id}: эпизод стрима от {st['name']}.")
    await call.answer()


@router.callback_query(F.data.startswith("streamer:music:"))
async def streamer_music(call: CallbackQuery):
    sid = int(call.data.split(":")[2])
    st = get_streamer(sid)
    if not st:
        await call.answer("Не найден", show_alert=True)
        return
    s = get_settings(ADMIN_ID)
    task_id = enqueue(ADMIN_ID, "streamer_episode", {"streamer": st, "kind": "music", "settings": s})
    await call.message.answer(f"🎵 Задача #{task_id}: музыкальный стрим от {st['name']}.")
    await call.answer()


@router.callback_query(F.data.startswith("pub:"))
async def pub_choice(call: CallbackQuery):
    _, target, asset_type, asset_id_s = call.data.split(":")
    asset_id = int(asset_id_s)
    task_id = enqueue(ADMIN_ID, "publish_job", {"asset_type": asset_type, "asset_id": asset_id, "target": target})
    await call.message.answer(f"📤 Публикация #{task_id} принята (цель: {target}).")
    await call.answer()


@router.message(F.text == "📋 Мои задачи")
async def show_tasks(message: Message, state: FSMContext):
    await state.clear()
    if message.from_user.id != ADMIN_ID:
        return
    tasks = list_tasks(ADMIN_ID)
    if not tasks:
        await message.answer("Задач пока нет.")
        return
    emoji = {"queued": "⏳", "processing": "⚙️", "done": "✅", "error": "❌", "cancelled": "🚫"}
    lines = []
    kb = []
    for t in tasks:
        prog = f" · {t.get('progress')}" if t.get("progress") else ""
        eta = _task_eta(t)
        lines.append(f"{emoji.get(t['status'], '❔')} #{t['id']} · {t['type']} · {t['status']}{prog}{eta}")
        if t["status"] == "queued":
            kb.append([InlineKeyboardButton(text=f"⚡ Ускорить #{t['id']}", callback_data=f"task:boost:{t['id']}")])
        if t["status"] in ("queued", "processing"):
            kb.append([InlineKeyboardButton(text=f"🚫 Отменить #{t['id']}", callback_data=f"task:cancel:{t['id']}")])
    await message.answer(
        "📋 Последние задачи:\n" + "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb) if kb else None
    )


@router.callback_query(F.data.startswith("task:cancel:"))
async def task_cancel(call: CallbackQuery):
    tid = int(call.data.split(":")[2])
    cancel_task(tid)
    await call.answer("Отменена")
    await call.message.answer(f"🚫 Задача #{tid} отменена.")


@router.callback_query(F.data.startswith("task:boost:"))
async def task_boost(call: CallbackQuery):
    tid = int(call.data.split(":")[2])
    boost_task(tid)
    await call.answer("Ускорена")
    await call.message.answer(f"⚡ Задача #{tid} поднята в очереди.")


@router.message(F.text == "ℹ️ Инфо")
async def info(message: Message, state: FSMContext):
    await state.clear()
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer(
        "ℹ️ **AI-видеофабрика**\n\n"
        "🎬 Создать клип — тема или «Придумай сам». Длительность: 10/30/45 сек, 1/5/10 мин, своё значение.\n"
        "🧸 Мультик — идея или авто; стиль/референс в настройках мультиков.\n"
        "🎼 Создать песню — тема или авто; жанр, BPM, вокал, длительность — в настройках песен.\n"
        "🎤 ИИ-Артист — имя, голос, стиль.\n"
        "💿 Альбомы — создать альбом для группировки треков.\n"
        "🎵 Клип под песню — кнопка активна, если есть песни; id песни → клип.\n"
        "🧑‍💻 Блогеры — создать блогера и генерировать посты/ролики.\n"
        "🎥 ИИ-Стримеры — создать стримера и запускать эпизоды/музыкальные стримы.\n"
        "🖼 Видео по фото — пришли фото и тему → видео.\n"
        "🎵 Видео под трек — пришли аудио/ссылку → видео.\n"
        "🎞️ Сериал/Фильм — сначала спросит название, идею и длительность эпизода.\n"
        "⚙️ Настройки — видео, голос, песни, мультики, реклама, персона, облако, «💾 Сохранить настройки».\n"
        "🧪 Тест — быстрое видео/песня 10 сек для проверки.\n"
        "📋 Мои задачи — статус, прогресс, остаток времени, ускорение/отмена."
    )
