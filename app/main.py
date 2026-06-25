from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import settings
from app.tasks import app_scheduler


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    app_scheduler.start()
    try:
        yield
    finally:
        app_scheduler.shutdown()


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    @app.get("/health", tags=["health"])
    def global_health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/scheduler", tags=["health"])
    def scheduler_health() -> dict[str, object]:
        return app_scheduler.status()

    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
