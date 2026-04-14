import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApplicationError
from app.entrypoints.api.dependencies import get_db
from app.entrypoints.api.exceptions import (
    AppException,
    app_exception_handler,
    application_error_handler,
    integrity_error_handler,
    unexpected_exception_handler,
)
from app.entrypoints.api.router import api_router
from app.infrastructure.arango import close_arango, get_arango_db
from app.infrastructure.config import settings
from app.infrastructure.database import engine
from app.infrastructure.logging import setup_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    setup_logging(settings.LOG_LEVEL)
    logger.info("Starting %s v%s", settings.PROJECT_NAME, settings.VERSION)
    await get_arango_db()
    yield
    await engine.dispose()
    await close_arango()
    logger.info("Shutdown complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(ApplicationError, application_error_handler)
    app.add_exception_handler(IntegrityError, integrity_error_handler)
    app.add_exception_handler(Exception, unexpected_exception_handler)

    app.include_router(api_router, prefix=settings.API_V1_STR)

    @app.get("/health", tags=["Health"])
    async def health_check():
        return {"status": "ok", "version": settings.VERSION}

    @app.get("/ready", tags=["Health"])
    async def readiness_check(
        db: Annotated[AsyncSession, Depends(get_db)],
    ) -> dict[str, str]:
        try:
            await db.execute(text("SELECT 1"))
            graph_db = await get_arango_db()
            await graph_db.version()
        except Exception as exc:
            logger.warning(
                "Readiness check failed",
                exc_info=(type(exc), exc, exc.__traceback__),
            )
            raise AppException("Database is not ready", status_code=503) from exc

        return {
            "status": "ok",
            "postgres": "up",
            "arangodb": "up",
            "version": settings.VERSION,
        }

    return app


app = create_app()
