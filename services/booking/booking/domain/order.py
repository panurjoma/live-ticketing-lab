from dataclasses import dataclass, replace
from enum import StrEnum

from booking.domain.errors import InvalidTransition
from booking.domain.reservation import Reservation, ReservationStatus


class OrderStatus(StrEnum):
    CONFIRMED = "confirmed"
    REFUNDED = "refunded"


@dataclass(frozen=True)
class Order:
    order_id: str
    reservation_id: str
    concert_id: str
    buyer_id: str
    status: OrderStatus


def place_order(reservation: Reservation, *, order_id: str) -> Order:
    if reservation.status is not ReservationStatus.CONFIRMED:
        raise InvalidTransition(
            f"cannot order {reservation.reservation_id}: status is {reservation.status}"
        )
    return Order(
        order_id=order_id,
        reservation_id=reservation.reservation_id,
        concert_id=reservation.concert_id,
        buyer_id=reservation.buyer_id,
        status=OrderStatus.CONFIRMED,
    )


def refund(order: Order) -> Order:
    if order.status is not OrderStatus.CONFIRMED:
        raise InvalidTransition(f"cannot refund {order.order_id}: status is {order.status}")
    return replace(order, status=OrderStatus.REFUNDED)
