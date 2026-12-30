"""Application entry point:  uvicorn backend.main:app"""
import importlib
import importlib.util
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from backend.api import assess, auth, ops, reputation, simulator
from backend.core.config import ROOT, Settings
from backend.core.db import migrate
from backend.core.errors import error_response, install_error_handlers
from backend.core.ratelimit import RateLimiter
from backend.engine.ml.inference import load_model

FRONTEND = ROOT / "frontend"
MAX_BODY = 32 * 1024
CSP = ("default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; "
       "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


def _include_safety_router(app: FastAPI) -> bool:
    """Mount Member 2's `backend.safety.api.router` once it exists."""
    if importlib.util.find_spec("backend.safety.api") is None:
        return False
    app.include_router(importlib.import_module("backend.safety.api").router)
    return True


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        migrate(settings.db_path)
        yield

    app = FastAPI(title="PayPause", version="1.0.0", lifespan=lifespan,
                  description="Pause. Understand. Then pay. All payments are SIMULATED.",
                  docs_url="/docs", redoc_url=None)
    app.state.settings = settings
    app.state.limiter = RateLimiter()
    install_error_handlers(app)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        length = request.headers.get("content-length")
        if request.method in ("POST", "PUT", "PATCH"):
            if length is None or not length.isdigit():
                if request.headers.get("transfer-encoding"):
                    return error_response(413, "Send a Content-Length header")
            elif int(length) > MAX_BODY:
                return error_response(413, "Request is too large")
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if not request.url.path.startswith("/docs"):  # Swagger UI loads from a CDN
            response.headers["Content-Security-Policy"] = CSP
        if request.url.path.startswith("/v1"):
            response.headers["Cache-Control"] = "no-store"
        return response

    for module in (auth, assess, reputation, ops, simulator):
        app.include_router(module.router)
    safety_api = _include_safety_router(app)

    @app.get("/v1/health", tags=["platform"])
    def health():
        return {"status": "ok", "model_loaded": load_model() is not None, "simulated": True}

    @app.get("/v1/config", tags=["platform"])
    def config():
        return {"thresholds": {"amber": settings.amber_threshold, "red": settings.red_threshold},
                "amber_direct_proceed": settings.amber_direct_proceed,
                "safety_api": safety_api,
                "safety_ui": (FRONTEND / "safety" / "safety.js").is_file(),
                "simulated": True}

    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
    return app


def __getattr__(name: str):
    """Build `app` on first use, so importing this module has no side effects."""
    if name == "app":
        globals()["app"] = create_app()
        return globals()["app"]
    raise AttributeError(name)
