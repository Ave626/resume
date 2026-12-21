from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.core.infrastructure.broker.taskiq import broker
from app.core.infrastructure.broker.rabbitmq import rabbitmq_client
from app.core.infrastructure.redis.client import redis_client,close_redis
from app.core.infrastructure.database.database import engine
from app.core.presentation.api.handlers.errors import register_exception
from collections.abc import AsyncIterator
from app.features.auth.presentation.router import router as auth_router
from app.features.incidents.presentation.router import router as incidents_router
from app.features.inspection.presentation.router import router as inspection_router
from app.features.projects.presentation.router import router as projects_router
from app.features.rule.presentation.router import router as rules_router
from app.features.telemetry.presentation.router import router as telemetry_router


@asynccontextmanager
async def lifespan(app : FastAPI) -> AsyncIterator[None]:
    if not broker.is_worker_process:
        await broker.startup()
        await rabbitmq_client.connect()
    await redis_client.ping()
    yield
    await close_redis()
    await engine.dispose()
    if not broker.is_worker_process:
        await rabbitmq_client.close()
        await broker.shutdown()

app = FastAPI(lifespan=lifespan)
register_exception(app)
app.include_router(auth_router, prefix="/api/v1",tags=["auth"])
app.include_router(projects_router, prefix="/api/v1", tags=["projects"])
app.include_router(rules_router, prefix="/api/v1", tags=["rules"])
app.include_router(telemetry_router, prefix="/api/v1", tags=["telemetry"])
app.include_router(incidents_router, prefix="/api/v1", tags=["incidents"])
app.include_router(inspection_router, prefix="/api/v1", tags=["inspection"])

@app.get("/health")
async def root() -> dict:
    return {"status": "ok"}