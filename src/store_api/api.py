import asyncio
import logging
from importlib.metadata import version

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from online_store.config import get_settings, setup_logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from domain_app.models import InsufficientStock
from .routes import router
from fastapi_offline import FastAPIOffline

from store_db.database import engine_for, sessions


def create_app(path: Path | None = None, base_url: str | None = None) -> FastAPI:
    settings = get_settings()
    setup_logging(settings)
    log = logging.getLogger("online_store.api")
    address = base_url or f"http://127.0.0.1:{settings.app_port}"

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = engine_for(path or settings.path)
        log.info("Запуск магазину в режимі %s", settings.app_env)
        app.state.factory = sessions(engine)
        try:
            async with httpx.AsyncClient(base_url=address, trust_env=False) as client:
                app.state.client = client
                app.state.gate = asyncio.Semaphore(3)
                yield
        finally:
            engine.dispose()

    app = FastAPIOffline(
        title="Інтернет-магазин",
        version=version("online-store"),
        description="Каталог товарів та облік запасів",
        lifespan=lifespan,
    )

    @app.exception_handler(LookupError)
    async def missing(request: Request, exc: LookupError) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=404)

    @app.exception_handler(InsufficientStock)
    async def shortage(request: Request, exc: InsufficientStock) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=409)

    @app.get("/health", tags=["Стан"], summary="Перевірити готовність бази")
    def health(request: Request) -> JSONResponse:
        try:
            with request.app.state.factory() as session:
                session.execute(
                    text(
                        "SELECT p.description FROM products p "
                        "JOIN categories c ON c.id=p.category_id LIMIT 1"
                    )
                )
        except SQLAlchemyError:
            log.error("Схема магазину недоступна")
            return JSONResponse({"status": "unavailable"}, status_code=503)
        return JSONResponse({"status": "ok", "environment": settings.app_env})

    app.include_router(router)
    return app


app = create_app()
