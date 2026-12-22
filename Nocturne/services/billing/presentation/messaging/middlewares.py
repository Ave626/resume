from faststream import ExceptionMiddleware, Logger

from services.billing.application.exceptions import DuplicateEventError

exc_middleware = ExceptionMiddleware()


@exc_middleware.add_handler(DuplicateEventError)
async def handle_duplicate_event(exc: DuplicateEventError, logger: Logger) -> None:
    logger.warning("Duplicate event skipped: %s", exc)