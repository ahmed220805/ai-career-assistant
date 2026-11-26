from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import ats, auth, career, dashboard, enhancement, interview, resumes, users
from app.core.config import settings
from app.core.errors import (
    AppError, app_error_handler, http_error_handler, sqlalchemy_error_handler,
    unhandled_error_handler, validation_error_handler,
)
from app.core.rate_limit import RateLimitMiddleware
from app.database.init_db import init_database

logging.basicConfig(level=logging.INFO if settings.debug else logging.WARNING)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Career Assistant & ATS Resume Analyzer",
    version="1.0.0",
    description="Production-quality API for resume parsing, ATS analysis, career recommendations, "
                "resume enhancement and interview preparation.",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)
app.add_middleware(RateLimitMiddleware)

app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(StarletteHTTPException, http_error_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)
app.add_exception_handler(SQLAlchemyError, sqlalchemy_error_handler)
app.add_exception_handler(Exception, unhandled_error_handler)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-XSS-Protection", "0")
    return response


@app.on_event("startup")
def on_startup() -> None:
    ok = init_database()
    if not ok:
        logger.warning("Database is unavailable. API will start but database endpoints will fail until it is configured.")


@app.get("/health", tags=["System"])
def health() -> dict:
    return {"status": "ok", "app": settings.app_name, "environment": settings.environment}


prefix = settings.api_v1_prefix
app.include_router(auth.router, prefix=prefix)
app.include_router(users.router, prefix=prefix)
app.include_router(resumes.router, prefix=prefix)
app.include_router(ats.router, prefix=prefix)
app.include_router(career.router, prefix=prefix)
app.include_router(enhancement.router, prefix=prefix)
app.include_router(interview.router, prefix=prefix)
app.include_router(dashboard.router, prefix=prefix)
