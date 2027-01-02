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
DURATIONS = ["10 сек", "30 сек", "45 сек", "1 мин", "5 мин", "10 мин", "Своё значение"]
SONG_DURATIONS = ["15 сек", "30 сек", "45 сек", "60 сек", "90 сек", "120 сек", "Своё значение"]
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
RESOLUTIONS = ["480p", "720p", "1080p"]
ASPECTS = ["9:16", "16:9", "1:1"]
CAMERAS = ["Ken Burns", "Статично", "Панорама", "Зум"]
EMOTIONS = ["нейтрально", "радостно", "грустно", "удивительно", "сердито"]
BLOGGER_NICHES = [
    "лайфхаки", "технологии", "игры", "новости", "юмор", "мотивация",
    "финансы", "путешествия", "кулинария", "спорт", "наука", "кино",
]
BLOGGER_CHARS = [
    "дружелюбный", "дерзкий", "энергичный", "спокойный", "загадочный",
    "весёлый", "серьёзный", "ироничный", "экспертный", "уличный",
]
STREAMER_STYLES = [
    "стрим-разговор", "реакция на видео", "обзор новостей", "игровой стрим",
    "музыкальный стрим", "лайф-стрим", "викторина с чатом",
]


def format_duration(sec: int) -> str:
    sec = int(sec or 0)
    if sec < 60:
        return f"{sec} сек"
    if sec % 60 == 0:
        return f"{sec // 60} мин"
    return f"{sec // 60}м {sec % 60}с"


def main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎬 Создать клип"), KeyboardButton(text="🧸 Мультик")],
            [KeyboardButton(text="🎼 Создать песню"), KeyboardButton(text="🎤 ИИ-Артист")],
            [KeyboardButton(text="💿 Альбомы"), KeyboardButton(text="🎵 Клип под песню")],
            [KeyboardButton(text="🧑‍💻 Блогеры"), KeyboardButton(text="🎥 ИИ-Стримеры")],
            [KeyboardButton(text="🖼 Видео по фото"), KeyboardButton(text="🎵 Видео под трек")],
            [KeyboardButton(text="🎭 Мои модели"), KeyboardButton(text="🎞️ Сериал/Фильм")],
            [KeyboardButton(text="⚙️ Настройки"), KeyboardButton(text="📋 Мои задачи")],
            [KeyboardButton(text="🧪 Тест"), KeyboardButton(text="🔮 Скоро")],
            [KeyboardButton(text="ℹ️ Инфо")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Тема ролика, песни или выбери действие..."
    )


def auto_inline_kb(mode: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✨ Придумай сам (тренды/популярное)", callback_data=f"auto:{mode}")]
    ])


def test_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Тест-видео 10 сек", callback_data="test:video")],
        [InlineKeyboardButton(text="🎼 Тест-песня 10 сек", callback_data="test:song")],
        [InlineKeyboardButton(text="⚡ Всё сразу", callback_data="test:all")],
    ])


def series_duration_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="10 сек", callback_data="seriesdur:10"),
         InlineKeyboardButton(text="30 сек", callback_data="seriesdur:30")],
        [InlineKeyboardButton(text="1 мин", callback_data="seriesdur:60"),
         InlineKeyboardButton(text="2 мин", callback_data="seriesdur:120"),
         InlineKeyboardButton(text="5 мин", callback_data="seriesdur:300")],
    ])


def settings_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Видео / длительность", callback_data="set:video"),
         InlineKeyboardButton(text="🎙️ Голос", callback_data="set:voice")],
        [InlineKeyboardButton(text="🎵 Настройки песен", callback_data="set:song"),
         InlineKeyboardButton(text="🧸 Настройки мультиков", callback_data="set:cartoon")],
        [InlineKeyboardButton(text="🖼 Доп. видео", callback_data="set:video_adv"),
         InlineKeyboardButton(text="📢 Реклама", callback_data="set:ad")],
        [InlineKeyboardButton(text="🧠 Персона", callback_data="set:persona"),
         InlineKeyboardButton(text="☁️ Облако", callback_data="set:cloud")],
        [InlineKeyboardButton(text="💾 Сохранить настройки", callback_data="save:settings")],
        [InlineKeyboardButton(text="🏠 В меню", callback_data="menu:main")],
    ])


