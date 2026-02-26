import asyncio
import os
from database import (
    init_db,
    add_task,
    get_all_tasks,
    get_all_tasks_for_csv,
    set_task_status,
    set_task_category,
)

async def test_database():
    print("Testing database operations...")
    
    # Инициализируем базу данных
    await init_db()
    print("[OK] Database initialized")
    
    # Добавим несколько тестовых задач
    await add_task(12345, "First task", category="urgent")
    print("[OK] Added first task")
    
    await add_task(12345, "Second task", category="medium")
    print("[OK] Added second task")
    
    await add_task(12345, "Third task", category="low")
    print("[OK] Added third task")
    
    # Получим все задачи
    tasks = await get_all_tasks(12345)
    print(f"[OK] Retrieved tasks: {len(tasks)} items")
    
    for task in tasks:
        task_id, task_text, status, category, created_at = task
        print(
            f"  - ID: {task_id}, Text: {task_text}, "
            f"Status: {status}, Category: {category}, Date: {created_at}"
        )
    
    # Проверим порядок задач (должны быть в порядке добавления)
    if len(tasks) >= 3:
        first_task = tasks[0][1]  # Текст первой задачи
        last_task = tasks[-1][1]  # Текст последней задачи
        
        if first_task == "First task" and last_task == "Third task":
            print("[OK] Tasks are sorted correctly (by insertion order)")
        else:
            print("[ERROR] Tasks are sorted incorrectly")

    # Проверим изменение статуса и категории
    if tasks:
        first_task_id = tasks[0][0]
        status_updated = await set_task_status(12345, first_task_id, "done")
        category_updated = await set_task_category(12345, first_task_id, "low")
        print(f"[OK] Status updated: {status_updated}, Category updated: {category_updated}")
    
    # Получим задачи для CSV
    csv_tasks = await get_all_tasks_for_csv(12345)
    print(f"[OK] Retrieved tasks for CSV: {len(csv_tasks)-1} items (without header)")

    if csv_tasks:
        print(f"[OK] CSV header: {csv_tasks[0]}")
    
    print("\nTesting completed!")
    print(f"Database file: {os.path.abspath('tasks.db')}")

if __name__ == "__main__":
    asyncio.run(test_database())
