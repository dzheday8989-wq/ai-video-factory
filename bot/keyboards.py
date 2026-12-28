from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

VOICES = {
    "dasha": "👩 Даша (живой)",
    "masha": "👩 Маша (эмоц.)",
    "julia": "👩 Юлия (чёткий)",
    "alena": "👩 Алёна (мягкий)",
    "ermil": "👨 Ермил (живой)",
    "zahar": "👨 Захар (глубокий)",
    "filipp": "👨 Филипп (нейтр.)",
}
CARTOON_STYLES = ["Pixar 3D", "Disney 2D", "Аниме", "Советский мультик", "Юмор 2D"]
DURATIONS = ["1 мин", "5 мин", "10 мин", "Своё значение"]
SONG_GENRES = ["Поп", "Рок", "Рэп", "Электроника", "Лоу-фай", "Шансон", "Эпик"]
SONG_MOODS = ["Весёлое", "Грустное", "Энергичное", "Спокойное", "Романтичное"]
SONG_VOCALS = ["solo", "duet", "choir", "instrumental"]
SONG_LANGS = ["ru", "en", "es", "zh", "ar"]
SONG_STRUCTS = ["auto", "verse-chorus", "verse-chorus-bridge", "short"]
MOODS = {
    "derzkoe": "😎 Дерзкое",
    "vezhlivoe": "🤝 Вежливое",
    "energichnoe": "🔥 Энергичное",
    "zagadochnoe": "🌙 Загадочное",
    "neutral": "😐 Нейтральное",
}
GENDERS = {"female": "👩 Женский", "male": "👨 Мужской"}


def main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎬 Создать клип"), KeyboardButton(text="🧸 Мультик")],
            [KeyboardButton(text="🎼 Создать песню"), KeyboardButton(text="🎤 ИИ-Артист")],
            [KeyboardButton(text="💿 Альбомы"), KeyboardButton(text="🎵 Клип под песню")],
            [KeyboardButton(text="⚙️ Настройки"), KeyboardButton(text="📋 Мои задачи")],
            [KeyboardButton(text="ℹ️ Инфо")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Тема ролика, песни или выбери действие..."
    )


def auto_inline_kb(mode: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✨ Придумай сам (тренды/популярное)", callback_data=f"auto:{mode}")]
    ])


def settings_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Видео / длительность", callback_data="set:video"),
         InlineKeyboardButton(text="🎙️ Голос", callback_data="set:voice")],
        [InlineKeyboardButton(text="🎵 Настройки песен", callback_data="set:song"),
         InlineKeyboardButton(text="🧸 Настройки мультиков", callback_data="set:cartoon")],
        [InlineKeyboardButton(text="📢 Реклама", callback_data="set:ad"),
         InlineKeyboardButton(text="🧠 Персона", callback_data="set:persona")],
        [InlineKeyboardButton(text="🏠 В меню", callback_data="menu:main")],
    ])


def video_settings_kb(s: dict):
    dur = s.get("duration_custom") or s.get("duration_min", 1)
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"⏱ Длительность: {dur} мин", callback_data="cfg:duration")],
        [InlineKeyboardButton(text=f"📦 Сцен: {s.get('clips', 6)}", callback_data="cfg:clips")],
        [InlineKeyboardButton(text=f"💬 Субтитры: {'ВКЛ ✅' if s.get('subs', True) else 'ВЫКЛ ❌'}", callback_data="cfg:subs"),
         InlineKeyboardButton(text=f"🎨 Цвет: {s.get('color', 'Жёлтый')}", callback_data="cfg:color")],
        [InlineKeyboardButton(text=f"🏷️ Хук-баннер: {'ВКЛ' if s.get('hook', True) else 'ВЫКЛ'}", callback_data="cfg:hook"),
         InlineKeyboardButton(text=f"🖼 Превью: {'ВКЛ' if s.get('thumbnail', True) else 'ВЫКЛ'}", callback_data="cfg:thumbnail")],
        [InlineKeyboardButton(text=f"✨ Уникализация: {'ВКЛ' if s.get('unique', True) else 'ВЫКЛ'}", callback_data="cfg:unique"),
         InlineKeyboardButton(text=f"📊 Прогресс-бар: {'ВКЛ' if s.get('progress', False) else 'ВЫКЛ'}", callback_data="cfg:progress")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:settings")],
    ])


