# ADR-0003: Политика подтверждения `AckPolicy.REJECT_ON_ERROR` и явное объявление `DLX`/`DLQ` в `billing`

## Статус

`accepted`, 2026-12-21

## Контекст и постановка проблемы

Сервис `billing` обрабатывает команды `PaymentRequested` из очереди `billing.payment_requested` в RabbitMQ. При проверке с некорректным payload (`"amount": "-10"`) Pydantic выбросил `ValidationError` до вызова обработчика. Без настроенного `DLX`/`DLQ` сообщение отклонялось и бесследно удалялось из очереди.

При этом RabbitMQ не создаёт `DLX` и `DLQ` автоматически по строкам из `arguments` (`x-dead-letter-exchange`, `x-dead-letter-routing-key`), а вешать `@broker.subscriber` на `DLQ` нельзя, иначе отклонённые сообщения будут сразу вычитываться вместо накопления для разбора.

## Рассматриваемые варианты

1. **`AckPolicy.ACK_FIRST` / `AckPolicy.ACK`:** исключает зацикливание, но теряет сообщения при ошибках и сбоях процесса.
2. **`AckPolicy.NACK_ON_ERROR` (`requeue=True`):** возвращает сообщение в очередь. На контрактной ошибке (`amount: -10`) вызывает бесконечный цикл (poison message).
3. **`AckPolicy.REJECT_ON_ERROR` + `DLX`/`DLQ`:** невалидное сообщение отклоняется с `requeue=False`, RabbitMQ пересылает его в `billing.dlx` → `billing.payment_requested.dlq` и добавляет заголовок `x-death`.

## Решение

* Для `billing.payment_requested` явно использовать `ack_policy=AckPolicy.REJECT_ON_ERROR`.
* Объявить отдельную пару `billing.dlx` (`DIRECT`, `durable=True`) и `billing.payment_requested.dlq` (`routing_key="payment.requested.dlq"`, `durable=True`).
* Привязать их явно в `@app.after_startup` (`declare_exchange`, `declare_queue`, `bind`) без регистрации подписчика на `DLQ`.
* Бизнес-отказы (`InsufficientFundsError`, `WalletNotFoundError`) и дубликаты (`DuplicateEventError`) обрабатывать отдельно на уровне `ExceptionMiddleware` (публикация `PaymentFailed` / пропуск с `ACK`), чтобы они не попадали в `DLQ`.

## Последствия

### Положительные

* Битые сообщения не теряются и не блокируют рабочую очередь бесконечным retry.
* В `billing.payment_requested.dlq` сохраняются исходный payload и диагностический заголовок `x-death`.
* Очередь и обменник объявлены с `durable=True` и переживают перезапуск RabbitMQ.

### Отрицательные

* Изменение `arguments` у уже существующей очереди в RabbitMQ невозможно без её удаления (риск `PRECONDITION_FAILED`).
* Необходимо следить за наполнением `DLQ` и разбирать/переотправлять сообщения после исправления причины.
