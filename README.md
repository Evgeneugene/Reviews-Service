# IMDB Review Similarity Service

**Возможности**
- Дообучение DistilBERT на IMDB, сохранение эмбеддингов в PostgreSQL (pgvector)
- Асинхронный пайплайн Celery + Redis
- REST API для поиска похожих отзывов
- Кэширование результатов поиска в Redis
- Полный docker-compose (Postgres + Redis + FastAPI + Celery + Flower)
- Тесты для API и Celery-тасков (pytest)

---

## Стек технологий

- Python 3.11+
- FastAPI + Pydantic
- PostgreSQL + pgvector
- Redis + Celery
- PyTorch + Transformers
- SQLAlchemy (async) + Psycopg3

---

## Структура проекта

```
app/
├── api/         # FastAPI-приложение (эндпоинты)
├── db/          # Модели и подключение к БД
├── model/       # Работа с ML-моделью
├── scripts/     # Скрипты инициализации и обучения
├── shared/      # Утилиты и конфиги
├── worker/      # Celery-таски и сервисы
```

---

## Быстрый старт

### 1. Клонируйте репозиторий

```bash
git clone https://github.com/yourusername/imdb-similarity-service.git
cd imdb-similarity-service
```

### 2. Запуск через Docker Compose

```bash
docker compose up --profile init
```

- Будут подняты сервисы: PostgreSQL (с pgvector), Redis, FastAPI, Celery worker, Flower (мониторинг задач).
- Отдельный сервис init добавит эмбеддинги сразу в PostgreSQL
- Swagger API будет доступен на http://localhost:8000/docs

### 3. Инициализация БД и обучение модели (опционально)

Если требуется вручную инициализировать БД и обучить модель:

```bash
docker compose run --rm api poetry run python app/scripts/init_db.py
docker compose run --rm api poetry run python app/scripts/train_model.py
```

---

## Локальная разработка

1. Установите Poetry и зависимости:

```bash
poetry install
```

2. Запустите PostgreSQL и Redis:

```bash
docker compose up -d db redis
```

3. Запустите FastAPI:

```bash
poetry run uvicorn app.api.main:app 
```

4. Запустите Celery worker:

```bash
poetry run celery -A app.worker.celery_app worker --loglevel=info
```

---

## API Эндпоинты

1Read file: app/api/schemas.py
Read file: app/api/routes.py
Вот точные форматы запросов и ответов для всех API-эндпоинтов, согласно вашим схемам и роутам. Привожу примеры в формате curl для вставки в README.md:

---

### 1. Добавить отзыв

**POST /add_review**

```bash
curl -X POST http://localhost:8000/add_review \
  -H "Content-Type: application/json" \
  -d '{"text": "This movie was amazing!"}'
```

**Ответ:**
```json
{
  "task_id": "string"
}
```

---

### 2. Найти похожие отзывы

**POST /find_similar**

```bash
curl -X POST "http://localhost:8000/find_similar?limit=3" \
  -H "Content-Type: application/json" \
  -d '{"text": "This movie was amazing!"}'
```
- Параметр `limit` (опционально, по умолчанию 3, максимум 10): сколько похожих отзывов вернуть.

**Ответ:**
```json
{
  "task_id": "string"
}
```

---

### 3. Проверить статус задачи

**GET /status/{task_id}**

```bash
curl http://localhost:8000/status/<task_id>
```

**Ответ (ожидание):**
```json
{
  "status": "pending",
  "data": null
}
```

**Ответ (выполнено, пример для поиска похожих):**
```json
{
  "status": "done",
  "data": {
    "query": "This movie was amazing!",
    "results": [
      {
        "id": 42,
        "text": "The movie was fantastic, I loved every minute of it!",
        "similarity": 0.89
      },
      {
        "id": 128,
        "text": "What an incredible film, definitely recommend watching it!",
        "similarity": 0.76
      },
      {
        "id": 315,
        "text": "Great performances by the entire cast, truly amazing.",
        "similarity": 0.72
      }
    ]
  }
}
```

**Ответ (ошибка):**
```json
{
  "status": "error",
  "error": "Error message"
}
```

---

Если хотите, я могу сразу внести эти curl-примеры и форматы ответов в ваш README.md вместо текущих описаний. Подтвердите или уточните, если нужно что-то особенное по формулировкам!

---

## Тестирование

```bash
poetry run pytest
```

---

## Переменные окружения

Создайте файл `.env` в корне проекта. Пример содержимого:
```
POSTGRES_DB=reviews_db
POSTGRES_USER=user
POSTGRES_PASSWORD=pass
POSTGRES_HOST=db
POSTGRES_PORT=5432

REDIS_HOST=redis
REDIS_PORT=6379
```

---

## Полезные команды

- Мониторинг задач Celery: http://localhost:5555 (Flower)
- Логи FastAPI и worker: папка `logs/`

---

## Примечания

- Модель и эмбеддинги сохраняются в папке `model/`.
- Предрассчитанные эмбеддинги находятся в `vectors/vectors.pt`
---

## Авторы

Evgenii (tg: @Evlevgen)

---