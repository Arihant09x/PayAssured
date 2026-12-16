"""FastAPI application factory and global middleware/exception setup."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.utils.exceptions import DomainError

logger = logging.getLogger(__name__)


def create_application() -> FastAPI:
    """Instantiate and configure the FastAPI application."""
    settings = get_settings()

    logging.basicConfig(
        level=logging.DEBUG if settings.debug else logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="Enterprise IT Asset & Software Subscription Management Platform",
        docs_url="/docs" if settings.debug or settings.app_env != "production" else None,
        redoc_url="/redoc" if settings.debug or settings.app_env != "production" else None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def prevent_public_asset_caching(request: Request, call_next):
        response = await call_next(request)
        public_prefix = f"{settings.api_v1_prefix.rstrip('/')}/public/assets/"
        if request.url.path.startswith(public_prefix):
            response.headers["Cache-Control"] = "no-store, max-age=0"
            response.headers["X-Robots-Tag"] = "noindex, nofollow"
        return response

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "message": exc.message,
                "error_code": exc.error_code,
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "message": str(exc.detail),
                "error_code": f"HTTP_{exc.status_code}",
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        first_err = exc.errors()[0] if exc.errors() else {}
        field_loc = ".".join(str(part) for part in first_err.get("loc", []) if part != "body")
        msg = first_err.get("msg", "Request validation failed")
        formatted_msg = f"{field_loc}: {msg}" if field_loc else msg
        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "message": formatted_msg,
                "error_code": "VALIDATION_ERROR",
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server exception: %s", exc)
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": "An unexpected internal server error occurred",
                "error_code": "INTERNAL_SERVER_ERROR",
            },
        )

    app.include_router(api_v1_router, prefix=settings.api_v1_prefix)

    @app.get("/", tags=["Root"])
    def root() -> dict[str, object]:
        return {
            "success": True,
            "message": "PayAssured IT Asset & Subscription Manager API",
            "data": {
                "service": settings.app_name,
                "api_prefix": settings.api_v1_prefix,
                "docs": "/docs",
            },
        }

    logger.info("Initialized %s in %s mode", settings.app_name, settings.app_env)
    return app


app = create_application()
