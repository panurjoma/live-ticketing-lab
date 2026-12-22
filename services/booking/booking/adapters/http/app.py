import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID, uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from booking.adapters.telemetry import instrument_app
from booking.application.reserve import ReserveSeat
from booking.domain.errors import DomainError, HoldExpired, InvalidTransition, SoldOut
from booking.domain.model import Concert

logger = logging.getLogger(__name__)


class ConcertCatalog(Protocol):
    """What the HTTP layer needs to create and read concerts (admin and load-test setup)."""

    def add_concert(self, concert: Concert) -> None: ...

    def get_concert(self, concert_id: UUID) -> Concert | None: ...

    def available(self, concert_id: UUID) -> int: ...


@dataclass(frozen=True)
class Dependencies:
    catalog: ConcertCatalog
    reserve: ReserveSeat


class NewConcert(BaseModel):
    name: str
    starts_at: datetime
    capacity: int = Field(gt=0)
    price_cents: int = Field(ge=0)


class ConcertOut(BaseModel):
    id: UUID
    name: str
    starts_at: datetime
    capacity: int
    price_cents: int
    available: int


class NewReservation(BaseModel):
    concert_id: UUID
    user_id: UUID


class ReservationOut(BaseModel):
    id: UUID
    concert_id: UUID
    status: str
    expires_at: datetime


_PROBLEMS: dict[type[DomainError], tuple[int, str]] = {
    SoldOut: (409, "Sold out"),
    HoldExpired: (409, "Hold expired"),
    InvalidTransition: (409, "Invalid state change"),
}


def problem(status: int, title: str, detail: str = "") -> JSONResponse:
    """RFC 9457 problem details."""
    return JSONResponse(
        {"type": "about:blank", "title": title, "status": status, "detail": detail},
        status_code=status,
        media_type="application/problem+json",
    )


def create_app(deps: Dependencies | None = None) -> FastAPI:
    app = FastAPI(title="booking")

    @app.exception_handler(DomainError)
    def domain_error(_: Request, exc: DomainError) -> JSONResponse:
        status, title = _PROBLEMS.get(type(exc), (422, "Business rule violated"))
        return problem(status, title, str(exc))

    @app.get("/health")
    def health() -> dict[str, str]:
        logger.info("health check")
        return {"status": "ok"}

    if deps is not None:
        _add_booking_routes(app, deps)

    instrument_app(app)
    return app


def _add_booking_routes(app: FastAPI, deps: Dependencies) -> None:
    @app.post("/v1/concerts", status_code=201, response_model=ConcertOut)
    def add_concert(body: NewConcert) -> ConcertOut:
        concert = Concert(uuid4(), body.name, body.starts_at, body.capacity, body.price_cents)
        deps.catalog.add_concert(concert)
        return ConcertOut(**body.model_dump(), id=concert.id, available=concert.capacity)

    @app.get("/v1/concerts/{concert_id}", response_model=ConcertOut)
    def get_concert(concert_id: UUID) -> ConcertOut | JSONResponse:
        concert = deps.catalog.get_concert(concert_id)
        if concert is None:
            return problem(404, "Concert not found")
        return ConcertOut(
            id=concert.id,
            name=concert.name,
            starts_at=concert.starts_at,
            capacity=concert.capacity,
            price_cents=concert.price_cents,
            available=deps.catalog.available(concert_id),
        )

    @app.post("/v1/reservations", status_code=201, response_model=ReservationOut)
    def reserve(body: NewReservation) -> ReservationOut | JSONResponse:
        if deps.catalog.get_concert(body.concert_id) is None:
            return problem(404, "Concert not found")
        r = deps.reserve(body.concert_id, body.user_id)
        logger.info("seat held", extra={"reservation_id": str(r.id)})
        return ReservationOut(
            id=r.id, concert_id=r.concert_id, status=str(r.status), expires_at=r.expires_at
        )
