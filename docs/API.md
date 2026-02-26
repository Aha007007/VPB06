# API и внутренняя архитектура

## Модуль `database.py`

### Константы

- `DB_PATH` — путь к SQLite-файлу БД.
- `VALID_STATUSES` — допустимые статусы: `current`, `done`.
- `VALID_CATEGORIES` — допустимые категории: `urgent`, `medium`, `low`.

### Функции

- `format_created_at(value) -> str`
  - Преобразует дату к виду `ДД.ММ.ГГГГ ЧЧ:ММ`.

- `init_db()`
  - Создаёт таблицу `tasks` при отсутствии.
  - Выполняет миграцию старой схемы и добавляет поля `status`, `category`.

- `add_task(user_id: int, task_text: str, category: str = "medium")`
  - Добавляет задачу.
  - Статус новой задачи всегда `current`.

- `get_all_tasks(user_id: int)`
  - Возвращает задачи пользователя.
  - Формат: `(id, text, status, category, created_at)`.

- `get_task_by_id(user_id: int, task_id: int)`
  - Возвращает одну задачу по `id`.

- `set_task_status(user_id: int, task_id: int, status: str) -> bool`
  - Обновляет статус задачи.

- `set_task_category(user_id: int, task_id: int, category: str) -> bool`
  - Обновляет категорию задачи.

- `get_all_tasks_for_csv(user_id: int)`
  - Возвращает данные для CSV c заголовком:
    - `ID`
    - `Task Text`
    - `User ID`
    - `Status`
    - `Category`
    - `Created At`

## Модуль `main.py`

### Состояния FSM

- `TaskStates.waiting_for_task_text`
- `TaskStates.waiting_for_task_category`

### Клавиатуры

- `main_keyboard()` — главное меню.
- `category_choice_keyboard()` — выбор категории при создании.
- `task_action_keyboard(task_id, status)` — кнопки действий для карточки задачи.

### Основные обработчики

- `/start` → `send_welcome`
- `/categories` → `show_categories_command`
- `/add` → `add_task_handler`
- `/list` → `list_tasks_handler`
- `/list_csv` → `list_tasks_csv_handler`

Callback-обработчики:

- `add_task` → запуск сценария создания задачи.
- `addcat_*` → выбор категории при создании.
- `list_tasks` → показ задач.
- `export_csv` → выгрузка CSV.
- `st_*` → изменение статуса.
- `cat_*` → изменение категории.

### Вспомогательные функции

- `send_tasks_list(message, user_id)` — рендер списка задач и карточек.
- `send_tasks_csv(message, user_id)` — подготовка и отправка CSV.
- `categories_help_text()` — текст с определениями категорий.

## Схема callback_data

- Добавление:
  - `add_task`
  - `addcat_urgent`
  - `addcat_medium`
  - `addcat_low`
  - `addcat_cancel`

- Управление задачей:
  - `st_done_<task_id>`
  - `st_current_<task_id>`
  - `cat_urgent_<task_id>`
  - `cat_medium_<task_id>`
  - `cat_low_<task_id>`

