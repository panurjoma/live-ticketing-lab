from collections.abc import Callable
from datetime import datetime
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from booking.domain.errors import ConcertNotFound, SoldOut
from booking.domain.reservation import Reservation

ReserveSeat = Callable[[str, str], Reservation]


class ReservationRequest(BaseModel):
    concert_id: str
    buyer_id: str


class ReservationResponse(BaseModel):
    reservation_id: str
    concert_id: str
    buyer_id: str
    status: str
    expires_at: datetime


def _problem(*, status: int, title: str, detail: str) -> JSONResponse:
    """RFC 9457 problem details."""
    return JSONResponse(
        status_code=status,
        content={"type": "about:blank", "title": title, "status": status, "detail": detail},
        media_type="application/problem+json",
    )


def create_app(*, reserve: ReserveSeat | None = None) -> FastAPI:
    app = FastAPI(title="booking")

    @app.exception_handler(SoldOut)
    def _sold_out(request: Request, exc: Any) -> JSONResponse:
        return _problem(status=409, title="Sold out", detail=f"No seats left for {exc}")

    @app.exception_handler(ConcertNotFound)
    def _concert_not_found(request: Request, exc: Any) -> JSONResponse:
        return _problem(status=404, title="Concert not found", detail=str(exc))

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    if reserve is not None:

        @app.post("/v1/reservations", status_code=201)
        def create_reservation(body: ReservationRequest) -> ReservationResponse:
            reservation = reserve(body.concert_id, body.buyer_id)
            return ReservationResponse(
                reservation_id=reservation.reservation_id,
                concert_id=reservation.concert_id,
                buyer_id=reservation.buyer_id,
                status=reservation.status.value,
                expires_at=reservation.expires_at,
            )

    return app
