# ADR-0005: Использование `cast=False` в `faststream.Depends` для `Protocol` и сервисных зависимостей

## Статус

`accepted`, 2026-12-22

## Контекст и постановка проблемы

В `services/billing` порты объявлены через `typing.Protocol` (см. [ADR-0004](0004-use-typing-protocol-for-ports.md)). При внедрении `UnitOfWork` и `ChargeWalletUseCase` через `faststream.Depends(...)` приложение упало при старте:

```text
SchemaError: Error building "model" validator:
  SchemaError: Error building "model-fields" validator:
  SchemaError: Field "uow":
  SchemaError: Error building "is-instance" validator:
  SchemaError: 'cls' must be valid as the first argument to 'isinstance'
```

Причина: DI-движок FastStream (`fast_depends`) по умолчанию строит Pydantic-валидатор для **каждого** внедряемого аргумента (`cast=True`). `typing.Protocol` без `@runtime_checkable` нельзя передавать в `isinstance()`, поэтому сборка схемы падает.

## Рассматриваемые варианты

1. **Добавить `@runtime_checkable` на все `Protocol`:**
   - Убирает ошибку `isinstance()`, но добавляет runtime-проверки на каждый вызов и не решает проблему для других внутренних Python-классов, которые Pydantic тоже не должен валидировать.
2. **Откатиться с `Protocol` на `abc.ABC`:**
   - Противоречит [ADR-0004](0004-use-typing-protocol-for-ports.md) и возвращает лишнюю связность между `infrastructure/` и `application/`.
3. **Указывать `Depends(..., cast=False)` для DI-зависимостей:**
   - Отключает Pydantic-валидацию только для внутренних объектов (репозитории, `UnitOfWork`, `use_cases`).
   - Валидация входящих сообщений (`PaymentRequested` и других контрактов) остаётся полностью включённой.

## Решение

Для всех DI-зависимостей в `faststream.Depends(...)`, возвращающих `Protocol`, `UnitOfWork`, репозитории или `use_cases`, явно передавать **`cast=False`**:

```python
uow: UnitOfWork = Depends(get_uow, cast=False)
use_case: ChargeWalletUseCase = Depends(get_charge_wallet_use_case, cast=False)
```

Не добавлять `@runtime_checkable` на `Protocol` ради обхода поведения `fast_depends`.

## Последствия

### Положительные

* Сохраняется решение [ADR-0004](0004-use-typing-protocol-for-ports.md) (`typing.Protocol` без `@runtime_checkable`).
* Нет лишних runtime-проверок Pydantic при создании `UnitOfWork` и `use_cases` на каждое входящее сообщение.
* Полная валидация входящих payload контрактов (`shared/contracts/`) сохраняется без изменений.

### Отрицательные

* Нужно не забывать указывать `cast=False` в новых `Depends(...)` для внутренних сервисных классов (при пропуске приложение сразу падает при старте, поэтому ошибка не проходит незаметно).
