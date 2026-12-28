from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from bot.config import ADMIN_ID
from bot.keyboards import (
    main_menu, settings_menu_kb, video_settings_kb, voice_kb,
    song_settings_kb, cartoon_settings_kb, ad_kb, persona_kb,
    cartoon_style_kb, publish_choice_kb, auto_inline_kb,
    VOICES, CARTOON_STYLES, DURATIONS,
    SONG_GENRES, SONG_MOODS, SONG_VOCALS, SONG_LANGS, SONG_STRUCTS,
)
from bot.storage import (
    get_settings, save_settings, enqueue, list_tasks,
    list_artists, add_artist, list_albums, add_album, list_tracks,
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
    album_title = State()
    mv_track = State()
    song_instr = State()
    toon_char_ref = State()


MENU_TEXTS = {
    "🎬 Создать клип",
    "🧸 Мультик",
    "🎼 Создать песню",
    "🎤 ИИ-Артист",
    "💿 Альбомы",
    "🎵 Клип под песню",
    "⚙️ Настройки",
    "📋 Мои задачи",
    "ℹ️ Инфо",
}

AUTO_WORDS = ("придумай", "сам", "авто", "тренд", "популяр", "рандом", "на свой вкус", "любую тему")

CYCLES = {
    "clips": [4, 6, 8, 12, 20],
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


@router.callback_query(F.data == "menu:settings")
async def back_settings(call: CallbackQuery):
    await call.message.edit_text("⚙️ Выбери раздел:", reply_markup=settings_menu_kb())
    await call.answer()


@router.callback_query(F.data == "menu:main")
async def back_main(call: CallbackQuery):
    await call.message.answer("🏠 Главное меню", reply_markup=main_menu())
    await call.answer()


# ---------------- Видео / длительность ----------------

@router.callback_query(F.data == "set:video")
async def open_video(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    await call.message.edit_text("🎬 Видео и длительность:", reply_markup=video_settings_kb(s))
    await call.answer()


@router.callback_query(F.data == "cfg:duration")
async def cfg_duration(call: CallbackQuery):
    rows = [[InlineKeyboardButton(text=d, callback_data=f"dur:set:{d}")] for d in DURATIONS]
    await call.message.edit_text("⏱ Выбери длительность:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await call.answer()


@router.callback_query(F.data.startswith("dur:set:"))
async def dur_set(call: CallbackQuery, state: FSMContext):
    val = call.data.split(":", 2)[2]
    if val == "Своё значение":
        await state.set_state(States.duration_custom)
        await call.message.answer("Введи длительность в минутах (целое число от 1 до 30):")
        await call.answer()
        return
    minutes = int(val.split()[0])
    s = get_settings(ADMIN_ID)
    s["duration_min"] = minutes
    s["duration_custom"] = None
    s["clips"] = max(6, minutes * 6)
    save_settings(ADMIN_ID, s)
    await call.message.edit_text("🎬 Видео и длительность:", reply_markup=video_settings_kb(s))
    await call.answer(f"Длительность: {minutes} мин")


@router.message(States.duration_custom)
async def dur_custom_save(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    await state.clear()
    if not text.isdigit() or int(text) < 1 or int(text) > 30:
        await message.answer("Нужно число от 1 до 30. Нажми «⚙️ Настройки» и повтори.")
        return
    minutes = int(text)
    s = get_settings(ADMIN_ID)
    s["duration_min"] = minutes
    s["duration_custom"] = minutes
    s["clips"] = max(6, minutes * 6)
    save_settings(ADMIN_ID, s)
    await message.answer(f"✅ Длительность: {minutes} мин")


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


# ---------------- Голос ----------------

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


# ---------------- Настройки песен ----------------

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
        s["song_duration_sec"] = _cycle(int(s.get("song_duration_sec", 60)), [30, 60, 120, 180])
    elif key == "guidance":
        s["song_guidance"] = _cycle(float(s.get("song_guidance", 7.5)), [5.0, 7.5, 10.0, 12.0])
    elif key == "seed":
        s["song_seed"] = None if s.get("song_seed") else 42
    elif key == "instr":
        await state.set_state(States.song_instr)
        await call.message.answer("Напиши инструменты через запятую (или «авто»):")
        await call.answer()
        return

    save_settings(ADMIN_ID, s)
    await call.message.edit_reply_markup(reply_markup=song_settings_kb(s))
    await call.answer("Сохранено")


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


# ---------------- Настройки мультиков ----------------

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
        s["camera_motion"] = _cycle(s.get("camera_motion"), ["Ken Burns", "Статично", "Панорама", "Зум"])
    elif key == "emotion":
        s["scene_emotion"] = _cycle(s.get("scene_emotion"), ["нейтрально", "радостно", "грустно", "удивительно", "сердито"])
    elif key == "char":
        await state.set_state(States.toon_char_ref)
        await call.message.answer("Пришли фото/референс персонажа или напиши его описание текстом:")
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


# ---------------- Реклама ----------------

@router.callback_query(F.data == "set:ad")
async def open_ad(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    await call.message.edit_text("📢 Настройки рекламы:", reply_markup=ad_kb(s))
    await call.answer()


@router.callback_query(F.data.startswith("ad:"))
async def ad_action(call: CallbackQuery, state: FSMContext):
    action = call.data.split(":")[1]
    s = get_settings(ADMIN_ID)

    if action == "toggle":
        s["ad"] = not s.get("ad", False)
        save_settings(ADMIN_ID, s)
        await call.message.edit_reply_markup(reply_markup=ad_kb(s))
    elif action == "text":
        await state.set_state(States.ad_text)
        await call.message.answer("Напиши текст/ссылку канала для рекламы (например: @my_channel):")
    elif action == "photo":
        await state.set_state(States.ad_photo)
        await call.message.answer("Пришли картинку баннера (PNG/JPG):")
    elif action == "pos":
        s["ad_position"] = _cycle(s.get("ad_position", "corner"), ["corner", "center", "top", "bottom"])
        save_settings(ADMIN_ID, s)
        await call.message.edit_reply_markup(reply_markup=ad_kb(s))
    elif action == "dur":
        s["ad_duration"] = _cycle(int(s.get("ad_duration", 5)), [3, 5, 10, 15])
        save_settings(ADMIN_ID, s)
        await call.message.edit_reply_markup(reply_markup=ad_kb(s))
    await call.answer()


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


# ---------------- Персона ----------------

@router.callback_query(F.data == "set:persona")
async def open_persona(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    await call.message.edit_text("🧠 Настрой персонажа бота:", reply_markup=persona_kb(s))
    await call.answer()


@router.callback_query(F.data.startswith("persona:"))
async def persona_set(call: CallbackQuery):
    _, field, val = call.data.split(":")
    s = get_settings(ADMIN_ID)
    if field == "mood":
        s["bot_mood"] = val
    elif field == "gender":
        s["bot_gender"] = val
    save_settings(ADMIN_ID, s)
    await call.message.edit_reply_markup(reply_markup=persona_kb(s))
    await call.answer("Сохранено")


# ---------------- Авто-режим (ИИ сам придумает) ----------------

@router.callback_query(F.data.startswith("auto:"))
async def auto_callback(call: CallbackQuery, state: FSMContext):
    mode = call.data.split(":")[1]
    await state.clear()
    s = get_settings(ADMIN_ID)
    if mode == "clip":
        tid = enqueue(ADMIN_ID, "clip", {"topic": "AUTO", "auto": True, "settings": s})
        await call.message.answer(f"🤖 Задача #{tid}: ИИ сам придумает трендовую тему и сделает клип.")
    elif mode == "cartoon":
        tid = enqueue(ADMIN_ID, "cartoon", {"topic": "AUTO", "auto": True, "settings": s})
        await call.message.answer(f"🤖 Задача #{tid}: ИИ сам придумает идею мультика и сделает ролик.")
    elif mode == "song":
        tid = enqueue(ADMIN_ID, "song", {"prompt": "AUTO", "auto": True, "settings": s})
        await call.message.answer(f"🤖 Задача #{tid}: ИИ сам придумает тему и текст песни.")
    await call.answer()


# ---------------- Создать клип ----------------

@router.message(F.text == "🎬 Создать клип")
async def ask_topic(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(States.clip_prompt)
    await message.answer(
        "Напиши тему или сценарий для ролика.\n"
        "Или нажми кнопку ниже — ИИ сам придумает самую популярную и интересную тему.",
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
    await message.answer(
        f"🎬 Задача #{task_id} в очереди.\n"
        f"Тема: {'🤖 ИИ придумает сам (тренды)' if auto else text}\n"
        f"Длительность: {s.get('duration_custom') or s.get('duration_min', 1)} мин."
    )


# ---------------- Мультик ----------------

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
        f"🧸 Мультик поставлен в очередь (задача #{task_id}).\n"
        f"Тема: {'🤖 ИИ придумает сам' if auto else text}\n"
        f"Стиль: {s.get('cartoon_style')}."
    )


# ---------------- ИИ-Артист ----------------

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
    rows = [[InlineKeyboardButton(text=label, callback_data=f"artist_voice:{code}")] for code, label in VOICES.items()]
    await message.answer(f"Имя: {name}. Выбери голос артиста:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))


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


# ---------------- Создать песню ----------------

@router.message(F.text == "🎼 Создать песню")
async def song_start(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    s = get_settings(ADMIN_ID)
    await state.set_state(States.song_topic)
    await message.answer(
        "🎼 Напиши тему песни или текст. Или нажми «Придумай сам».\n"
        f"Настройки: {s.get('song_genre')}, {s.get('song_mood')}, BPM {s.get('song_bpm')}, вокал {s.get('song_vocal_type')}.",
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


# ---------------- Клип под песню ----------------

@router.message(F.text == "🎵 Клип под песню")
async def mv_start(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    tracks = list_tracks(ADMIN_ID, 5)
    if not tracks:
        await message.answer("Пока нет готовых песен. Сначала нажми «🎼 Создать песню».")
        return
    txt = "🎵 Последние песни:\n"
    for t in tracks:
        txt += f"• #{t['id']} {t['title']} ({t.get('vocal_type')})\n"
    txt += "\nНапиши id песни, под которую сделать клип:"
    await state.set_state(States.mv_track)
    await message.answer(txt)


@router.message(States.mv_track)
async def mv_create(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    await state.clear()
    if _is_menu_text(text) or not text.isdigit():
        await message.answer("Нужно числовое id. Нажми «🎵 Клип под песню» и попробуй снова.")
        return
    track_id = int(text)
    s = get_settings(ADMIN_ID)
    task_id = enqueue(ADMIN_ID, "music_video", {"track_id": track_id, "settings": s})
    await message.answer(f"🎵 Клип под песню #{track_id} поставлен в очередь (задача #{task_id}).")


# ---------------- Альбомы ----------------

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


# ---------------- Публикация ----------------

@router.callback_query(F.data.startswith("pub:"))
async def pub_choice(call: CallbackQuery):
    _, target, asset_type, asset_id_s = call.data.split(":")
    asset_id = int(asset_id_s)
    task_id = enqueue(ADMIN_ID, "publish_job", {
        "asset_type": asset_type,
        "asset_id": asset_id,
        "target": target,
    })
    await call.message.answer(f"📤 Задача публикации #{task_id} создана (цель: {target}).")
    await call.answer()


# ---------------- Задачи ----------------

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
    for t in tasks:
        prog = f" · {t.get('progress')}" if t.get("progress") else ""
        lines.append(f"{emoji.get(t['status'], '❔')} #{t['id']} · {t['type']} · {t['status']}{prog}")
    await message.answer("📋 Последние задачи:\n" + "\n".join(lines))


# ---------------- Инфо ----------------

@router.message(F.text == "ℹ️ Инфо")
async def info(message: Message, state: FSMContext):
    await state.clear()
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer(
        "ℹ️ **AI-видеофабрика**\n\n"
        "🎬 **Создать клип** — напиши тему или нажми «Придумай сам» — ИИ сам выберет трендовую тему.\n"
        "🧸 **Мультик** — идея или «Придумай сам»; стиль и референс персонажа в «Настройках мультиков».\n"
        "🎼 **Создать песню** — тема или «Придумай сам»; жанр, BPM, вокал (соло/дуэт/хор) — в «Настройках песен».\n"
        "🎤 **ИИ-Артист** — создать артиста (имя, голос, стиль).\n"
        "💿 **Альбомы** — создать альбом для группировки треков.\n"
        "🎵 **Клип под песню** — выбрать id песни и сгенерировать клип.\n"
        "⚙️ **Настройки** — видео/длительность (1/5/10/своё), голос, песни, мультики, реклама, персона.\n"
        "📋 **Мои задачи** — статус и прогресс."
    )
