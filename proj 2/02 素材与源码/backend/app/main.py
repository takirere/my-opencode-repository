import json
import logging
import os
import time
import uuid

from fastapi import FastAPI
from fastapi import HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import settings
from app.core.error_codes import code_for_status

logger = logging.getLogger("eot.api")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)


def _log(event: dict) -> None:
    logger.info(json.dumps(event, ensure_ascii=False))


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Echoes of Time backend API",
        openapi_tags=[
            {"name": "health", "description": "Service status checks"},
            {"name": "auth", "description": "Authentication and current user"},
            {"name": "media", "description": "Memory assets operations"},
            {"name": "graph", "description": "Neo4j memory relations"},
            {"name": "dashboard", "description": "Cognitive dashboard stats"},
            {"name": "care-plan", "description": "Adaptive weekly prompt strategy"},
            {"name": "projector", "description": "AIGC projector task orchestration"},
            {"name": "mailbox", "description": "Conversation-based cognitive training"},
            {"name": "system", "description": "System and LLM runtime configuration"},
        ],
    )
    origins = settings.cors_origins
    allow_all = "*" in origins
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if allow_all else origins,
        allow_credentials=False if allow_all else True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.perf_counter()

        try:
            response = await call_next(request)
        except Exception:
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            _log(
                {
                    "level": "error",
                    "event": "request_error",
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "duration_ms": elapsed_ms,
                }
            )
            raise

        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-Id"] = request_id
        _log(
            {
                "level": "info",
                "event": "request_access",
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": elapsed_ms,
            }
        )
        return response

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        message = str(exc.detail) if exc.detail else "Request failed"
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "code": code_for_status(exc.status_code),
                "message": message,
                "request_id": request_id,
                "details": message,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        return JSONResponse(
            status_code=422,
            content={
                "code": code_for_status(422),
                "message": "Validation failed",
                "request_id": request_id,
                "details": str(exc.errors()),
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, _exc: Exception):
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        return JSONResponse(
            status_code=500,
            content={
                "code": code_for_status(500),
                "message": "Internal server error",
                "request_id": request_id,
                "details": None,
            },
        )

    os.makedirs(settings.generated_local_dir, exist_ok=True)
    os.makedirs(settings.media_local_dir, exist_ok=True)
    app.include_router(api_router, prefix=settings.api_prefix)
    app.mount("/generated", StaticFiles(directory=settings.generated_local_dir), name="generated")
    app.mount("/media-files", StaticFiles(directory=settings.media_local_dir), name="media-files")
    return app


app = create_app()
