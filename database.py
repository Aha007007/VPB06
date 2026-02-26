import aiosqlite
from datetime import datetime

# Путь к базе данных
DB_PATH = "tasks.db"

VALID_STATUSES = {"current", "done"}
VALID_CATEGORIES = {"urgent", "medium", "low"}


def format_created_at(value) -> str:
    created_at_str = str(value)
    parsed_dt = None

    for fmt in (
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S",
    ):
        try:
            parsed_dt = datetime.strptime(created_at_str, fmt)
            break
        except ValueError:
            continue

    if parsed_dt:
        return parsed_dt.strftime("%d.%m.%Y %H:%M")

    return created_at_str


async def init_db():
    """
    Инициализирует базу данных и создает/мигрирует таблицу tasks.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            '''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'current' CHECK(status IN ('current','done')),
                category TEXT NOT NULL DEFAULT 'medium' CHECK(category IN ('urgent','medium','low')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            '''
        )

        # Миграция старой схемы: если столбцов нет, добавим.
        cursor = await db.execute("PRAGMA table_info(tasks)")
        columns = [row[1] for row in await cursor.fetchall()]

        if "status" not in columns:
            await db.execute(
                "ALTER TABLE tasks ADD COLUMN status TEXT NOT NULL DEFAULT 'current'"
            )
            await db.execute(
                "UPDATE tasks SET status = 'current' WHERE status IS NULL OR status = ''"
            )

        if "category" not in columns:
            await db.execute(
                "ALTER TABLE tasks ADD COLUMN category TEXT NOT NULL DEFAULT 'medium'"
            )
            await db.execute(
                "UPDATE tasks SET category = 'medium' WHERE category IS NULL OR category = ''"
            )

        await db.commit()


async def add_task(user_id: int, task_text: str, category: str = "medium"):
    """
    Добавляет новую задачу в базу данных.
    """
    if category not in VALID_CATEGORIES:
        category = "medium"

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO tasks (user_id, text, status, category, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, task_text, "current", category, datetime.now()),
        )
        await db.commit()


async def get_all_tasks(user_id: int):
    """
    Получает все задачи пользователя.
    Возвращает: (id, text, status, category, created_at)
    """
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, text, status, category, created_at FROM tasks WHERE user_id = ? ORDER BY created_at",
            (user_id,),
        )
        return await cursor.fetchall()


async def get_task_by_id(user_id: int, task_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, text, status, category, created_at FROM tasks WHERE user_id = ? AND id = ?",
            (user_id, task_id),
        )
        return await cursor.fetchone()


async def set_task_status(user_id: int, task_id: int, status: str) -> bool:
    if status not in VALID_STATUSES:
        return False

    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "UPDATE tasks SET status = ? WHERE user_id = ? AND id = ?",
            (status, user_id, task_id),
        )
        await db.commit()
        return cursor.rowcount > 0


async def set_task_category(user_id: int, task_id: int, category: str) -> bool:
    if category not in VALID_CATEGORIES:
        return False

    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "UPDATE tasks SET category = ? WHERE user_id = ? AND id = ?",
            (category, user_id, task_id),
        )
        await db.commit()
        return cursor.rowcount > 0


async def get_all_tasks_for_csv(user_id: int):
    """
    Получает все задачи пользователя для CSV.
    Возвращает список с заголовком: (ID, Task Text, User ID, Status, Category, Created At)
    """
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, text, user_id, status, category, created_at FROM tasks WHERE user_id = ? ORDER BY created_at",
            (user_id,),
        )
        rows = await cursor.fetchall()

    formatted_rows = []
    for task_id, task_text, user_id_value, status, category, created_at in rows:
        formatted_rows.append(
            (
                task_id,
                task_text,
                user_id_value,
                status,
                category,
                format_created_at(created_at),
            )
        )

    header = [(
        "ID",
        "Task Text",
        "User ID",
        "Status",
        "Category",
        "Created At",
    )]
    return header + formatted_rows