def voice_kb(s: dict):
    cur = s.get("tts_voice", "dasha")
    btns = [InlineKeyboardButton(
        text=f"{'✅ ' if code == cur else ''}{label}", callback_data=f"voice:set:{code}"
    ) for code, label in VOICES.items()]
    rows = [btns[i:i+2] for i in range(0, len(btns), 2)]
    rows.append([
        InlineKeyboardButton(text=f"🎙️ Озвучка: {'ВКЛ' if s.get('tts', True) else 'ВЫКЛ'}", callback_data="voice:tts"),
        InlineKeyboardButton(text=f"⚡ Темп: {s.get('tts_speed', 1.0)}x", callback_data="voice:speed"),
    ])
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:settings")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def song_settings_kb(s: dict):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"🎸 Жанр: {s.get('song_genre', 'Поп')}", callback_data="songcfg:genre"),
         InlineKeyboardButton(text=f"🎭 Настроение: {s.get('song_mood', 'Весёлое')}", callback_data="songcfg:mood")],
        [InlineKeyboardButton(text=f"🎤 Вокал: {s.get('song_vocal_type', 'solo')}", callback_data="songcfg:vocal"),
         InlineKeyboardButton(text=f"🌍 Язык: {s.get('song_language', 'ru')}", callback_data="songcfg:lang")],
        [InlineKeyboardButton(text=f"🥁 BPM: {s.get('song_bpm', 100)}", callback_data="songcfg:bpm"),
         InlineKeyboardButton(text=f"🎼 Тональность: {s.get('song_key', 'Авто')}", callback_data="songcfg:key")],
        [InlineKeyboardButton(text=f"📐 Структура: {s.get('song_structure', 'auto')}", callback_data="songcfg:struct"),
         InlineKeyboardButton(text=f"⏱ Длительность: {s.get('song_duration_sec', 60)}с", callback_data="songcfg:dur")],
        [InlineKeyboardButton(text=f"🎻 Инструменты: {s.get('song_instruments') or 'авто'}", callback_data="songcfg:instr")],
        [InlineKeyboardButton(text=f"🎚 Guidance: {s.get('song_guidance', 7.5)}", callback_data="songcfg:guidance"),
         InlineKeyboardButton(text=f"🎲 Seed: {s.get('song_seed') or 'авто'}", callback_data="songcfg:seed")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:settings")],
    ])


def cartoon_settings_kb(s: dict):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"🎨 Стиль: {s.get('cartoon_style', 'Pixar 3D')}", callback_data="tooncfg:style")],
        [InlineKeyboardButton(text=f"👤 Референс персонажа: {'задан' if s.get('character_ref') else 'нет'}", callback_data="tooncfg:char")],
        [InlineKeyboardButton(text=f"🧩 Консистентность: {s.get('character_consistency', 0.8)}", callback_data="tooncfg:consist")],
        [InlineKeyboardButton(text=f"🎥 Камера: {s.get('camera_motion', 'Ken Burns')}", callback_data="tooncfg:camera"),
         InlineKeyboardButton(text=f"😊 Эмоция: {s.get('scene_emotion', 'нейтрально')}", callback_data="tooncfg:emotion")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:settings")],
    ])


def ad_kb(s: dict):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"📢 Реклама: {'ВКЛ' if s.get('ad', False) else 'ВЫКЛ'}", callback_data="ad:toggle")],
        [InlineKeyboardButton(text="✏️ Текст рекламы", callback_data="ad:text"),
         InlineKeyboardButton(text="🖼 Баннер", callback_data="ad:photo")],
        [InlineKeyboardButton(text=f"📍 Позиция: {s.get('ad_position', 'corner')}", callback_data="ad:pos"),
         InlineKeyboardButton(text=f"⏱ {s.get('ad_duration', 5)} сек", callback_data="ad:dur")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:settings")],
    ])


def persona_kb(s: dict):
    mood = s.get("bot_mood", "neutral")
    gender = s.get("bot_gender", "female")
    mood_btns = [InlineKeyboardButton(
        text=f"{'✅ ' if code == mood else ''}{label}", callback_data=f"persona:mood:{code}"
    ) for code, label in MOODS.items()]
    rows = [mood_btns[i:i+2] for i in range(0, len(mood_btns), 2)]
    rows.append([InlineKeyboardButton(
        text=f"{'✅ ' if code == gender else ''}{label}", callback_data=f"persona:gender:{code}"
    ) for code, label in GENDERS.items()])
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:settings")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def publish_choice_kb(asset_type: str, asset_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📤 На все площадки", callback_data=f"pub:all:{asset_type}:{asset_id}")],
        [InlineKeyboardButton(text="▶️ YouTube Shorts", callback_data=f"pub:shorts:{asset_type}:{asset_id}"),
         InlineKeyboardButton(text="🎵 TikTok", callback_data=f"pub:tiktok:{asset_type}:{asset_id}")],
        [InlineKeyboardButton(text="🟡 Яндекс.Музыка", callback_data=f"pub:yandex_music:{asset_type}:{asset_id}")],
        [InlineKeyboardButton(text="💾 Только сохранить", callback_data=f"pub:save_only:{asset_type}:{asset_id}")],
    ])


def cartoon_style_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=st, callback_data=f"cartoon:style:{st}")] for st in CARTOON_STYLES
    ])
