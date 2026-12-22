from collections.abc import Callable
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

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


def build_router(*, reserve: ReserveSeat) -> APIRouter:
    router = APIRouter(prefix="/v1/reservations", tags=["reservations"])

    @router.post("", status_code=201)
    def create_reservation(body: ReservationRequest) -> ReservationResponse:
        reservation = reserve(body.concert_id, body.buyer_id)
        return ReservationResponse(
            reservation_id=reservation.reservation_id,
            concert_id=reservation.concert_id,
            buyer_id=reservation.buyer_id,
            status=reservation.status.value,
            expires_at=reservation.expires_at,
        )

    return router
