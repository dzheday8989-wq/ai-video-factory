from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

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
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"📦 Клипов: {s['clips']}", callback_data="cfg:clips")],
        [InlineKeyboardButton(text=f"📐 Кадрирование: {s['crop']}", callback_data="cfg:crop")],
        [
            InlineKeyboardButton(text=f"💬 Субтитры: {'ВКЛ ✅' if s['subs'] else 'ВЫКЛ ❌'}", callback_data="cfg:subs"),
            InlineKeyboardButton(text=f"🎨 Цвет: {s['color']}", callback_data="cfg:color"),
        ],
        [
            InlineKeyboardButton(text=f"🔤 Стиль: {s['style']}", callback_data="cfg:style"),
            InlineKeyboardButton(text=f"⚡ Скорость: {s['speed']}x", callback_data="cfg:speed"),
        ],
        [
            InlineKeyboardButton(text=f"🏷️ Хук: {'ВКЛ' if s['hook'] else 'ВЫКЛ'}", callback_data="cfg:hook"),
            InlineKeyboardButton(text=f"📊 Прогресс: {'ВКЛ' if s['progress'] else 'ВЫКЛ'}", callback_data="cfg:progress"),
        ],
        [
            InlineKeyboardButton(text=f"🌍 Перевод: {'ВКЛ' if s['translate'] else 'ВЫКЛ'}", callback_data="cfg:translate"),
            InlineKeyboardButton(text=f"🎙️ Озвучка: {'ВКЛ' if s['tts'] else 'ВЫКЛ'}", callback_data="cfg:tts"),
        ],
        [InlineKeyboardButton(text=f"✨ Уникализация: {'ВКЛ' if s['unique'] else 'ВЫКЛ'}", callback_data="cfg:unique")],
        [InlineKeyboardButton(text=f"📢 Реклама: {'ВКЛ' if s['ad'] else 'ВЫКЛ'}", callback_data="cfg:ad")],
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
