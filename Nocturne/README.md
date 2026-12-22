# Nocturne

Event-driven микросервисная система обработки заказов, кошельков, уведомлений, аналитики и трекинга доставки на базе **FastStream** и **FastAPI**.

Статус: **в разработке** (реализован базовый контур `RabbitMQ` + `DLX`/`DLQ` и доменный слой `billing`).

Документация архитектурных решений (ADR): [docs/adr/README.md](./docs/adr/README.md)

---

## Цели проекта

- Построить компактную, но полностью рабочую распределённую систему без имитации бизнес-логики:
  - реальный баланс кошельков, атомарные списания и защита от двойного списания;
  - реальный резерв товарных остатков;
  - реальные уведомления через SSE/WebSocket в браузер и SMTP (`Mailpit`);
  - реальный журнал событий и агрегаты аналитики в PostgreSQL;
  - реальный трекинг этапов доставки через MQTT.
- Осознанно применить разные модели доставки сообщений под свои задачи (вместо одного брокера «на всё»).

---

## Архитектура

```text
Browser UI / HTTP Client
        |
        +-- POST /api/v1/orders ----------> [gateway] (FastAPI + FastStream + Outbox)
        |                                       |
        |   1. RPC: проверка и резерв           |
        |      <---- NATS (Request-Reply) ----> +--> [pricing] (products, reservations)
        |                                       |
        |   2. Order + Outbox в одной           |
        |      транзакции PostgreSQL            |
        |                                       |
        |   3. Outbox Relay публикует           |
        |      +--> RabbitMQ (direct/topic) ----+--> [billing] (wallets, payments, processed_events, DLQ)
        |      |      +-- успех ----------------+--> PaymentSucceeded -+
        |      |      +-- отказ / сбой ---------+--> PaymentFailed ----+--> [gateway] статус заказа
        |      |                                |                      +--> [pricing] ReleaseStock (NATS JetStream)
        |      |                                |
        |      +--> Redis (Pub/Sub + Stream) ---+--> [notifier] -------+--> SSE в браузер
        |      |                                |                      +--> SMTP в Mailpit (:8025)
        |      |                                |
        |      +--> Kafka (key=order_id) -------+--> [analytics] (batch=True -> PostgreSQL)
        |                                       |
        +-- POST /tracking (или MQTT CLI) ------+--> Mosquitto (MQTT: orders/+/tracking)
                                                |        |
                                                |        v
                                                |   [telemetry] (валидация этапов доставки)
                                                |        |
                                                +--------+--> Kafka + Redis + [gateway] (DELIVERED)
```

---

## Роли брокеров и сервисов

| Сервис | Брокер / транспорт | Паттерн | Ответственность |
| --- | --- | --- | --- |
| `gateway` | FastAPI + FastStream | HTTP ingress, Outbox Relay | Приём заказов, RPC к `pricing`, сохранение `orders` + `outbox`, AsyncAPI (`/asyncapi`), веб-UI |
| `pricing` | **NATS + JetStream** | Request-Reply RPC + durable stream | Каталог, расчёт цены, атомарный резерв остатков и возврат резерва при отмене заказа |
| `billing` | **RabbitMQ** | Work queue + `DLX`/`DLQ` | Кошельки, списания, `AckPolicy.REJECT_ON_ERROR`, идемпотентность (`processed_events`), `SELECT ... FOR UPDATE` |
| `notifier` | **Redis** | Pub/Sub + Streams (consumer group) | Live-уведомления в браузер (SSE) и отправка реальных писем по SMTP в `Mailpit` |
| `analytics` | **Apache Kafka** | Partitioned log (`key=order_id`) + batch | Журнал всех доменных событий, батчевая запись и расчёт метрик в PostgreSQL |
| `telemetry` | **MQTT (Mosquitto)** | Wildcard topics (`orders/+/tracking`) | Валидация переходов статуса доставки (`picked_up -> in_transit -> delivered`) |

---

## Структура репозитория

Каждый сервис следует слоистой архитектуре (DDD / Hexagonal):
- `domain/` — сущности, value objects, инварианты и доменные исключения (без зависимостей от фреймворков и ORM).
- `application/` — сценарии использования (`use_cases`), исключения приложения и `Protocol`-порты (`interfaces.py`).
- `infrastructure/` — адаптеры БД (SQLAlchemy 2 async, UoW), брокеров, SMTP.
- `presentation/` — FastStream-подписчики (`@router.subscriber`, `AckPolicy`, `ExceptionMiddleware`, `Depends`) и FastAPI-роутеры.