def video_settings_kb(s: dict):
    dur = int(s.get("duration_sec") or 60)
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"⏱ Длительность: {format_duration(dur)}", callback_data="cfg:duration")],
        [InlineKeyboardButton(text=f"📦 Сцен: {s.get('clips', 6)}", callback_data="cfg:clips")],
        [InlineKeyboardButton(text=f"💬 Субтитры: {'ВКЛ ✅' if s.get('subs', True) else 'ВЫКЛ ❌'}", callback_data="cfg:subs"),
         InlineKeyboardButton(text=f"🎨 Цвет: {s.get('color', 'Жёлтый')}", callback_data="cfg:color")],
        [InlineKeyboardButton(text=f"🏷️ Хук-баннер: {'ВКЛ' if s.get('hook', True) else 'ВЫКЛ'}", callback_data="cfg:hook"),
         InlineKeyboardButton(text=f"🖼 Превью: {'ВКЛ' if s.get('thumbnail', True) else 'ВЫКЛ'}", callback_data="cfg:thumbnail")],
        [InlineKeyboardButton(text=f"✨ Уникализация: {'ВКЛ' if s.get('unique', True) else 'ВЫКЛ'}", callback_data="cfg:unique"),
         InlineKeyboardButton(text=f"📊 Прогресс-бар: {'ВКЛ' if s.get('progress', False) else 'ВЫКЛ'}", callback_data="cfg:progress")],
        [InlineKeyboardButton(text="💾 Сохранить настройки", callback_data="save:settings")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:settings")],
    ])


def video_adv_kb(s: dict):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"📐 Формат: {s.get('aspect_ratio', '9:16')}", callback_data="adv:aspect"),
         InlineKeyboardButton(text=f"📺 Разрешение: {s.get('resolution', '720p')}", callback_data="adv:res")],
        [InlineKeyboardButton(text=f"🎞 FPS: {s.get('fps', 25)}", callback_data="adv:fps"),
         InlineKeyboardButton(text=f"📈 Апскейл: {'ВКЛ' if s.get('upscale', False) else 'ВЫКЛ'}", callback_data="adv:upscale")],
        [InlineKeyboardButton(text=f"🎥 Камера: {s.get('camera_motion', 'Ken Burns')}", callback_data="adv:camera"),
         InlineKeyboardButton(text=f"⏱ Сцена: {s.get('scene_duration', '10 сек')}", callback_data="adv:scdur")],
        [InlineKeyboardButton(text="🚫 Негатив-промпт", callback_data="adv:negative"),
         InlineKeyboardButton(text=f"🎲 Seed: {s.get('seed') or 'авто'}", callback_data="adv:seed")],
        [InlineKeyboardButton(text="💾 Сохранить настройки", callback_data="save:settings")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="set:video")],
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
    rows.append([InlineKeyboardButton(text="💾 Сохранить настройки", callback_data="save:settings")])
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:settings")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def song_settings_kb(s: dict):
    dur = int(s.get("song_duration_sec") or 60)
    make_clip = bool(s.get("make_clip", False))
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"🎸 Жанр: {s.get('song_genre', 'Поп')}", callback_data="songcfg:genre"),
         InlineKeyboardButton(text=f"🎭 Настроение: {s.get('song_mood', 'Весёлое')}", callback_data="songcfg:mood")],
        [InlineKeyboardButton(text=f"🎤 Вокал: {s.get('song_vocal_type', 'solo')}", callback_data="songcfg:vocal"),
         InlineKeyboardButton(text=f"🌍 Язык: {s.get('song_language', 'ru')}", callback_data="songcfg:lang")],
        [InlineKeyboardButton(text=f"🥁 BPM: {s.get('song_bpm', 100)}", callback_data="songcfg:bpm"),
         InlineKeyboardButton(text=f"🎼 Тональность: {s.get('song_key', 'Авто')}", callback_data="songcfg:key")],
        [InlineKeyboardButton(text=f"📐 Структура: {s.get('song_structure', 'auto')}", callback_data="songcfg:struct"),
         InlineKeyboardButton(text=f"⏱ Длительность: {format_duration(dur)}", callback_data="songcfg:dur")],
        [InlineKeyboardButton(text=f"🎻 Инструменты: {s.get('song_instruments') or 'авто'}", callback_data="songcfg:instr")],
        [InlineKeyboardButton(text=f"🎚 Guidance: {s.get('song_guidance', 7.5)}", callback_data="songcfg:guidance"),
         InlineKeyboardButton(text=f"🎲 Seed: {s.get('song_seed') or 'авто'}", callback_data="songcfg:seed")],
        [InlineKeyboardButton(
            text=f"🎬 Сразу делать клип: {'ВКЛ ✅' if make_clip else 'ВЫКЛ ❌'}",
            callback_data="songcfg:makeclip"
        )],
        [InlineKeyboardButton(text="💾 Сохранить настройки", callback_data="save:settings")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:settings")],
    ])


