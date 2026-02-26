from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
import asyncio
import csv
import io
import tempfile
import os
from database import (
    init_db,
    add_task,
    get_all_tasks,
    get_all_tasks_for_csv,
    set_task_status,
    set_task_category,
    format_created_at,
)
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Получаем токен из переменной окружения
BOT_TOKEN = os.getenv("BOT_TOKEN")

# Инициализируем бота и диспетчер
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


class TaskStates(StatesGroup):
    waiting_for_task_text = State()
    waiting_for_task_category = State()


CATEGORY_LABELS = {
    "urgent": "Срочно",
    "medium": "Среднесрочно",
    "low": "Не срочно",
}

STATUS_LABELS = {
    "current": "Текущая",
    "done": "Завершенная",
}


def main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить задачу", callback_data="add_task")],
            [InlineKeyboardButton(text="📋 Список задач", callback_data="list_tasks")],
            [InlineKeyboardButton(text="📊 Экспорт в CSV", callback_data="export_csv")],
            [InlineKeyboardButton(text="ℹ️ Категории", callback_data="show_categories")],
        ]
    )


def category_choice_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔥 Срочно", callback_data="addcat_urgent"),
                InlineKeyboardButton(text="🕒 Среднесрочно", callback_data="addcat_medium"),
            ],
            [InlineKeyboardButton(text="🌱 Не срочно", callback_data="addcat_low")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="addcat_cancel")],
        ]
    )


def task_action_keyboard(task_id: int, status: str) -> InlineKeyboardMarkup:
    status_button = (
        InlineKeyboardButton(text="✅ Завершить", callback_data=f"st_done_{task_id}")
        if status == "current"
        else InlineKeyboardButton(text="↩️ Вернуть в текущие", callback_data=f"st_current_{task_id}")
    )

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [status_button],
            [
                InlineKeyboardButton(text="🔥 Срочно", callback_data=f"cat_urgent_{task_id}"),
                InlineKeyboardButton(text="🕒 Среднесрочно", callback_data=f"cat_medium_{task_id}"),
            ],
            [InlineKeyboardButton(text="🌱 Не срочно", callback_data=f"cat_low_{task_id}")],
        ]
    )


def categories_help_text() -> str:
    return (
        "Категории задач:\n"
        "🔥 Срочно — выполнить в ближайшие 24 часа.\n"
        "🕒 Среднесрочно — важно, но можно в горизонте 2–7 дней.\n"
        "🌱 Не срочно — без критичного дедлайна, можно позже."
    )


@dp.message(Command("start"))
async def send_welcome(message: types.Message):
    await message.answer(
        "Привет! Это бот для хранения задач.\n"
        "Нажмите кнопку для действия.",
        reply_markup=main_keyboard(),
    )


@dp.message(Command("categories"))
async def show_categories_command(message: types.Message):
    await message.answer(categories_help_text(), reply_markup=main_keyboard())


@dp.callback_query(lambda c: c.data == "show_categories")
async def show_categories_button(callback_query: types.CallbackQuery):
    await callback_query.answer()
    await callback_query.message.answer(categories_help_text(), reply_markup=main_keyboard())


