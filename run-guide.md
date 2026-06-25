# Полный Цикл Запуска

## 1. Открыть терминал в папке проекта

```powershell
cd "D:\Study\pgtu\diploma\DynamicPricingRentalAI"
```

## 2. Активировать виртуальное окружение

```powershell
.\.venv\Scripts\Activate.ps1
```

Если PowerShell блокирует запуск скрипта:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 3. Обновить зависимости

Эту команду стоит выполнять после изменения `requirements.txt`.

```powershell
pip install -r requirements.txt
```

## 4. Запустить инфраструктуру

Убедись, что Docker Desktop запущен, затем выполни:

```powershell
docker compose up -d
docker compose ps
```

Ожидаемые контейнеры:

- `dp_postgres`
- `dp_qdrant`
- `dp_redis`

## 5. Применить миграции базы данных

```powershell
python -m alembic upgrade head
python -m alembic current
```

Ожидаемый результат: текущая ревизия отмечена как `head`.

## 6. Запустить backend

```powershell
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 7. Открыть Swagger

- `http://localhost:8000/docs`

## Быстрый перезапуск после изменений

Если менялся только Python-код:

- `uvicorn --reload` обычно перезагружает приложение автоматически.

Если менялись модели БД или миграции:

1. Остановить API: `Ctrl+C`
2. Выполнить:

```powershell
python -m alembic upgrade head
```

3. Запустить API снова.

Если менялся `docker-compose.yml`:

```powershell
docker compose up -d
```

## Рекомендуемый порядок демонстрации

1. Обновить данные через `ingestion` endpoint'ы или дождаться фоновых задач.
2. При необходимости выполнить `POST /api/v1/ingestion/events/reindex`.
3. Проверить `GET /health` и `GET /health/scheduler`.
4. Открыть `http://localhost:8000/docs` и запускать сценарии через Swagger.

## Частые проблемы

### `No module named alembic.__main__`

Используется системный Python, а не `.venv`.

Решение:

```powershell
.\.venv\Scripts\Activate.ps1
python -m alembic upgrade head
```

### Ошибка подключения Docker (`dockerDesktopLinuxEngine`)

Запусти Docker Desktop и дождись статуса `Engine running`, затем снова выполни `docker compose up -d`.

### База `dynamic_pricing` не найдена

Создай БД в pgAdmin или через команду:

```powershell
docker exec dp_postgres psql -U postgres -d postgres -c "CREATE DATABASE dynamic_pricing;"
```

После этого снова выполни миграции.
