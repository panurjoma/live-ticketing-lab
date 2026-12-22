"""Ports: what the use cases need from the outside world. Adapters implement them."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from booking.domain.model import Concert, Order, OrderPlaced, Reservation


class Clock(Protocol):
    def now(self) -> datetime: ...


class ReservationStore(Protocol):
    """Seat inventory and holds (CockroachDB in #8)."""

    def get_concert(self, concert_id: UUID) -> Concert | None: ...

    def hold_seat(self, concert_id: UUID, user_id: UUID, now: datetime) -> Reservation:
        """Take one seat and create a hold. Raises ``SoldOut``."""
        ...

    def get_reservation(self, reservation_id: UUID) -> Reservation | None: ...

    def save_reservation(self, reservation: Reservation) -> None: ...


@dataclass(frozen=True)
class PaymentResult:
    payment_id: str
    succeeded: bool


class PaymentGateway(Protocol):
    """Payment provider (mock in #9). Must be called with a timeout."""

    def charge(self, idempotency_key: str, user_id: UUID, amount_cents: int) -> PaymentResult: ...


class OrderStore(Protocol):
    """Orders and the outbox (PostgreSQL in #10): both written in one transaction."""

    def add_with_event(self, order: Order, event: OrderPlaced) -> None: ...
