import re
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from bot.config import ADMIN_ID
from bot.keyboards import (
    main_menu, settings_menu_kb, video_settings_kb, video_adv_kb, voice_kb,
    song_settings_kb, cartoon_settings_kb, ad_kb, persona_kb,
    cartoon_style_kb, publish_choice_kb, auto_inline_kb, soon_kb,
    blogger_menu_kb, blogger_actions_kb, streamer_menu_kb, streamer_actions_kb,
    voice_choice_kb, cloud_settings_kb,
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
    add_export, list_exports,
)

router = Router()


class States(StatesGroup):
    clip_prompt = State()
    cartoon_prompt = State()
    duration_custom = State()
    ad_text = State()
    ad_photo = State()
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
    cloud_wait = State()


MENU_TEXTS = {
    "🎬 Создать клип",
    "🧸 Мультик",
    "🎼 Создать песню",
    "🎤 ИИ-Артист",
    "💿 Альбомы",
    "🎵 Клип под песню",
    "🧑‍💻 Блогеры",
    "🎥 ИИ-Стримеры",
    "🖼 Видео по фото",
    "🎵 Видео под трек",
    "🎭 Мои модели",
    "🎞️ Сериал/Фильм",
    "⚙️ Настройки",
    "📋 Мои задачи",
    "🔮 Скоро",
    "ℹ️ Инфо",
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
        val = float(m.group(1).replace(",", "."))
        return int(round(val * 60))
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
    await message.answer(
        "🔮 Эти функции уже в проекте и включатся по мере готовности воркера:",
        reply_markup=soon_kb()
    )


@router.callback_query(F.data == "menu:settings")
async def back_settings(call: CallbackQuery):
    await call.message.edit_text("⚙️ Выбери раздел:", reply_markup=settings_menu_kb())
    await call.answer()


@router.callback_query(F.data == "menu:main")
async def back_main(call: CallbackQuery):
    await call.message.answer("🏠 Главное меню", reply_markup=main_menu())
    await call.answer()


@router.callback_query(F.data.startswith("soon:"))
async def soon_callback(call: CallbackQuery, state: FSMContext):
    what = call.data.split(":")[1]
    await state.clear()
    s = get_settings(ADMIN_ID)
    if what == "photo":
        tid = enqueue(ADMIN_ID, "photo_video", {"auto": True, "settings": s})
        await call.message.answer(f"🖼 Задача #{tid} принята (видео по фото).")
    elif what == "track":
        tid = enqueue(ADMIN_ID, "track_video", {"auto": True, "settings": s})
        await call.message.answer(f"🎵 Задача #{tid} (видео под трек) принята.")
    elif what == "series":
        tid = enqueue(ADMIN_ID, "series", {"auto": True, "settings": s})
        await call.message.answer(f"🎞️ Задача #{tid} (сериал/фильм) принята.")
    elif what == "models":
        await call.message.answer("🎭 Мои модели: скоро. Пока референс в «Настройки → Мультики».")
    elif what == "cloud":
        await call.message.answer("☁️ Облако: скоро. Раздел подключается через «Настройки → ☁️ Облако».")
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
    await call.message.edit_text(
        "⏱ Выбери длительность видео:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await call.answer()


@router.callback_query(F.data.startswith("dur:set:"))
async def dur_set(call: CallbackQuery, state: FSMContext):
    val = call.data.split(":", 2)[2]
    if val == "Своё значение":
        await state.set_state(States.duration_custom)
        await call.message.answer("Введи длительность: 30, 45с, 1м, 1:30, 1м30с, 5 мин.")
        await call.answer()
        return
    seconds = parse_duration(val) or 60
    seconds = max(5, min(1800, seconds))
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


@router.callback_query(F.data == "voice:profiles")
async def voice_profiles(call: CallbackQuery):
    await call.message.answer("🎤 Профили голоса: скоро.")
    await call.answer()


@router.callback_query(F.data.startswith("voice:"))
async def voice_action(call: CallbackQuery):
    parts = call.data.split(":")
    action = parts[1]
    if action == "profiles":
        await call.answer("Скоро")
        return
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
    seconds = parse_duration(val) or 60
    seconds = max(10, min(600, seconds))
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
        await call.message.answer("🎞 Видео-баннер: скоро.")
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
    await message.answer("✅ Баннер рекламы сохранён.")


@router.message(States.ad_photo)
async def cancel_ad_photo(message: Message, state: FSMContext):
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


@router.callback_query(F.data == "set:autopost")
async def open_autopost(call: CallbackQuery):
    await call.message.answer("🚀 Автопостинг: скоро.")
    await call.answer()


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
    tid = enqueue(ADMIN_ID, "export_cloud", {
        "asset_type": asset_type,
        "asset_id": asset_id,
        "target": "yandex",
    })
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
    await message.answer(
        "Напиши тему или сценарий ролика. Или нажми «Придумай сам»:",
        reply_markup=auto_inline_kb("clip")
    )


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
    await message.answer(
        f"🎬 Задача #{task_id} в очереди.\n"
        f"Тема: {'🤖 ИИ придумает сам' if auto else text}\n"
        f"Длительность: {format_duration(dur)}"
    )


@router.message(F.text == "🧸 Мультик")
async def ask_cartoon(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(States.cartoon_prompt)
    await message.answer(
        "Напиши идею мультика (сюжет, персонажи) или нажми «Придумай сам»:",
        reply_markup=auto_inline_kb("cartoon")
    )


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
        f"Тема: {'🤖 ИИ придумает сам' if auto else text}\n"
        f"Стиль: {s.get('cartoon_style')}."
    )


@router.message(F.text == "🖼 Видео по фото")
async def ask_photo_video(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("🖼 Видео по фото: скоро. Пока доступен «🔮 Скоро».")


@router.message(F.text == "🎵 Видео под трек")
async def ask_track_video(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("🎵 Видео под трек: скоро. Используй «🎼 Создать песню».")


@router.message(F.text == "🎭 Мои модели")
async def models_menu(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("🎭 Мои модели: скоро. Пока референс в «Настройки → Мультики».")


@router.message(F.text == "🎞️ Сериал/Фильм")
async def series_menu(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("🎞️ Сериал/Фильм: скоро.")


@router.message(F.text == "🎤 ИИ-Артист")
async def artist_start(message: Message, state:
