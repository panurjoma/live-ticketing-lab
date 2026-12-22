from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from booking.domain.inventory import SeatInventory
from booking.domain.order import Order
from booking.domain.reservation import Reservation


class PaymentStatus(StrEnum):
    SUCCEEDED = "succeeded"
    DECLINED = "declined"
    TIMED_OUT = "timed_out"


@dataclass(frozen=True)
class PaymentResult:
    status: PaymentStatus
    payment_id: str | None = None


class InventoryRepository(Protocol):
    def get(self, concert_id: str) -> SeatInventory: ...

    def save(self, inventory: SeatInventory) -> None: ...


class ReservationRepository(Protocol):
    def get(self, reservation_id: str) -> Reservation: ...

    def save(self, reservation: Reservation) -> None: ...


class OrderRepository(Protocol):
    def get(self, order_id: str) -> Order: ...

    def add(self, order: Order) -> None: ...


class PaymentGateway(Protocol):
    def charge(self, *, idempotency_key: str, buyer_id: str, amount_cents: int) -> PaymentResult:
        """Charge once per idempotency key; retrying with the same key must not charge twice."""
        ...
