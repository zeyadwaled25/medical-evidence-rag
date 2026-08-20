"""
FastAPI Application Entrypoint for medical-evidence-rag.
"""

from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from api.dependencies import init_services
from api.errors import (
    ApiException,
    api_exception_handler,
    http_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from api.routes import router
from src.config.settings import get_settings

logger = logging.getLogger("api")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """
    Application lifespan context.
    Executes one-time warm initialization of retrieval and generation singletons on startup.
    """
    settings = get_settings()
    logger.info("FastAPI Application starting up...")
    init_services(settings)
    yield
    logger.info("FastAPI Application shutting down...")


def create_app() -> FastAPI:
    """Application factory for medical-evidence-rag API."""
    settings = get_settings()

    app = FastAPI(
        title="Medical Evidence RAG API",
        description=(
            "Evidence-grounded clinical decision support API for adult primary hypertension guidelines "
            "(NICE NG136 & WHO) with multi-stage safety guardrails and backend citation verification."
        ),
        version=settings.project.version,
        lifespan=lifespan,
    )

    # 1. Request ID Middleware
    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = req_id
        t0 = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        final_req_id = getattr(request.state, "request_id", req_id)
        response.headers["X-Request-ID"] = final_req_id
        response.headers["X-Response-Time-MS"] = f"{elapsed_ms:.2f}"
        return response

    # 2. CORS Middleware
    allowed_origins = [
        settings.api.frontend_origin,
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    # Deduplicate while preserving order
    unique_origins = list(dict.fromkeys(allowed_origins))

    app.add_middleware(
        CORSMiddleware,
        allow_origins=unique_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Response-Time-MS"],
    )

    # 3. Exception Handlers
    app.add_exception_handler(ApiException, api_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

    # 4. Include Routers
    app.include_router(router)

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    cfg = get_settings()
    uvicorn.run(
        "api.main:app",
        host=cfg.api.host,
        port=cfg.api.port,
        reload=False,
        log_level=cfg.api.log_level.lower(),
    )
