"""Purchase rules for a sold-out sale, in plain Python.

A concert has a fixed number of seats. Buying is two steps: a reservation *holds* one seat
for a short time, then the buyer pays and the hold is *confirmed* into an order. A hold that
is not confirmed in time expires and its seat goes back on sale.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import UUID, uuid4

from booking.domain.errors import HoldExpired, InvalidTransition, SoldOut

DEFAULT_HOLD = timedelta(minutes=5)


@dataclass(frozen=True)
class Concert:
    id: UUID
    name: str
    starts_at: datetime
    capacity: int
    price_cents: int


@dataclass
class SeatInventory:
    """Seats left for one concert. ``version`` grows on every change (used for optimistic
    locking in #16). The invariant is ``0 <= available <= capacity``."""

    concert_id: UUID
    capacity: int
    available: int
    version: int = 0

    def __post_init__(self) -> None:
        if not 0 <= self.available <= self.capacity:
            raise ValueError("available must be between 0 and capacity")

    def take_one(self) -> None:
        if self.available == 0:
            raise SoldOut(str(self.concert_id))
        self.available -= 1
        self.version += 1

    def give_back_one(self) -> None:
        if self.available == self.capacity:
            raise InvalidTransition("inventory is already full")
        self.available += 1
        self.version += 1


class ReservationStatus(StrEnum):
    HELD = "held"
    CONFIRMED = "confirmed"
    EXPIRED = "expired"
    RELEASED = "released"


@dataclass
class Reservation:
    """State machine: HELD -> CONFIRMED, HELD -> EXPIRED, HELD -> RELEASED."""

    id: UUID
    concert_id: UUID
    user_id: UUID
    status: ReservationStatus
    expires_at: datetime

    @classmethod
    def hold(
        cls, concert_id: UUID, user_id: UUID, now: datetime, ttl: timedelta = DEFAULT_HOLD
    ) -> Reservation:
        return cls(uuid4(), concert_id, user_id, ReservationStatus.HELD, now + ttl)

    def is_expired(self, now: datetime) -> bool:
        return now >= self.expires_at

    def confirm(self, now: datetime) -> None:
        self._require_held()
        if self.is_expired(now):
            raise HoldExpired(str(self.id))
        self.status = ReservationStatus.CONFIRMED

    def expire(self, now: datetime) -> None:
        self._require_held()
        if not self.is_expired(now):
            raise InvalidTransition("hold has not expired yet")
        self.status = ReservationStatus.EXPIRED

    def release(self) -> None:
        self._require_held()
        self.status = ReservationStatus.RELEASED

    def _require_held(self) -> None:
        if self.status is not ReservationStatus.HELD:
            raise InvalidTransition(f"reservation is {self.status}")


@dataclass(frozen=True)
class Order:
    id: UUID
    reservation_id: UUID
    concert_id: UUID
    user_id: UUID
    amount_cents: int
    payment_id: str
    created_at: datetime

    @classmethod
    def from_confirmed(
        cls, reservation: Reservation, amount_cents: int, payment_id: str, now: datetime
    ) -> Order:
        if reservation.status is not ReservationStatus.CONFIRMED:
            raise InvalidTransition("an order needs a confirmed reservation")
        return cls(
            uuid4(),
            reservation.id,
            reservation.concert_id,
            reservation.user_id,
            amount_cents,
            payment_id,
            now,
        )


@dataclass(frozen=True)
class OrderPlaced:
    """Domain event written to the outbox together with the order (#10)."""

    order: Order
    event_id: UUID = field(default_factory=uuid4)
    event_type: str = "OrderPlaced"
    schema_version: int = 1
