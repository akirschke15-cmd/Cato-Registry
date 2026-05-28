import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pythonjsonlogger.json import JsonFormatter
from slowapi.errors import RateLimitExceeded

from app.config import get_settings
from app.errors import install_handlers
from app.middleware import request_id_middleware
from app.rate_limit import limiter, rate_limit_exceeded_handler
from app.routers import assets as assets_router
from app.routers import auth, authors, health, installs, meta, stats, tags


def _configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(handler)
    root.setLevel(logging.INFO)


def create_app() -> FastAPI:
    _configure_logging()
    settings = get_settings()
    app = FastAPI(title="CATO Asset Registry", version=settings.version)
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)  # type: ignore[arg-type]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.middleware("http")(request_id_middleware)
    install_handlers(app)
    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(assets_router.router, prefix="/api")
    app.include_router(authors.router, prefix="/api")
    app.include_router(installs.router, prefix="/api")
    app.include_router(meta.router, prefix="/api")
    app.include_router(stats.router, prefix="/api")
    app.include_router(tags.router, prefix="/api")
    return app


app = create_app()