```text
Nocturne/
├── docker-compose.yml          # локальная инфраструктура (postgres, rabbitmq; далее остальные брокеры)
├── pyproject.toml              # Poetry (Python >=3.12,<4.0), FastStream 0.7.x, FastAPI, SQLAlchemy 2
├── poetry.lock
├── docs/
│   └── adr/                    # Architecture Decision Records
├── shared/
│   └── contracts/              # Pydantic v2 конверт и контракты событий/команд между сервисами
│       ├── envelope.py         # EventEnvelope (event_id, correlation_id, occurred_at)
│       └── billing.py          # PaymentRequested, PaymentSucceeded, PaymentFailed
├── services/
│   ├── billing/                # [в работе] RabbitMQ + PostgreSQL
│   ├── pricing/                # [план] NATS + JetStream
│   ├── gateway/                # [план] FastAPI + Outbox + AsyncAPI + UI
│   ├── notifier/               # [план] Redis + Mailpit + SSE
│   ├── analytics/              # [план] Kafka batch
│   └── telemetry/              # [план] MQTT (Mosquitto)
└── tests/                      # [план] unit, Test*Broker, integration
```

Правила границ между сервисами зафиксированы в [ADR-0002](./docs/adr/0002-service-autonomy-and-shared-contracts.md).

---

## Стек

- **Язык и фреймворки:** Python 3.12+, FastStream 0.7.x (`rabbit`, `nats`, `redis`, `kafka`, `mqtt`, `cli`), FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`
- **БД и миграции:** PostgreSQL 16, SQLAlchemy 2 (async), `asyncpg`, `aiosqlite` (для быстрых тестов), Alembic
- **Брокеры и почта:** RabbitMQ 3.13 (Management), NATS JetStream, Redis 7, Apache Kafka (KRaft), Eclipse Mosquitto, Mailpit (`aiosmtplib`)
- **Наблюдаемость и качество:** `structlog`, `prometheus-client`, OpenTelemetry, `pytest`, `pytest-asyncio`, `httpx`, `ruff`, `mypy`
- **Управление зависимостями и окружением:** Poetry, Docker Compose

---

## Текущий прогресс

- [x] Инициализация проекта (Poetry, Python `>=3.12,<4.0`, зависимости FastStream со всеми драйверами)
- [x] `docker-compose.yml`: PostgreSQL 16 + RabbitMQ 3.13 Management (с `healthcheck` и именованными `volumes`)
- [x] `shared/contracts/`: `EventEnvelope`, `PaymentRequested` (`amount > 0`), `PaymentSucceeded`, `PaymentFailed`
- [x] `services/billing/main.py`: рабочий подписчик RabbitMQ (`billing.events` -> `billing.payment_requested`), `AckPolicy.REJECT_ON_ERROR`, `billing.dlx` + `billing.payment_requested.dlq`
- [x] `services/billing/domain/`: `DomainError`, `InvalidPaymentAmountError`, `InsufficientFundsError`, `InvalidWalletError`, сущность `Wallet` с `_validate()`, `can_charge()`, `charge()`
- [x] `services/billing/`: полностью готов — DDD-слои, БД `nocturne_billing` + Alembic, `ChargeWalletUseCase` + `TopUpWalletUseCase`, `billing.dlx` + обе `DLQ`, публикация `PaymentSucceeded` / `PaymentFailed` через `Context("broker")`, `ExceptionMiddleware`, 35 тестов (`unit` + `TestRabbitBroker`) — [подробнее](./services/billing/README.md)
- [ ] `services/pricing/` (NATS Request-Reply + JetStream)
- [ ] `services/gateway/` (FastAPI + Transactional Outbox + AsyncAPI + веб-UI)
- [ ] `services/notifier/` (Redis Pub/Sub + Streams + SSE + Mailpit SMTP)
- [ ] `services/analytics/` (Kafka batch consumer -> PostgreSQL)
- [ ] `services/telemetry/` (MQTT / Mosquitto трекинг доставки)
- [ ] Observability (Prometheus, Jaeger), тесты на `Test*Broker` и интеграционные тесты

---

## Локальный запуск (текущий этап)

### Требования
- Python 3.12+, Poetry 2+, Docker и Docker Compose v2.

### 1. Установка зависимостей
```bash
poetry install
```

### 2. Поднятие инфраструктуры
```bash
docker compose up -d
docker compose ps
```

Админка RabbitMQ: `http://localhost:15672` (по умолчанию `nocturne` / `nocturne`, переопределяется через `.env`).

### 3. Запуск сервиса `billing`
```bash
poetry run faststream run services.billing.main:app --reload
```

### Проверка `DLQ`
В RabbitMQ UI (`Exchanges` -> `billing.events` -> `Publish message`):
- `Routing key`: `payment.requested`
- `Payload` с `"amount": "-10"` -> Pydantic `ValidationError` -> `REJECT_ON_ERROR` -> сообщение попадает в `billing.payment_requested.dlq` с заголовком `x-death`.
