from datetime import UTC, datetime, timedelta

import pytest

from booking.application.reserve_seat import reserve_seat
from booking.domain.errors import ConcertNotFound, SoldOut
from booking.domain.inventory import SeatInventory
from booking.domain.reservation import Reservation, ReservationStatus

NOW = datetime(2026, 12, 23, 10, 0, tzinfo=UTC)


class FakeInventories:
    def __init__(self, *inventories: SeatInventory) -> None:
        self.by_concert = {i.concert_id: i for i in inventories}

    def get(self, concert_id: str) -> SeatInventory:
        try:
            return self.by_concert[concert_id]
        except KeyError:
            raise ConcertNotFound(concert_id) from None

    def save(self, inventory: SeatInventory) -> None:
        self.by_concert[inventory.concert_id] = inventory


class FakeReservations:
    def __init__(self) -> None:
        self.saved: dict[str, Reservation] = {}

    def get(self, reservation_id: str) -> Reservation:
        return self.saved[reservation_id]

    def save(self, reservation: Reservation) -> None:
        self.saved[reservation.reservation_id] = reservation


def _reserve(inventories: FakeInventories, reservations: FakeReservations) -> Reservation:
    return reserve_seat(
        inventories=inventories,
        reservations=reservations,
        concert_id="c1",
        buyer_id="b1",
        reservation_id="r1",
        now=NOW,
        hold_for=timedelta(minutes=5),
    )


def test_reserve_holds_a_seat_and_stores_the_reservation() -> None:
    inventories = FakeInventories(SeatInventory(concert_id="c1", capacity=2))
    reservations = FakeReservations()

    reservation = _reserve(inventories, reservations)

    assert reservation.status is ReservationStatus.HELD
    assert reservation.expires_at == NOW + timedelta(minutes=5)
    assert inventories.get("c1").held == 1
    assert reservations.get("r1") == reservation


def test_reserve_on_a_sold_out_concert_stores_nothing() -> None:
    inventories = FakeInventories(SeatInventory(concert_id="c1", capacity=1, sold=1))
    reservations = FakeReservations()

    with pytest.raises(SoldOut):
        _reserve(inventories, reservations)

    assert reservations.saved == {}
    assert inventories.get("c1").held == 0


def test_reserve_on_an_unknown_concert_raises_concert_not_found() -> None:
    with pytest.raises(ConcertNotFound):
        _reserve(FakeInventories(), FakeReservations())
