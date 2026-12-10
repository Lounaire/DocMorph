import logging
import uuid

import weasyprint
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.config import (
    MAX_MARKDOWN_BYTES,
    RATE_LIMIT_CONVERT,
    RATE_LIMIT_PREVIEW,
    STATIC_DIR,
)
from app.rate_limit import RateLimiter
from app.routers import api, pages

logger = logging.getLogger(__name__)


def error_response(request, status, code, message, details=None):
    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": request.state.request_id,
                "details": details,
            }
        },
    )


def create_app():
    app = FastAPI()
    limiter = RateLimiter()
    limits = {"/api/preview": RATE_LIMIT_PREVIEW, "/api/convert": RATE_LIMIT_CONVERT}
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    app.include_router(pages.router)
    app.include_router(api.router)

    @app.middleware("http")
    async def headers_and_limit(request: Request, call_next):
        request.state.request_id = uuid.uuid4().hex[:8]
        path = request.url.path
        client = request.client.host if request.client else "unknown"
        if (
            request.method == "POST"
            and path in limits
            and not limiter.allow(client, path, limits[path])
        ):
            response = error_response(
                request,
                429,
                "rate_limited",
                "Слишком много запросов. Попробуйте позже.",
            )
            response.headers["Retry-After"] = "60"
        elif path in limits:
            chunks = []
            size = 0
            async for chunk in request.stream():
                size += len(chunk)
                if size > MAX_MARKDOWN_BYTES * 6 + 65536:
                    break
                chunks.append(chunk)
            if size > MAX_MARKDOWN_BYTES * 6 + 65536:
                response = error_response(
                    request,
                    413,
                    "document_too_large",
                    "Документ больше допустимого размера",
                )
            else:
                request._body = b"".join(chunks)
                response = await call_next(request)
        else:
            response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; object-src 'none'; frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        return response

    @app.exception_handler(api.ApiError)
    async def api_error(request, exc):
        return error_response(request, exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        details = [
            {"field": ".".join(map(str, e["loc"])), "message": e["msg"]}
            for e in exc.errors()
        ]
        return error_response(
            request, 422, "validation_error", "Ошибка проверки данных", details
        )

    @app.exception_handler(Exception)
    async def server_error(request, exc):
        logger.error(
            "Rendering failed, request_id=%s, type=%s",
            request.state.request_id,
            type(exc).__name__,
        )
        response = error_response(
            request, 500, "render_failed", "Не удалось обработать документ"
        )
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/health")
    def health():
        return {
            "status": "ok",
            "version": __version__,
            "weasyprint": weasyprint.__version__,
        }

    return app


app = create_app()