def cartoon_settings_kb(s: dict):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"🎨 Стиль: {s.get('cartoon_style', 'Pixar 3D')}", callback_data="tooncfg:style")],
        [InlineKeyboardButton(text=f"👤 Референс персонажа: {'задан' if s.get('character_ref') else 'нет'}", callback_data="tooncfg:char")],
        [InlineKeyboardButton(text=f"🧩 Консистентность: {s.get('character_consistency', 0.8)}", callback_data="tooncfg:consist")],
        [InlineKeyboardButton(text=f"🎥 Камера: {s.get('camera_motion', 'Ken Burns')}", callback_data="tooncfg:camera"),
         InlineKeyboardButton(text=f"😊 Эмоция: {s.get('scene_emotion', 'нейтрально')}", callback_data="tooncfg:emotion")],
        [InlineKeyboardButton(text="💾 Сохранить настройки", callback_data="save:settings")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:settings")],
    ])


def ad_kb(s: dict):
    ad_type = s.get("ad_type", "photo")
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"📢 Реклама: {'ВКЛ' if s.get('ad', False) else 'ВЫКЛ'}", callback_data="ad:toggle")],
        [InlineKeyboardButton(text="✏️ Текст рекламы", callback_data="ad:text"),
         InlineKeyboardButton(text="🖼 Фото-баннер", callback_data="ad:photo")],
        [InlineKeyboardButton(
            text=f"🎞 Видео-баннер ({'активен' if ad_type == 'video' else 'не активен'})",
            callback_data="ad:video"
        )],
        [InlineKeyboardButton(text=f"📍 Позиция: {s.get('ad_position', 'corner')}", callback_data="ad:pos"),
         InlineKeyboardButton(text=f"⏱ {s.get('ad_duration', 5)} сек", callback_data="ad:dur")],
        [InlineKeyboardButton(text=f"👁 Прозрачность: {s.get('ad_opacity', 100)}%", callback_data="ad:opacity"),
         InlineKeyboardButton(text=f"🎛 Пресет: {s.get('ad_preset', 'soft')}", callback_data="ad:preset")],
        [InlineKeyboardButton(text=f"⏮ Пре-ролл: {'ВКЛ ✅' if s.get('ad_preroll', False) else 'ВЫКЛ'}", callback_data="ad:pre"),
         InlineKeyboardButton(text=f"⏭ Пост-ролл: {'ВКЛ ✅' if s.get('ad_postroll', False) else 'ВЫКЛ'}", callback_data="ad:post")],
        [InlineKeyboardButton(text=f"⏯ Мид-ролл: {'ВКЛ ✅' if s.get('ad_midroll', False) else 'ВЫКЛ'}", callback_data="ad:mid")],
        [InlineKeyboardButton(text="💾 Сохранить настройки", callback_data="save:settings")],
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
    rows.append([InlineKeyboardButton(text="🧪 Проверить стиль", callback_data="persona:test")])
    rows.append([InlineKeyboardButton(text="💾 Сохранить настройки", callback_data="save:settings")])
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:settings")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cloud_settings_kb(s: dict):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=f"☁️ Авто-сохранение: {'ВКЛ' if s.get('cloud_auto', False) else 'ВЫКЛ'}",
            callback_data="cloud:auto"
        )],
        [InlineKeyboardButton(
            text=f"📍 Провайдер: {s.get('cloud_provider', 'yandex')}",
            callback_data="cloud:provider"
        )],
        [InlineKeyboardButton(text="💾 Сохранить настройки", callback_data="save:settings")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:settings")],
    ])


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


