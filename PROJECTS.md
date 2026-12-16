# Проекты

Репозиторий с основными бэкенд-проектами на Python (FastAPI, Clean Architecture / DDD, PostgreSQL, Redis, RabbitMQ).

Резюме: [README.md](./README.md)

---

## 1. [FluxGuard](./FluxGuard/README.md)
Распределённый B2B WAF, Anti-Bot и Dynamic Rate Limiter в модели Forward-Auth / Sidecar (`Nginx auth_request` -> `FluxGuard` -> upstream-сервис).

- **Архитектура:** Dual-Path (`Fast Path` через Redis + Lua-скрипт GCRA без обращений к БД, `Slow Path` через RabbitMQ / Taskiq + PostgreSQL) + Vertical Slice / Clean Architecture.
- **Стек:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 (async) + `asyncpg`, Alembic, Redis 7, RabbitMQ (`aio-pika`, Taskiq), Resend API, Nginx (`auth_request`), Poetry, pytest.
- **Реализовано:**
  - `auth` - passwordless OTP (Redis + Resend), JWT (access/refresh), `/auth/me`.
  - `projects` - управление проектами клиентов, генерация/ротация/маскировка API-ключей (`fg_live_...`).
  - `rule` - правила фильтрации и rate-limit (`rate_limit`, `block`, `allow`) с синхронизацией в Redis.
  - `inspection` - Fast Path эндпоинт `GET /api/v1/inspect` с GCRA Lua-скриптом и публикацией телеметрии в RabbitMQ.
  - `telemetry` - батчевый консьюмер `TelemetryBatchConsumer` (RabbitMQ -> PostgreSQL) и агрегированная статистика (`/telemetry/stats`).
  - `incidents` - детекция аномалий, управление статусами инцидентов (`/incidents`) и авто-бан IP в Redis Blacklist.
  - `deploy/nginx.conf` - конфигурация Nginx `auth_request` с корректным возвратом `429 Too Many Requests` (`Retry-After`, `X-RateLimit-Remaining`), проверенная в связке с `Education Platform API`.

---

## 2. [Education Platform API](./education_platform/README.md)
Бэкенд-сервис платформы онлайн-обучения на FastAPI с разделением на 4 слоя (Clean Architecture + DDD).

- **Архитектура:** изолированный `domain`, `application` (Use Cases, порты), `infrastructure` (SQLAlchemy async, Redis, S3), `presentation` (FastAPI, Pydantic v2).
- **Стек:** Python 3.12, FastAPI, SQLAlchemy 2 (async), Alembic, Redis, `aioboto3` (S3/MinIO), JWT, `pwdlib` (bcrypt), Docker / Docker Compose, pytest.
- **Функциональность:** иерархия курсов (курсы, лекции, тесты, задачи на код), прогресс студентов, изолированный воркер проверки кода через Redis-очередь и Docker-раннер, многоуровневое кэширование с точечной инвалидацией, хранение медиа в S3, полиморфные комментарии и аналитика для авторов.

---

## Инженерный фокус
- Асинхронный I/O-стек (`asyncpg`, `redis.asyncio`, `aio-pika`, `aioboto3`, `httpx`).
- Явное разделение слоёв: доменная логика и инварианты изолированы от ORM и фреймворков.
- Паттерны: Repository, Unit of Work, Dependency Injection, Forward-Auth, Rate Limiting (GCRA), Cache-Aside / Write-Through, Background Workers.
