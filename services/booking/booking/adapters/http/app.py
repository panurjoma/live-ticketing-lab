from fastapi import FastAPI

from booking.adapters.http.exception_handlers import register_exception_handlers
from booking.adapters.http.routers import health, reservations
from booking.adapters.http.routers.reservations import ReserveSeat


def create_app(*, reserve: ReserveSeat | None = None) -> FastAPI:
    app = FastAPI(title="booking")
    register_exception_handlers(app)
    app.include_router(health.router)
    if reserve is not None:
        app.include_router(reservations.build_router(reserve=reserve))
    return app
