from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

MOODS = {
    "derzkoe": "😎 Дерзкое",
    "vezhlivoe": "🤝 Вежливое",
    "energichnoe": "🔥 Энергичное",
    "zagadochnoe": "🌙 Загадочное",
    "neutral": "😐 Нейтральное",
}
GENDERS = {"female": "👩 Женский", "male": "👨 Мужской"}

VOICE_LABELS = {
    "dasha": "Даша (жен, живой)",
    "ermil": "Ермил (муж, живой)",
    "masha": "Маша (жен, эмоц.)",
    "filipp": "Филипп (муж, нейтр.)",
    "julia": "Юлия (жен, чёткий)",
    "zahar": "Захар (муж, глубокий)",
}


def main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎬 Создать клип"), KeyboardButton(text="⚙️ Настройки")],
            [KeyboardButton(text="📋 Мои задачи"), KeyboardButton(text="ℹ️ Инфо")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Напиши тему ролика или выбери действие..."
    )


def settings_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Видео", callback_data="set:video"),
         InlineKeyboardButton(text="🧠 Персона", callback_data="set:persona")],
        [InlineKeyboardButton(text="🏠 В меню", callback_data="menu:main")],
    ])


def video_settings_kb(s: dict):
    voice = s.get("tts_voice", "dasha")
    voice_label = VOICE_LABELS.get(voice, voice)

    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"📦 Клипов: {s.get('clips', 2)}", callback_data="cfg:clips")],
        [InlineKeyboardButton(text=f"📐 Кадрирование: {s.get('crop', 'Умный центр (Face)')}", callback_data="cfg:crop")],
        [
            InlineKeyboardButton(text=f"💬 Субтитры: {'ВКЛ ✅' if s.get('subs', True) else 'ВЫКЛ ❌'}", callback_data="cfg:subs"),
            InlineKeyboardButton(text=f"🎨 Цвет: {s.get('color', 'Жёлтый')}", callback_data="cfg:color"),
        ],
        [
            InlineKeyboardButton(text=f"🔤 Стиль: {s.get('style', 'Классика')}", callback_data="cfg:style"),
            InlineKeyboardButton(text=f"⚡ Скорость: {s.get('speed', 1.0)}x", callback_data="cfg:speed"),
        ],
        [
            InlineKeyboardButton(text=f"🗣️ Голос: {voice_label}", callback_data="cfg:tts_voice"),
        ],
        [
            InlineKeyboardButton(text=f"🏷️ Хук: {'ВКЛ' if s.get('hook', True) else 'ВЫКЛ'}", callback_data="cfg:hook"),
            InlineKeyboardButton(text=f"📊 Прогресс: {'ВКЛ' if s.get('progress', False) else 'ВЫКЛ'}", callback_data="cfg:progress"),
        ],
        [
            InlineKeyboardButton(text=f"🌍 Перевод: {'ВКЛ' if s.get('translate', True) else 'ВЫКЛ'}", callback_data="cfg:translate"),
            InlineKeyboardButton(text=f"🎙️ Озвучка: {'ВКЛ' if s.get('tts', True) else 'ВЫКЛ'}", callback_data="cfg:tts"),
        ],
        [
            InlineKeyboardButton(text=f"✨ Уникализация: {'ВКЛ' if s.get('unique', True) else 'ВЫКЛ'}", callback_data="cfg:unique"),
            InlineKeyboardButton(text=f"📢 Реклама: {'ВКЛ' if s.get('ad', True) else 'ВЫКЛ'}", callback_data="cfg:ad"),
        ],
        [
            InlineKeyboardButton(text="✏️ Текст рекламы", callback_data="cfg:ad_text"),
            InlineKeyboardButton(text="🖼 Баннер рекламы", callback_data="cfg:ad_photo"),
        ],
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
