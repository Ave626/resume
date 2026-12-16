# FluxGuard

Распределённый B2B WAF, Anti-Bot и Dynamic Rate Limiter с разделением на Fast Path (синхронная проверка запросов) и Slow Path (асинхронный сбор телеметрии и выявление аномалий).

Интеграция с клиентской инфраструктурой строится по модели **Forward-Auth / Sidecar**: обратный прокси (Nginx `auth_request` / Envoy) отправляет лёгкий подзапрос с метаданными входящего трафика на FluxGuard и получает решение (`200`, `403`, `429`) до передачи запроса в upstream-сервис.

---

## Архитектура

### 1. Dual-Path обработка трафика

```text
Client -> Nginx (auth_request)
            |
            +--> [Fast Path] GET /api/v1/inspect (X-FluxGuard-Key, X-Real-IP, X-Original-URI, X-Original-Method)
            |       |
            |       +--> Redis (1 RTT): Blacklist Set + Lua-скрипт (GCRA Rate Limiter)
            |       +--> RabbitMQ (fire-and-forget): публикация события запроса
            |
            +--> [Slow Path] RabbitMQ -> aio-pika / Taskiq Workers
                    |
                    +--> PostgreSQL: батчевая запись телеметрии
                    +--> Эвристики аномалий -> запись инцидента -> авто-бан IP в Redis Blacklist (TTL)
```

- **Control Plane (`auth`, `projects`, `rule`):** CRUD-операции через PostgreSQL с синхронизацией активной конфигурации в Redis.
- **Data Plane (`inspection`):** работает только с Redis без запросов к PostgreSQL на горячем пути (целевой бюджет `<10ms` p99).
- **Analytics & Mitigation (`telemetry`, `incidents`):** вынесены в фоновые воркеры, чтобы не влиять на задержку клиентских запросов.

### 2. Слои внутри фич (Clean Architecture / Vertical Slice)

Каждая фича в `app/features/<feature>/` разделена на 4 слоя:
- `domain/` - сущности (`Entity`), перечисления, инварианты, чистая бизнес-логика без зависимостей от фреймворков.
- `application/` - команды, use cases, интерфейсы репозиториев, кэша и Unit of Work.
- `infrastructure/` - ORM-модели SQLAlchemy, мапперы, репозитории, `SqlAlchemyUnitOfWork`, клиенты Redis/HTTP/брокера, воркеры.
- `presentation/` - FastAPI-роутеры, Pydantic-схемы, DI-провайдеры (`Depends`).

---

## Стек

- **Python:** 3.12+
- **API:** FastAPI, Pydantic v2, Uvicorn
- **БД и миграции:** PostgreSQL 16, SQLAlchemy 2 (async), `asyncpg`, Alembic
- **Кэш и Rate Limiting:** Redis 7 (`redis.asyncio`, Lua-скрипты)
- **Очереди и фоновые задачи:** RabbitMQ (`aio-pika`), Taskiq (`taskiq-aio-pika`)
- **Почта:** Resend REST API (`httpx`)
- **Управление зависимостями:** Poetry 2

---

## Структура проекта

```text
FluxGuard/
├── alembic/                     # Миграции БД (async)
├── app/
│   ├── core/                    # Базовые классы DDD, UoW, настройки, БД, Redis, Taskiq, error handlers
│   ├── features/
│   │   ├── auth/                # [Готово] Passwordless OTP (Redis + Resend), JWT, /auth/me
│   │   ├── projects/            # [Готово] Проекты клиентов и API-ключи (fg_live_...)
│   │   ├── rule/                # [Готово] Правила фильтрации и rate-limit + синхронизация с Redis
│   │   ├── inspection/          # [Готово] Fast Path эндпоинт + GCRA Lua-скрипт
│   │   ├── telemetry/           # [Готово] Batch-консьюмер RabbitMQ -> PostgreSQL + статистика
│   │   └── incidents/           # [Готово] Детекция аномалий, инциденты и авто-бан IP
│   ├── main.py                  # Точка входа FastAPI (lifespan, middleware, роутеры)
│   └── worker.py                # Точка входа Taskiq worker
├── deploy/                      # Конфигурация Nginx auth_request (nginx.conf) и заготовки Compose
├── tests/                       # Unit и integration тесты (pytest)
├── alembic.ini
├── Makefile
└── pyproject.toml
```

---

## Конфигурация (`.env`)

Настройки загружаются из `.env` через `app/core/infrastructure/config/settings.py`:

