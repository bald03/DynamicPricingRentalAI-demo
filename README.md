# DynamicPricingRentalAI

Основа для дипломного проекта: динамическое ценообразование аренды с ИИ и RAG-контекстом на основе событий и погоды.

## Стек

- FastAPI
- PostgreSQL
- Qdrant
- Redis
- SQLAlchemy + Alembic
- KudaGo public API (события)
- Open-Meteo API (погода)

## Быстрый старт

1. Создайте env-файл:
   - скопируйте `.env.example` в `.env`
2. Запустите инфраструктуру:
   - `docker compose up -d`
3. Запустите миграции:
   - `.\.venv\Scripts\python.exe -m alembic upgrade head`
4. Запустите API:
   - `.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`

Подробные руководства:

- Цикл запуска проекта: `docs/run-guide.md`
- Запуск тестов: `docs/test-guide.md`

## Проверка API

- Глобальная проверка здоровья: `GET http://localhost:8000/health`
- Проверка здоровья: `GET http://localhost:8000/api/v1/health`
- Создание объявлений: `POST http://localhost:8000/api/v1/listings`
- Получение объявлений: `GET http://localhost:8000/api/v1/listings/{id}`
- Базовый расчет цены: `POST http://localhost:8000/api/v1/pricing/calculate`
- Поиск событий: `GET http://localhost:8000/api/v1/events/search?city=Казань&query=концерт`
- Отфильтрованный список событий: `GET http://localhost:8000/api/v1/events?city=Казань&date_from=2026-05-01&date_to=2026-05-31&category=concert`
- Загрузка событий (KudaGo): `POST http://localhost:8000/api/v1/ingestion/events`
- Загрузка локальных seed-событий: `POST http://localhost:8000/api/v1/ingestion/events/seed`
- Переиндексация чанков событий: `POST http://localhost:8000/api/v1/ingestion/events/reindex`
- Загрузка погоды (Open-Meteo): `POST http://localhost:8000/api/v1/ingestion/weather`
- Семантический поиск RAG: `POST http://localhost:8000/api/v1/rag/search`
- Построение RAG-контекста: `POST http://localhost:8000/api/v1/rag/context`
- Swagger: `http://localhost:8000/docs`

## Этап 5: интеграция погоды

- Загрузка погоды сохраняет: дату, температуру, осадки, скорость ветра, описание погоды, флаг опасной погоды.
- Базовый расчет цены теперь включает `weather_factor` в `applied_factors`.

## Этап 6: загрузка событий

- `city_events` теперь хранит: название, описание, дату/время, площадку, координаты, категорию, оценку популярности, source url, город, район.
- Можно загружать данные из KudaGo, а также использовать локальный seed-набор данных для контролируемых демо.

## Этап 7: индексация RAG

- Описания событий очищаются и разбиваются на чанки.
- Эмбеддинги чанков вычисляются локальным semantic-hash encoder и индексируются в коллекцию Qdrant `event_chunks`.
- Метаданные в payload вектора: `event_id`, `event_start_at`, `city`, `geo`, `category`, `popularity_score`, `source_url`.
- API для извлечения данных:
  - `POST /api/v1/rag/search`
  - `POST /api/v1/rag/context`
