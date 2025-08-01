# FastAPI Portfolio

Набір проектів на FastAPI для демонстрації різних можливостей фреймворку.

## Швидкий старт

```bash
# Встановлення
pip install -r requirements.txt

# Веб-панель
python portfolio_website.py

# Консольне управління
python run_all_projects.py
```

## Проекти

### 1. FastAPI Users (http://localhost:8000)
- Базовий CRUD для користувачів
- SQLite + in-memory база

### 2. To-Do List (http://localhost:8001)
- Управління завданнями
- Пріоритети, статуси, статистика

### 3. E-Commerce Chat (http://localhost:8002)
- Товари, замовлення, WebSocket чат
- Складні Pydantic моделі

## Веб-панель

Головний інтерфейс: http://localhost:9000
- Управління проектами
- Моніторинг системи
- Інтерактивні тести

## Технології

- FastAPI 0.115.6
- Pydantic 2.10.4
- WebSocket 14.1
- aiohttp, aiomysql
- psutil для моніторингу

## 📁Структура

```
projects/
├── fastapi_users/     # Базовий CRUD
├── todo_list/         # Система завдань
├── ecommerce_chat/    # E-commerce + чат
└── async_clients/     # Асинхронні клієнти

portfolio_website.py   # Веб-панель
run_all_projects.py    # Консольне управління
requirements.txt       # Залежності
```