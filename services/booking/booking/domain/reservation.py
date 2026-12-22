from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import StrEnum

from booking.domain.errors import InvalidTransition, ReservationExpired
from booking.domain.inventory import SeatInventory, hold_seat, release_hold, sell_held_seat


class ReservationStatus(StrEnum):
    HELD = "held"
    CONFIRMED = "confirmed"
    EXPIRED = "expired"
    RELEASED = "released"


@dataclass(frozen=True)
class Reservation:
    """A seat held for one buyer until `expires_at`. Only HELD can change state."""

    reservation_id: str
    concert_id: str
    buyer_id: str
    status: ReservationStatus
    expires_at: datetime


def reserve(
    inventory: SeatInventory,
    *,
    reservation_id: str,
    buyer_id: str,
    now: datetime,
    hold_for: timedelta,
) -> tuple[SeatInventory, Reservation]:
    held = hold_seat(inventory)
    reservation = Reservation(
        reservation_id=reservation_id,
        concert_id=inventory.concert_id,
        buyer_id=buyer_id,
        status=ReservationStatus.HELD,
        expires_at=now + hold_for,
    )
    return held, reservation


def confirm(
    inventory: SeatInventory, reservation: Reservation, *, now: datetime
) -> tuple[SeatInventory, Reservation]:
    _require_held(reservation, action="confirm")
    if _is_expired(reservation, now=now):
        raise ReservationExpired(reservation.reservation_id)
    return sell_held_seat(inventory), replace(reservation, status=ReservationStatus.CONFIRMED)


def expire(
    inventory: SeatInventory, reservation: Reservation, *, now: datetime
) -> tuple[SeatInventory, Reservation]:
    _require_held(reservation, action="expire")
    if not _is_expired(reservation, now=now):
        raise InvalidTransition(f"cannot expire {reservation.reservation_id}: hold still valid")
    return release_hold(inventory), replace(reservation, status=ReservationStatus.EXPIRED)


def release(
    inventory: SeatInventory, reservation: Reservation
) -> tuple[SeatInventory, Reservation]:
    _require_held(reservation, action="release")
    return release_hold(inventory), replace(reservation, status=ReservationStatus.RELEASED)


def _is_expired(reservation: Reservation, *, now: datetime) -> bool:
    return now >= reservation.expires_at


def _require_held(reservation: Reservation, *, action: str) -> None:
    if reservation.status is not ReservationStatus.HELD:
        raise InvalidTransition(
            f"cannot {action} {reservation.reservation_id}: status is {reservation.status}"
        )
