# billing

Асинхронный FastStream-воркер обработки платежей и балансов кошельков через **RabbitMQ** и **PostgreSQL**.

Общая архитектура проекта: [../../README.md](../../README.md) | ADR: [../../docs/adr/README.md](../../docs/adr/README.md)

---

## Ответственность

- Приём команд `PaymentRequested` и `WalletTopUpRequested` из RabbitMQ.
- Создание и пополнение кошельков (`TopUpWalletUseCase`).
- Идемпотентное списание средств с кошелька в одной транзакции PostgreSQL (`processed_events` + `SELECT ... FOR UPDATE` + `payments`).
- Публикация результата (`PaymentSucceeded` / `PaymentFailed`) с сохранением `correlation_id` строго после `commit()`.
- Централизованный перехват `DuplicateEventError` через `ExceptionMiddleware` (возвращает `ACK`) и отправка некорректных сообщений в `DLQ` (`AckPolicy.REJECT_ON_ERROR`).

---

## Контракты RabbitMQ

| Направление | Exchange | Тип | Routing key | Queue | Схема |
| --- | --- | --- | --- | --- | --- |
| Входящее | `billing.events` | `direct` | `payment.requested` | `billing.payment_requested` | `PaymentRequested` |
| Dead Letter | `billing.dlx` | `direct` | `payment.requested.dlq` | `billing.payment_requested.dlq` | исходный payload + `x-death` |
| Входящее | `billing.events` | `direct` | `wallet.top_up` | `billing.wallet_top_up` | `WalletTopUpRequested` |
| Dead Letter | `billing.dlx` | `direct` | `wallet.top_up.dlq` | `billing.wallet_top_up.dlq` | исходный payload + `x-death` |
| Исходящее | `billing.events` | `direct` | `payment.succeeded` | — (слушает `gateway`) | `PaymentSucceeded` |
| Исходящее | `billing.events` | `direct` | `payment.failed` | — (слушает `gateway`) | `PaymentFailed` |

Решения зафиксированы в [ADR-0003](../../docs/adr/0003-rabbitmq-ack-policy-and-dlq.md) и [ADR-0005](../../docs/adr/0005-faststream-di-cast-false-for-protocol.md).

---

## База данных (`nocturne_billing`)

Отдельная БД на том же инстансе PostgreSQL (`localhost:5433`), миграции Alembic в `services/billing/alembic/`.

Таблицы:
- `wallets` — `user_id (PK)`, `balance (Numeric(12, 2))`, `currency (String(3))`
- `payments` — `id (PK)`, `order_id (index)`, `user_id (index)`, `amount`, `currency`, `status`, `reason`, `created_at`
- `processed_events` — `event_id (PK)`, `processed_at` (идемпотентность через `INSERT ... ON CONFLICT DO NOTHING RETURNING`)

---

## Запуск

Из корня `Nocturne/`:

```bash
# 1. Поднять Postgres и RabbitMQ
docker compose up -d

# 2. Создать БД (один раз)
docker compose exec postgres createdb -U nocturne nocturne_billing

# 3. Применить миграции
alembic -c services/billing/alembic.ini upgrade head

# 4. Запустить воркер
faststream run services.billing.main:app --reload

# 5. Запустить тесты (unit + TestRabbitBroker, без Docker)
python -m pytest services/billing/tests -v
```

---

## Статус

- [x] DDD-слои (`domain`, `application`, `infrastructure/db`, `presentation/messaging`)
- [x] Миграция Alembic и отдельная БД `nocturne_billing`
- [x] `AckPolicy.REJECT_ON_ERROR`, `billing.dlx` + `billing.payment_requested.dlq` + `billing.wallet_top_up.dlq`
- [x] Идемпотентность (`processed_events`) и защита от гонок (`SELECT ... FOR UPDATE`)
- [x] Публикация `PaymentSucceeded` / `PaymentFailed` через `Context("broker")`
- [x] `TopUpWalletUseCase` (создание и пополнение кошельков через RabbitMQ)
- [x] `ExceptionMiddleware` (перехват `DuplicateEventError` → `ACK`)
- [x] Unit-тесты (`domain`, `application`) и тесты через `TestRabbitBroker` (35 passed)
