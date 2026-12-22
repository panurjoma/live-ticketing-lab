from datetime import UTC, datetime, timedelta

import pytest

from booking.domain.errors import InvalidTransition
from booking.domain.inventory import SeatInventory
from booking.domain.order import Order, OrderStatus, place_order, refund
from booking.domain.reservation import Reservation, ReservationStatus, confirm, reserve

T0 = datetime(2026, 12, 23, 11, 0, tzinfo=UTC)


def _reservation(*, confirmed: bool) -> Reservation:
    inventory, reservation = reserve(
        SeatInventory(concert_id="c1", capacity=1),
        reservation_id="r1",
        buyer_id="b1",
        now=T0,
        hold_for=timedelta(minutes=5),
    )
    if confirmed:
        _, reservation = confirm(inventory, reservation, now=T0)
    return reservation


def test_place_order_from_a_confirmed_reservation() -> None:
    order = place_order(_reservation(confirmed=True), order_id="o1")

    assert order == Order(
        order_id="o1",
        reservation_id="r1",
        concert_id="c1",
        buyer_id="b1",
        status=OrderStatus.CONFIRMED,
    )


@pytest.mark.parametrize(
    "status",
    [ReservationStatus.HELD, ReservationStatus.EXPIRED, ReservationStatus.RELEASED],
)
def test_place_order_requires_a_confirmed_reservation(status: ReservationStatus) -> None:
    reservation = _reservation(confirmed=False)
    not_confirmed = Reservation(
        reservation_id=reservation.reservation_id,
        concert_id=reservation.concert_id,
        buyer_id=reservation.buyer_id,
        status=status,
        expires_at=reservation.expires_at,
    )

    with pytest.raises(InvalidTransition):
        place_order(not_confirmed, order_id="o1")


def test_refund_moves_a_confirmed_order_to_refunded() -> None:
    order = refund(place_order(_reservation(confirmed=True), order_id="o1"))

    assert order.status is OrderStatus.REFUNDED


def test_refund_twice_is_an_invalid_transition() -> None:
    order = refund(place_order(_reservation(confirmed=True), order_id="o1"))

    with pytest.raises(InvalidTransition):
        refund(order)
