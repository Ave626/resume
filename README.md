# Portfolio / Backend Engineering Projects

Репозиторий с основными бэкенд-проектами на Python (FastAPI, Clean Architecture / DDD, PostgreSQL, Redis, RabbitMQ).

---

## Проекты

### 1. [FluxGuard](./FluxGuard/README.md) *(в разработке)*
Распределённый B2B WAF, Anti-Bot и Dynamic Rate Limiter в модели Forward-Auth / Sidecar (`Nginx auth_request` -> `FluxGuard`).

- **Архитектура:** Dual-Path (`Fast Path <10ms` через Redis + Lua-скрипт GCRA, `Slow Path` через RabbitMQ / Taskiq + PostgreSQL) + Vertical Slice / Clean Architecture.
- **Стек:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 (async) + `asyncpg`, Alembic, Redis 7, RabbitMQ (`aio-pika`, Taskiq), Resend API, Poetry.
- **Реализовано:**
  - `auth` — passwordless OTP (Redis + Resend), JWT (access/refresh), `/auth/me`.
  - `projects` — управление проектами клиентов, генерация/ротация/маскировка API-ключей (`fg_live_...`).
  - `rule` — правила фильтрации и rate-limit (`rate_limit`, `block`, `allow`) с синхронизацией в Redis.
- **В работе / запланировано:** `inspection` (Fast Path + GCRA Lua), `telemetry` (`aio-pika` batch consumer), `incidents` (авто-бан IP), Prometheus `/metrics`, Docker/Compose.

---

### 2. [Education Platform API](./education_platform/README.md)
Бэкенд-сервис платформы онлайн-обучения на FastAPI с разделением на 4 слоя (Clean Architecture + DDD).

- **Архитектура:** изолированный `domain`, `application` (Use Cases, порты), `infrastructure` (SQLAlchemy async, Redis, S3), `presentation` (FastAPI, Pydantic v2).
- **Стек:** Python, FastAPI, SQLAlchemy 2 (async), Alembic, Redis, `aioboto3` (S3/MinIO), JWT, `pwdlib` (bcrypt), Docker Compose, pytest.
- **Функциональность:** иерархия курсов (курсы, лекции, тесты, задачи на код), прогресс студентов, изолированный воркер проверки кода через Redis-очередь, многоуровневое кэширование с точечной инвалидацией, хранение медиа в S3, полиморфные комментарии и аналитика.

---

## Инженерный фокус
- Асинхронный I/O-стек (`asyncpg`, `redis.asyncio`, `aio-pika`, `aioboto3`, `httpx`).
- Явное разделение слоёв: доменная логика и инварианты изолированы от ORM и фреймворков.
- Паттерны: Repository, Unit of Work, Dependency Injection, Forward-Auth, Rate Limiting (GCRA), Cache-Aside / Write-Through, Background Workers.
