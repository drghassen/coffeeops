import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from coffeeops.api.dashboard import router as dashboard_router
from coffeeops.api.errors import validation_error
from coffeeops.api.incidents import router as incidents_router
from coffeeops.api.logs import router as logs_router
from coffeeops.api.security import require_operator
from coffeeops.config import Settings
from coffeeops.repositories.incidents import IncidentRepository


def create_app(
    settings: Settings | None = None,
    loki_transport: httpx.BaseTransport | None = None,
) -> FastAPI:
    """Create an isolated CoffeeOps application."""

    config = settings if settings is not None else Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.repository = await run_in_threadpool(
            IncidentRepository,
            config.db_path,
        )

        with httpx.Client(
            base_url=str(config.loki_url),
            trust_env=False,
            timeout=5.0,
            transport=loki_transport,
        ) as client:
            app.state.loki_client = client

            yield

    app = FastAPI(
        title="CoffeeOps API",
        description="Explainable incident intelligence platform",
        version="0.1.0",
        lifespan=lifespan,
        redoc_url=None,
    )

    @app.get("/health", tags=["Health"])
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "service": "coffeeops-api",
        }

    @app.get(
        "/ready",
        tags=["Health"],
        responses={503: {"description": "Dependency unavailable"}},
    )
    def readiness(
        request: Request,
        response: Response,
    ) -> dict[str, str]:
        repository = request.app.state.repository
        client = request.app.state.loki_client

        database_status = "ok"
        loki_status = "ok"

        try:
            repository.list_incidents(limit=1)
        except (sqlite3.Error, ValueError):
            database_status = "unavailable"

        try:
            result = client.get("/ready", timeout=3.0)
            result.raise_for_status()
        except httpx.HTTPError:
            loki_status = "unavailable"

        ready = database_status == "ok" and loki_status == "ok"

        if not ready:
            response.status_code = 503

        return {
            "status": "ready" if ready else "not_ready",
            "database": database_status,
            "loki": loki_status,
        }

    app.state.settings = config

    app.add_exception_handler(RequestValidationError, validation_error)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1:5174",
            "http://localhost:5174",
        ],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Authorization", "Content-Type"],
    )

    app.include_router(
        incidents_router,
        dependencies=[Depends(require_operator)],
        responses={401: {"description": "Unauthorized"}},
    )
    app.include_router(
        dashboard_router,
        dependencies=[Depends(require_operator)],
        responses={401: {"description": "Unauthorized"}},
    )

    app.include_router(
        logs_router,
        dependencies=[Depends(require_operator)],
        responses={401: {"description": "Unauthorized"}},
    )

    return app
