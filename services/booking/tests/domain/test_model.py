from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from booking.domain.errors import HoldExpired, InvalidTransition, SoldOut
from booking.domain.model import Order, Reservation, ReservationStatus, SeatInventory

NOW = datetime(2026, 12, 23, 11, 0, tzinfo=UTC)


def held() -> Reservation:
    return Reservation.hold(uuid4(), uuid4(), NOW, ttl=timedelta(minutes=5))


class TestSeatInventory:
    def test_taking_a_seat_lowers_availability_and_bumps_version(self) -> None:
        inv = SeatInventory(uuid4(), capacity=300, available=300)
        inv.take_one()
        assert (inv.available, inv.version) == (299, 1)

    def test_cannot_take_a_seat_when_sold_out(self) -> None:
        inv = SeatInventory(uuid4(), capacity=300, available=0)
        with pytest.raises(SoldOut):
            inv.take_one()
        assert inv.available == 0

    def test_the_last_seat_can_be_taken_once(self) -> None:
        inv = SeatInventory(uuid4(), capacity=1, available=1)
        inv.take_one()
        with pytest.raises(SoldOut):
            inv.take_one()

    def test_cannot_give_back_more_than_capacity(self) -> None:
        inv = SeatInventory(uuid4(), capacity=2, available=2)
        with pytest.raises(InvalidTransition):
            inv.give_back_one()

    @pytest.mark.parametrize("available", [-1, 301])
    def test_rejects_impossible_counts(self, available: int) -> None:
        with pytest.raises(ValueError):
            SeatInventory(uuid4(), capacity=300, available=available)


class TestReservation:
    def test_a_new_hold_expires_after_its_ttl(self) -> None:
        r = held()
        assert r.status is ReservationStatus.HELD
        assert not r.is_expired(NOW + timedelta(minutes=4, seconds=59))
        assert r.is_expired(NOW + timedelta(minutes=5))

    def test_confirm_before_expiry(self) -> None:
        r = held()
        r.confirm(NOW + timedelta(minutes=1))
        assert r.status is ReservationStatus.CONFIRMED

    def test_an_expired_hold_cannot_be_confirmed(self) -> None:
        r = held()
        with pytest.raises(HoldExpired):
            r.confirm(NOW + timedelta(minutes=5))
        assert r.status is ReservationStatus.HELD

    def test_expire_only_after_the_deadline(self) -> None:
        r = held()
        with pytest.raises(InvalidTransition):
            r.expire(NOW)
        r.expire(NOW + timedelta(minutes=6))
        assert r.status is ReservationStatus.EXPIRED

    def test_release_a_hold(self) -> None:
        r = held()
        r.release()
        assert r.status is ReservationStatus.RELEASED

    @pytest.mark.parametrize("finish", ["confirm", "release"])
    def test_finished_reservations_cannot_change_again(self, finish: str) -> None:
        r = held()
        r.confirm(NOW) if finish == "confirm" else r.release()
        with pytest.raises(InvalidTransition):
            r.confirm(NOW)
        with pytest.raises(InvalidTransition):
            r.release()


class TestOrder:
    def test_order_from_a_confirmed_reservation(self) -> None:
        r = held()
        r.confirm(NOW)
        order = Order.from_confirmed(r, amount_cents=4500, payment_id="pay_1", now=NOW)
        assert (order.reservation_id, order.concert_id, order.user_id) == (
            r.id,
            r.concert_id,
            r.user_id,
        )

    def test_no_order_without_confirmation(self) -> None:
        with pytest.raises(InvalidTransition):
            Order.from_confirmed(held(), amount_cents=4500, payment_id="pay_1", now=NOW)
