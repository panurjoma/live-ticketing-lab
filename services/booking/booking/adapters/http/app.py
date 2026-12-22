import logging

from fastapi import FastAPI

from booking.adapters.telemetry import instrument_app

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(title="booking")

    @app.get("/health")
    def health() -> dict[str, str]:
        logger.info("health check")
        return {"status": "ok"}

    instrument_app(app)
    return app
