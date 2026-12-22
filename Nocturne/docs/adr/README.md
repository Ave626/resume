# Индекс ADR

Список всех Architecture Decision Records проекта `Nocturne`. Формат и правила ведения описаны в [ADR-0000](0000-use-adr.md).

| Номер | Заголовок | Статус | Связи |
|-------|-----------|--------|-------|
| [0000](0000-use-adr.md) | Использование Architecture Decision Records (ADR) | `accepted`, 2026-11-14 | — |
| [0001](0001-multi-broker-architecture.md) | Мультиброкерная архитектура Nocturne | `accepted`, 2026-12-21 | — |
| [0002](0002-service-autonomy-and-shared-contracts.md) | Автономность микросервисов и состав папки `shared/` | `accepted`, 2026-12-21 | — |
| [0003](0003-rabbitmq-ack-policy-and-dlq.md) | Политика подтверждения `AckPolicy.REJECT_ON_ERROR` и явное объявление `DLX`/`DLQ` в `billing` | `accepted`, 2026-12-21 | — |
| [0004](0004-use-typing-protocol-for-ports.md) | Использование `typing.Protocol` вместо `abc.ABC` для портов слоя `application` | `accepted`, 2026-12-22 | связан с ADR-0005 |
| [0005](0005-faststream-di-cast-false-for-protocol.md) | Использование `cast=False` в `faststream.Depends` для `Protocol` и сервисных зависимостей | `accepted`, 2026-12-22 | дополняет ADR-0004 |
| [0006](0006-test-directory-structure.md) | Структура директории тестов по уровням (`unit` / `integration`) | `superseded`, 2026-12-22 | заменён на ADR-0007 |
| [0007](0007-service-local-test-structure.md) | Локальное размещение тестов внутри каждого микросервиса | `accepted`, 2026-12-22 | заменяет ADR-0006 |
