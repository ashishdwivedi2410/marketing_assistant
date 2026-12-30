"""The FastAPI app. Run it with:  uvicorn app.main:app --reload"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import api_router
from app.core.config import Settings, get_settings
from app.core.logging import setup_logging
from app.integrations.base import IntegrationError, NotConfigured, NotImplementedYet
from app.integrations.registry import UnknownIntegration
from app.llm.base import ProviderError
from app.llm.registry import UnknownProvider
from app.llm.router import AllProvidersFailed
from app.services.container import build_services
from app.services.pipeline_service import InvalidInput, JobNotFound, PipelineError
from app.services.settings_service import SettingsError

# Service errors -> HTTP status codes, so routes stay short.
ERROR_STATUS: list[tuple[type[Exception], int]] = [
    (JobNotFound, 404),
    (InvalidInput, 400),
    (UnknownIntegration, 404),
    (UnknownProvider, 404),
    (NotImplementedYet, 501),
    (NotConfigured, 400),
    (IntegrationError, 400),
    (SettingsError, 400),
    (PipelineError, 409),
    (AllProvidersFailed, 502),
    (ProviderError, 502),
]


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging(settings.log_level)
    if settings.is_production and (settings.jwt_secret == Settings.model_fields["jwt_secret"].default or len(settings.jwt_secret) < 32):
        raise RuntimeError("Set a JWT_SECRET of at least 32 characters in production")

    services = build_services(settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        await services.store.close()
        await services.cache.close()

    app = FastAPI(title="marketing-driver backend", version="0.1.0", lifespan=lifespan)
    app.state.services = services

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    for error_type, code in ERROR_STATUS:
        def handler(_: Request, exc: Exception, code: int = code) -> JSONResponse:
            message = exc.args[0] if exc.args else str(exc)
            return JSONResponse(status_code=code, content={"detail": str(message)})

        app.add_exception_handler(error_type, handler)

    app.include_router(api_router, prefix=settings.api_prefix)

    @app.get("/health", tags=["health"])
    async def health() -> dict:
        services = app.state.services
        return {
            "status": "ok",
            "store": settings.store_backend,
            "queue": "redis" if settings.queue_enabled else "in-process",
            "cache": services.cache.kind,
            "providers_ready": [p["name"] for p in services.providers.catalog() if p["configured"]],
        }

    return app


app = create_app()