@dp.callback_query(lambda c: c.data == "add_task")
async def process_add_task_button(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.set_state(TaskStates.waiting_for_task_text)
    await callback_query.message.answer(
        "Введите текст задачи одним сообщением.",
        reply_markup=main_keyboard(),
    )


@dp.message(TaskStates.waiting_for_task_text)
async def handle_task_text_input(message: types.Message, state: FSMContext):
    task_text = (message.text or "").strip()

    if not task_text:
        await message.answer(
            "Текст задачи пустой. Введите задачу обычным сообщением.",
            reply_markup=main_keyboard(),
        )
        return

    await state.update_data(task_text=task_text)
    await state.set_state(TaskStates.waiting_for_task_category)
    await message.answer(
        "Выберите категорию задачи:",
        reply_markup=category_choice_keyboard(),
    )


@dp.callback_query(lambda c: c.data.startswith("addcat_"))
async def handle_task_category_choice(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()

    if callback_query.data == "addcat_cancel":
        await state.clear()
        await callback_query.message.answer("Добавление задачи отменено.", reply_markup=main_keyboard())
        return

    current_state = await state.get_state()
    if current_state != TaskStates.waiting_for_task_category.state:
        await callback_query.message.answer(
            "Сначала нажмите «Добавить задачу» и введите текст.",
            reply_markup=main_keyboard(),
        )
        return

    category = callback_query.data.replace("addcat_", "", 1)
    data = await state.get_data()
    task_text = data.get("task_text")

    if not task_text:
        await state.clear()
        await callback_query.message.answer(
            "Текст задачи не найден. Начните заново через кнопку «Добавить задачу».",
            reply_markup=main_keyboard(),
        )
        return

    try:
        await add_task(callback_query.from_user.id, task_text, category=category)
        await state.clear()
        await callback_query.message.answer(
            f"Задача добавлена: {task_text}\n"
            f"Категория: {CATEGORY_LABELS.get(category, category)}\n"
            "Статус: Текущая",
            reply_markup=main_keyboard(),
        )
    except Exception as e:
        await callback_query.message.answer(
            "Произошла ошибка при добавлении задачи. Попробуйте еще раз.",
            reply_markup=main_keyboard(),
        )
        print(f"Ошибка при добавлении задачи: {e}")


@dp.callback_query(lambda c: c.data == "list_tasks")
async def process_list_tasks_button(callback_query: types.CallbackQuery):
    await callback_query.answer()
    await send_tasks_list(callback_query.message, callback_query.from_user.id)


@dp.callback_query(lambda c: c.data == "export_csv")
async def process_export_csv_button(callback_query: types.CallbackQuery):
    await callback_query.answer()
    await send_tasks_csv(callback_query.message, callback_query.from_user.id)


@dp.callback_query(lambda c: c.data.startswith("st_"))
async def process_status_change(callback_query: types.CallbackQuery):
    await callback_query.answer()
    try:
        _, new_status, task_id_raw = callback_query.data.split("_", 2)
        task_id = int(task_id_raw)
    except ValueError:
        await callback_query.message.answer("Некорректные данные задачи.", reply_markup=main_keyboard())
        return

    updated = await set_task_status(callback_query.from_user.id, task_id, new_status)
    if updated:
        await callback_query.message.answer(
            f"Статус задачи #{task_id} изменен на: {STATUS_LABELS.get(new_status, new_status)}",
            reply_markup=main_keyboard(),
        )
    else:
        await callback_query.message.answer(
            f"Не удалось изменить статус задачи #{task_id}.",
            reply_markup=main_keyboard(),
        )


@dp.callback_query(lambda c: c.data.startswith("cat_"))
async def process_category_change(callback_query: types.CallbackQuery):
    await callback_query.answer()
    try:
        _, new_category, task_id_raw = callback_query.data.split("_", 2)
        task_id = int(task_id_raw)
    except ValueError:
        await callback_query.message.answer("Некорректные данные задачи.", reply_markup=main_keyboard())
        return

    updated = await set_task_category(callback_query.from_user.id, task_id, new_category)
    if updated:
        await callback_query.message.answer(
            f"Категория задачи #{task_id} изменена на: {CATEGORY_LABELS.get(new_category, new_category)}",
            reply_markup=main_keyboard(),
        )
    else:
        await callback_query.message.answer(
            f"Не удалось изменить категорию задачи #{task_id}.",
            reply_markup=main_keyboard(),
        )


@dp.message(Command("add"))
async def add_task_handler(message: types.Message):
    task_text = message.text[len("/add ") :].strip() if len(message.text) > 5 else ""

    if not task_text:
        await message.answer(
            "После /add нужен текст.\n"
            "Пример: /add Купить продукты\n"
            "Для выбора категории нажмите «Добавить задачу».",
            reply_markup=main_keyboard(),
        )
        return

    try:
        await add_task(message.from_user.id, task_text, category="medium")
        await message.answer(
            f"Задача добавлена: {task_text}\n"
            "Категория: Среднесрочно\n"
            "Статус: Текущая",
            reply_markup=main_keyboard(),
        )
    except Exception as e:
        await message.answer(
            "Произошла ошибка при добавлении задачи. Попробуйте еще раз.",
            reply_markup=main_keyboard(),
        )
        print(f"Ошибка при добавлении задачи: {e}")


@dp.message(Command("list"))
async def list_tasks_handler(message: types.Message):
    await send_tasks_list(message, message.from_user.id)


async def send_tasks_list(message: types.Message, user_id: int):
    try:
        tasks = await get_all_tasks(user_id)

        if not tasks:
            await message.answer("У вас пока нет задач.", reply_markup=main_keyboard())
            return

        await message.answer("Ваши задачи:", reply_markup=main_keyboard())
        for task in tasks:
            task_id, task_text, status, category, created_at = task
            created_at_str = format_created_at(created_at)
            await message.answer(
                f"#{task_id} {task_text}\n"
                f"Статус: {STATUS_LABELS.get(status, status)}\n"
                f"Категория: {CATEGORY_LABELS.get(category, category)}\n"
                f"Создано: {created_at_str}",
                reply_markup=task_action_keyboard(task_id, status),
            )
    except Exception as e:
        await message.answer(
            "Произошла ошибка при получении задач. Попробуйте еще раз.",
            reply_markup=main_keyboard(),
        )
        print(f"Ошибка при получении задач: {e}")


@dp.message(Command("list_csv"))
async def list_tasks_csv_handler(message: types.Message):
    await send_tasks_csv(message, message.from_user.id)


async def send_tasks_csv(message: types.Message, user_id: int):
    temp_file_path = None
    try:
        tasks_data = await get_all_tasks_for_csv(user_id)

        if len(tasks_data) <= 1:
            await message.answer(
                "У вас пока нет задач для экспорта.", reply_markup=main_keyboard()
            )
            return

        csv_buffer = io.StringIO(newline="")
        writer = csv.writer(csv_buffer, delimiter=";")
        for row in tasks_data:
            writer.writerow(row)
        csv_buffer.seek(0)

        with tempfile.NamedTemporaryFile(
            mode="w",
            delete=False,
            suffix=".csv",
            encoding="utf-8-sig",
            newline="",
        ) as temp_file:
            temp_file.write(csv_buffer.getvalue())
            temp_file_path = temp_file.name

        await message.answer_document(
            FSInputFile(temp_file_path, filename=f"tasks_{user_id}.csv"),
            caption="Ваши задачи в формате CSV",
            reply_markup=main_keyboard(),
        )
    except Exception as e:
        await message.answer(
            "Произошла ошибка при создании CSV-файла. Попробуйте еще раз.",
            reply_markup=main_keyboard(),
        )
        print(f"Ошибка при создании CSV: {e}")
    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            os.unlink(temp_file_path)


async def main():
    await init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