| Переменная | Назначение | Значение по умолчанию |
| :--- | :--- | :--- |
| `APP_NAME` | Имя приложения | `FluxGuard` |
| `ENVIRONMENT` | Среда (`development` / `production`) | `development` |
| `DEBUG` | Логирование SQL-запросов и отладка | `False` |
| `POSTGRES_HOST`, `POSTGRES_PORT` | Адрес PostgreSQL | `localhost`, `5432` |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Учётные данные и БД | `postgres`, `postgres`, `fluxguard` |
| `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB` | Подключение к Redis | `localhost`, `6379`, `0` |
| `RABBITMQ_HOST`, `RABBITMQ_PORT`, `RABBITMQ_USER`, `RABBITMQ_PASSWORD` | Подключение к RabbitMQ | `localhost`, `5672`, `guest`, `guest` |
| `JWT_SECRET_KEY`, `JWT_ALGORITHM` | Подпись JWT | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS` | Срок жизни токенов | `15`, `30` |
| `RESEND_API_KEY`, `EMAIL_FROM` | Отправка OTP-кодов через Resend API | `None`, `FluxGuard <onboarding@resend.dev>` |

---

## Локальный запуск

### Требования
- Python 3.12+, Poetry
- Запущенные PostgreSQL, Redis и RabbitMQ

### Установка и миграции

```bash
make install
make migrate
```

### Запуск сервисов

```bash
# API (http://localhost:8000, Swagger: http://localhost:8000/docs)
make dev

# Фоновый воркер Taskiq (отправка OTP и фоновые задачи)
make worker
```

### Работа с миграциями

```bash
make makemigrations m="describe change"
make migrate
make downgrade
```

---

## Реализованные API-эндпоинты

Базовый префикс: `/api/v1` (плюс системный `GET /health`).

### Auth (`/api/v1/auth`)
- `POST /auth/request-code` - генерация 6-значного OTP (TTL 300 сек в Redis) и постановка задачи отправки письма в RabbitMQ/Taskiq.
- `POST /auth/verify` - проверка OTP (с удалением для защиты от replay), создание/поиск пользователя, выдача пары JWT (`access_token`, `refresh_token`).
- `POST /auth/refresh` - обновление пары JWT по `refresh_token`.
- `GET /auth/me` - профиль текущего пользователя (Bearer JWT).

### Projects (`/api/v1/projects`)
Все эндпоинты требуют Bearer JWT:
- `POST /projects` - создание проекта и генерация API-ключа (`fg_live_...`). Полный ключ возвращается только в этом ответе.
- `GET /projects` - список проектов текущего пользователя (`api_key` возвращается в маскированном виде).
- `POST /projects/{project_id}/rotate-key` - перевыпуск `api_key` с возвратом нового полного ключа.
- `DELETE /projects/{project_id}` - удаление проекта (каскадно удаляет связанные правила).

### Rules (`/api/v1/projects/{project_id}/rules`)
Все эндпоинты требуют Bearer JWT и проверяют владение проектом; при каждом изменении активные правила проекта синхронизируются в Redis (`fg:rules:{project_id}`):
- `POST /projects/{project_id}/rules` - создание правила (`path_pattern`, `method`, `action`: `rate_limit | block | allow`, `limit`, `window_seconds`, `priority`, `is_active`).
- `GET /projects/{project_id}/rules` - список правил проекта (сортировка по `priority`, `created_at`).
- `PUT /projects/{project_id}/rules/{rule_id}` - обновление правила и синхронизация кэша.
- `DELETE /projects/{project_id}/rules/{rule_id}` - удаление правила и синхронизация кэша.

### Inspection (`/api/v1/inspect`)
- `GET /inspect` - Fast Path проверка входящего запроса по заголовкам `X-FluxGuard-Key`, `X-Real-IP`, `X-Original-URI`, `X-Original-Method`. Возвращает `200` (`allow`), `403` (`block` / blacklist) или `429` (`rate_limit` с `Retry-After` и `X-RateLimit-Remaining`). Для интеграции с Nginx в `deploy/nginx.conf` настроена трансляция `429` через `error_page 500 = @fluxguard_auth_error`.

### Telemetry (`/api/v1/projects/{project_id}/telemetry`)
- `GET /projects/{project_id}/telemetry/stats` - агрегированная статистика запросов (всего, разрешено, заблокировано, rate-limited, средняя задержка, топ IP и путей).

### Incidents (`/api/v1/projects/{project_id}/incidents`)
- `GET /projects/{project_id}/incidents` - список инцидентов проекта.
- `GET /projects/{project_id}/incidents/{incident_id}` - детали инцидента.
- `PATCH /projects/{project_id}/incidents/{incident_id}/status` - обновление статуса инцидента.

---

## Схема данных и ключей Redis

### PostgreSQL
- `users`: `id (UUID PK)`, `fullname`, `email (UNIQUE, INDEX)`, `role`, `is_active`, `created_at`.
- `projects`: `id (UUID PK)`, `user_id (FK -> users.id ON DELETE CASCADE, INDEX)`, `name`, `api_key (UNIQUE, INDEX)`, `is_active`, `created_at`, `updated_at`.
- `rules`: `id (UUID PK)`, `project_id (FK -> projects.id ON DELETE CASCADE, INDEX)`, `path_pattern`, `method`, `action`, `limit`, `window_seconds`, `priority`, `is_active`, `created_at`, `updated_at`, составной индекс `(project_id, is_active, priority)`.

### Redis
- `otp:{email}` - 6-значный код подтверждения (TTL `300s`).
- `fg:rules:{project_id}` - JSON-массив активных правил проекта для Fast Path (TTL `3600s`, также кэшируется `[]` для защиты БД от cache penetration).