def soon_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🖼 Видео по фото", callback_data="soon:photo")],
        [InlineKeyboardButton(text="🎵 Видео под трек", callback_data="soon:track")],
        [InlineKeyboardButton(text="🎭 Мои модели", callback_data="soon:models")],
        [InlineKeyboardButton(text="🎞️ Сериал/Фильм", callback_data="soon:series")],
        [InlineKeyboardButton(text="☁️ Облако / экспорт", callback_data="soon:cloud")],
        [InlineKeyboardButton(text="🚀 Автопостинг", callback_data="soon:autopost")],
        [InlineKeyboardButton(text="⬅️ В меню", callback_data="menu:main")],
    ])


def voice_choice_kb(prefix: str):
    rows = []
    cur = []
    for code, label in VOICES.items():
        cur.append(InlineKeyboardButton(text=label, callback_data=f"{prefix}:{code}"))
        if len(cur) == 2:
            rows.append(cur)
            cur = []
    if cur:
        rows.append(cur)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def blogger_menu_kb(bloggers: list[dict]):
    rows = [[InlineKeyboardButton(text="➕ Создать блогера", callback_data="blogger:new")]]
    for b in bloggers[:8]:
        rows.append([
            InlineKeyboardButton(text=f"🧑‍💻 {b['name']}", callback_data=f"blogger:use:{b['id']}"),
            InlineKeyboardButton(text="🗑", callback_data=f"blogger:del:{b['id']}"),
        ])
    rows.append([InlineKeyboardButton(text="⬅️ В меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def blogger_actions_kb(blogger_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Сгенерировать пост", callback_data=f"blogger:post:{blogger_id}")],
        [InlineKeyboardButton(text="✨ Придумай сам", callback_data=f"blogger:auto:{blogger_id}")],
        [InlineKeyboardButton(text="⬅️ Блогеры", callback_data="blogger:list")],
    ])


def streamer_menu_kb(streamers: list[dict]):
    rows = [[InlineKeyboardButton(text="➕ Создать стримера", callback_data="streamer:new")]]
    for s in streamers[:8]:
        rows.append([
            InlineKeyboardButton(text=f"🎥 {s['name']}", callback_data=f"streamer:use:{s['id']}"),
            InlineKeyboardButton(text="🗑", callback_data=f"streamer:del:{s['id']}"),
        ])
    rows.append([InlineKeyboardButton(text="⬅️ В меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def streamer_actions_kb(streamer_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎥 Запустить эпизод", callback_data=f"streamer:episode:{streamer_id}")],
        [InlineKeyboardButton(text="🎵 Музыкальный стрим", callback_data=f"streamer:music:{streamer_id}")],
        [InlineKeyboardButton(text="⬅️ Стримеры", callback_data="streamer:list")],
    ])
