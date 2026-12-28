from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

from bot.config import ADMIN_ID
from bot.keyboards import main_menu, settings_menu_kb, video_settings_kb, persona_kb
from bot.storage import get_settings, save_settings, enqueue, list_tasks

router = Router()


class States(StatesGroup):
    clip_prompt = State()
    ad_text = State()
    ad_photo = State()


CYCLES = {
    "clips": [1, 2, 3, 5, 7],
    "crop": ["Умный центр (Face)", "Центр 9:16", "Размытие фона", "Исходный формат"],
    "color": ["Жёлтый", "Белый", "Зелёный", "Красный", "Голубой", "Натуральный"],
    "style": ["Классика", "Динамичный", "Жирный (Bold)", "Минимализм"],
    "speed": [0.95, 1.0, 1.05, 1.1, 1.2],
    "tts_voice": ["dasha", "ermil", "masha", "filipp", "julia", "zahar"],
}
TOGGLES = ["subs", "hook", "progress", "translate", "tts", "unique", "ad"]

MENU_TEXTS = {
    "🎬 Создать клип",
    "⚙️ Настройки",
    "📋 Мои задачи",
    "ℹ️ Инфо",
}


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


@router.callback_query(F.data == "set:video")
async def open_video(call: CallbackQuery):
    s = get_settings(ADMIN_ID)
    await call.message.edit_text("🎬 Настройки видео:", reply_markup=video_settings_kb(s))
    await call.answer()


@router.callback_query(F.data == "cfg:ad_text")
async def ask_ad_text(call: CallbackQuery, state: FSMContext):
    await state.set_state(States.ad_text)
    await call.message.answer("Напиши текст/ссылку канала для рекламы (например: @my_channel):")
    await call.answer()


@router.callback_query(F.data == "cfg:ad_photo")
async def ask_ad_photo(call: CallbackQuery, state: FSMContext):
    await state.set_state(States.ad_photo)
    await call.message.answer("Пришли картинку баннера (PNG/JPG):")
    await call.answer()


@router.callback_query(F.data.startswith("cfg:"))
async def cfg_toggle(call: CallbackQuery):
    key = call.data.split(":")[1]
    s = get_settings(ADMIN_ID)

    if key in CYCLES:
        vals = CYCLES[key]
        cur = s.get(key)
        try:
            idx = vals.index(cur)
        except ValueError:
            idx = -1
        s[key] = vals[(idx + 1) % len(vals)]
    elif key in TOGGLES:
        s[key] = not s.get(key, False)

    save_settings(ADMIN_ID, s)
    await call.message.edit_reply_markup(reply_markup=video_settings_kb(s))
    await call.answer("Сохранено")


@router.message(States.ad_text)
async def save_ad_text(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    await state.clear()
    if not text or text.startswith("/") or text in MENU_TEXTS:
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
    _, field, val = call.data.split(":")
    s = get_settings(ADMIN_ID)
    if field == "mood":
        s["bot_mood"] = val
    elif field == "gender":
        s["bot_gender"] = val
    save_settings(ADMIN_ID, s)
    await call.message.edit_reply_markup(reply_markup=persona_kb(s))
    await call.answer("Сохранено")


@router.message(F.text == "🎬 Создать клип")
async def ask_topic(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(States.clip_prompt)
    await message.answer("Напиши тему или сценарий для ролика:")


@router.message(States.clip_prompt)
async def create_clip(message: Message, state: FSMContext):
    text = (message.text or "").strip()

    if not text or text.startswith("/") or text in MENU_TEXTS:
        await state.clear()
        if message.from_user.id != ADMIN_ID:
            return
        if text.startswith("/start") or text == "🎬 Создать клип":
            await message.answer("🚀 Выбери действие:", reply_markup=main_menu())
        elif text == "⚙️ Настройки":
            await message.answer("⚙️ Выбери раздел:", reply_markup=settings_menu_kb())
        elif text == "📋 Мои задачи":
            await show_tasks(message, state)
        elif text == "ℹ️ Инфо":
            await info(message, state)
        return

    await state.clear()
    s = get_settings(ADMIN_ID)
    task_id = enqueue(ADMIN_ID, "clip", {"topic": text, "settings": s})
    await message.answer(f"🎬 Задача #{task_id} поставлена в очередь. Пришлю видео, когда воркер закончит.")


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


@router.message(F.text == "ℹ️ Инфо")
async def info(message: Message, state: FSMContext):
    await state.clear()
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer(
        "ℹ️ AI-видеофабрика\n"
        "• 🎬 Создать клип — напиши тему\n"
        "• ⚙️ Настройки — видео, голос, субтитры, реклама\n"
        "• 📋 Мои задачи — статус очереди\n"
        "Воркеры: Kaggle (видео)."
    )
