# ADR-0006: Структура директории тестов по уровням (`unit` / `integration`)

## Статус

`superseded`, 2026-12-22

## Контекст и постановка проблемы

В `Nocturne` несколько автономных сервисов (`billing`, `pricing`, `gateway`, `notifier`, `analytics`, `telemetry`) и разные виды проверок:

* чистая бизнес-логика (`domain`, `application`) без брокеров и БД;
* FastStream-хендлеры, DI и middleware (in-memory через `Test*Broker`);
* HTTP-эндпоинты (`FastAPI`);
* слой данных (`SQLAlchemy`, транзакции, `SELECT ... FOR UPDATE`, `ON CONFLICT`);
* сквозные сценарии между сервисами.

Нужна единая структура каталога `tests/`, чтобы тесты были предсказуемы по расположению, скорости запуска и зависимостям.

## Рассматриваемые варианты

1. **Группировка только по сервисам (`tests/<service>/test_*.py`):** просто для 1–2 сервисов, но смешивает быстрые unit-тесты с интеграционными тестами БД и брокеров, усложняет выборочный запуск.
2. **Группировка по уровням тестирования (`unit/` и `integration/`) с подкаталогами по слоям:** позволяет запускать `pytest tests/unit` мгновенно без инфраструктуры и чётко отделяет контракты/БД/API/e2e.

## Решение

Использовать единую двухуровневую структуру в корне `tests/`:

```text
tests/
├── unit/
│   ├── domain/
│   └── application/
└── integration/
    ├── brokers/
    ├── api/
    ├── database/
    └── e2e/
```

Правила:

* **`tests/unit/domain/`** — тесты сущностей, инвариантов и доменных исключений. Никаких брокеров, БД и I/O.
* **`tests/unit/application/`** — тесты `use_cases` с фейковыми реализациями `Protocol`-портов (`FakeUnitOfWork`, фейковые репозитории).
* **`tests/integration/brokers/`** — тесты FastStream-роутеров, валидации контрактов, DI и `ExceptionMiddleware` (in-memory через `TestRabbitBroker`, `TestNatsBroker`, `TestRedisBroker`, `TestKafkaBroker`, а также с маркером `integration` для `with_real=True`).
* **`tests/integration/api/`** — тесты HTTP-ручек FastAPI (`gateway`, `notifier`).
* **`tests/integration/database/`** — тесты репозиториев, миграций, `SELECT ... FOR UPDATE` и идемпотентности (`processed_events`).
* **`tests/integration/e2e/`** — сквозные сценарии обработки заказа через все сервисы.
* Для разделения по сервисам использовать именование файлов с префиксом/суффиксом сервиса (например, `test_billing_wallet.py`, `test_billing_handlers.py`) либо подпапки `<service>/` внутри соответствующего слоя при росте числа тестов.

## Последствия

### Положительные

* Чёткое разделение быстрых unit-тестов и медленных тестов с инфраструктурой.
* Удобный выборочный запуск (`pytest tests/unit`, `pytest tests/integration/brokers`, `pytest tests/integration/e2e`).
* Единообразная навигация по тестам при росте числа сервисов.

### Отрицательные

* Для одного сервиса тесты разнесены по нескольким подпапкам (`unit/domain`, `unit/application`, `integration/brokers`, `integration/database`).
