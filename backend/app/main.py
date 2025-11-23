from fastapi import FastAPI

from .router import register_routes
from .config import settings


def create_app() -> FastAPI:
    """
    FastAPI application factory.
    Using a factory keeps things testable and lets you inject
    different settings or clients later if needed.
    """
    app = FastAPI(
        title="Luna Social Discovery API",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    register_routes(app)

    # Simple startup log so we know config loaded correctly.
    @app.on_event("startup")
    async def on_startup() -> None:
        app.state.settings = settings

    return app


# Uvicorn entrypoint
app = create_app()
