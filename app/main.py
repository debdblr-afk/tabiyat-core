"""FastAPI application entry point.

    uvicorn app.main:app --host 0.0.0.0 --port 8080
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.auth import require_api_key
from app.config import get_settings
from app.db import engine
from app.errors import ApiError
from app.routes import router
from app.schemas import HealthResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("tabiyat")
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.stub_mode:
        logger.info("stub_mode=true; use the standalone stub app for fake fixtures")
    if settings.auto_migrate:
        try:
            from app.migrate import apply_migrations

            applied = await run_in_threadpool(apply_migrations, seed=settings.auto_seed)
            logger.info("auto_migrate applied=%s", applied)
        except Exception as exc:  # noqa: BLE001
            logger.error("auto_migrate_failed error=%s", type(exc).__name__)
    if settings.model_configured:
        logger.info(
            "model_configured base_url=%s model=%s",
            settings.nebius_base_url,
            settings.nebius_model,
        )
    else:
        logger.warning("model_not_configured using_keyword_fallback=true")
    yield


app = FastAPI(
    title="Tabiyat core",
    version=settings.app_version,
    description="Symptom routing, explainable clinic search, consented booking requests.",
    lifespan=lifespan,
)

if settings.allowed_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Content-Type", "X-Api-Key"],
    )

app.include_router(router, dependencies=[Depends(require_api_key)])


@app.exception_handler(ApiError)
@app.exception_handler(StarletteHTTPException)
async def http_error_handler(_: Request, exc: StarletteHTTPException):
    detail = exc.detail
    if isinstance(detail, dict) and "error" in detail:
        return JSONResponse(status_code=exc.status_code, content=detail)
    codes = {
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        409: "CONFLICT",
        422: "VALIDATION_ERROR",
    }
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": codes.get(exc.status_code, "HTTP_ERROR"),
                "message": str(detail) if detail else "Request failed.",
            }
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError):
    errors = exc.errors()
    first = errors[0] if errors else {}
    loc = ".".join(str(part) for part in first.get("loc", []) if part != "body")
    message = first.get("msg", "Invalid request.")
    if loc:
        message = f"{loc}: {message}"
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "VALIDATION_ERROR", "message": message}},
    )


@app.exception_handler(SQLAlchemyError)
async def db_error_handler(_: Request, exc: SQLAlchemyError):
    logger.error("database_error error=%s", type(exc).__name__)
    return JSONResponse(
        status_code=503,
        content={
            "error": {
                "code": "DATABASE_UNAVAILABLE",
                "message": "The database is unavailable. Try again in a moment.",
            }
        },
    )


@app.get("/healthz", response_model=HealthResponse)
def healthz():
    db_status = "down"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_status = "up"
    except Exception:  # noqa: BLE001
        db_status = "down"
    if settings.stub_mode:
        model_status = "stub"
    elif settings.model_configured:
        model_status = "up"
    else:
        model_status = "fallback"
    payload = HealthResponse(ok=db_status == "up", db=db_status, model=model_status)
    if db_status != "up":
        return JSONResponse(status_code=503, content=payload.model_dump())
    return payload
