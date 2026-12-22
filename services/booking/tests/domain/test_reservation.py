from datetime import UTC, datetime, timedelta

import pytest

from booking.domain.errors import InvalidTransition, ReservationExpired, SoldOut
from booking.domain.inventory import SeatInventory
from booking.domain.reservation import (
    Reservation,
    ReservationStatus,
    _is_expired,
    _require_held,
    confirm,
    expire,
    release,
    reserve,
)

T0 = datetime(2026, 12, 23, 11, 0, tzinfo=UTC)
HOLD = timedelta(minutes=5)


def _inventory(*, capacity: int = 2) -> SeatInventory:
    return SeatInventory(concert_id="c1", capacity=capacity)


def _held(*, capacity: int = 2) -> tuple[SeatInventory, Reservation]:
    return reserve(
        _inventory(capacity=capacity), reservation_id="r1", buyer_id="b1", now=T0, hold_for=HOLD
    )


def test_reserve_holds_a_seat_until_the_expiry_time() -> None:
    inventory, reservation = _held()

    assert inventory.held == 1
    assert reservation.status is ReservationStatus.HELD
    assert reservation.expires_at == T0 + HOLD
    assert (reservation.concert_id, reservation.buyer_id) == ("c1", "b1")


def test_reserve_when_sold_out_raises() -> None:
    inventory, _ = _held(capacity=1)

    with pytest.raises(SoldOut):
        reserve(inventory, reservation_id="r2", buyer_id="b2", now=T0, hold_for=HOLD)


def test_confirm_turns_the_held_seat_into_a_sold_seat() -> None:
    inventory, reservation = _held()

    inventory, reservation = confirm(inventory, reservation, now=T0 + timedelta(minutes=1))

    assert reservation.status is ReservationStatus.CONFIRMED
    assert (inventory.held, inventory.sold) == (0, 1)


def test_confirm_after_the_hold_expired_raises_and_changes_nothing() -> None:
    inventory, reservation = _held()

    with pytest.raises(ReservationExpired):
        confirm(inventory, reservation, now=T0 + HOLD + timedelta(seconds=1))

    assert reservation.status is ReservationStatus.HELD
    assert inventory.held == 1


def test_confirm_exactly_at_the_expiry_time_is_too_late() -> None:
    inventory, reservation = _held()

    with pytest.raises(ReservationExpired):
        confirm(inventory, reservation, now=T0 + HOLD)


def test_confirm_twice_is_an_invalid_transition() -> None:
    inventory, reservation = _held()
    inventory, reservation = confirm(inventory, reservation, now=T0)

    with pytest.raises(InvalidTransition):
        confirm(inventory, reservation, now=T0)


def test_expire_returns_the_seat_once_the_hold_has_run_out() -> None:
    inventory, reservation = _held()

    inventory, reservation = expire(inventory, reservation, now=T0 + HOLD)

    assert reservation.status is ReservationStatus.EXPIRED
    assert inventory.held == 0


def test_expire_before_the_expiry_time_is_an_invalid_transition() -> None:
    inventory, reservation = _held()

    with pytest.raises(InvalidTransition):
        expire(inventory, reservation, now=T0 + HOLD - timedelta(seconds=1))


def test_an_expired_hold_cannot_be_confirmed() -> None:
    inventory, reservation = _held()
    inventory, reservation = expire(inventory, reservation, now=T0 + HOLD)

    with pytest.raises(InvalidTransition):
        confirm(inventory, reservation, now=T0 + HOLD)


def test_release_returns_the_seat_before_the_expiry_time() -> None:
    inventory, reservation = _held()

    inventory, reservation = release(inventory, reservation)

    assert reservation.status is ReservationStatus.RELEASED
    assert inventory.held == 0


def test_release_after_confirm_is_an_invalid_transition() -> None:
    inventory, reservation = _held()
    inventory, reservation = confirm(inventory, reservation, now=T0)

    with pytest.raises(InvalidTransition):
        release(inventory, reservation)


def test_an_expired_hold_frees_the_last_seat_for_another_buyer() -> None:
    inventory, reservation = _held(capacity=1)
    inventory, _ = expire(inventory, reservation, now=T0 + HOLD)

    inventory, second = reserve(
        inventory, reservation_id="r2", buyer_id="b2", now=T0 + HOLD, hold_for=HOLD
    )

    assert second.status is ReservationStatus.HELD
    assert inventory.available == 0


def test_is_expired_is_true_from_the_expiry_time_on() -> None:
    _, reservation = _held()

    assert not _is_expired(reservation, now=T0 + HOLD - timedelta(microseconds=1))
    assert _is_expired(reservation, now=T0 + HOLD)


def test_require_held_rejects_every_other_status() -> None:
    _, held = _held()

    _require_held(held, action="confirm")
    for status in (
        ReservationStatus.CONFIRMED,
        ReservationStatus.EXPIRED,
        ReservationStatus.RELEASED,
    ):
        with pytest.raises(InvalidTransition, match="confirm"):
            _require_held(
                Reservation(
                    reservation_id=held.reservation_id,
                    concert_id=held.concert_id,
                    buyer_id=held.buyer_id,
                    status=status,
                    expires_at=held.expires_at,
                ),
                action="confirm",
            )
