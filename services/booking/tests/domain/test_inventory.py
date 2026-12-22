from collections.abc import Callable

import pytest

from booking.domain.concert import Concert, open_inventory
from booking.domain.errors import InvariantViolation, SoldOut
from booking.domain.inventory import SeatInventory, hold_seat, release_hold, sell_held_seat


def test_open_inventory_starts_with_every_seat_available() -> None:
    concert = Concert(concert_id="c1", name="Candlelight", capacity=300)

    inventory = open_inventory(concert)

    assert inventory == SeatInventory(concert_id="c1", capacity=300, held=0, sold=0)
    assert inventory.available == 300


def test_hold_seat_reduces_availability() -> None:
    inventory = hold_seat(SeatInventory(concert_id="c1", capacity=2))

    assert (inventory.held, inventory.available) == (1, 1)


def test_hold_seat_when_nothing_is_available_raises_sold_out() -> None:
    full = SeatInventory(concert_id="c1", capacity=2, held=1, sold=1)

    with pytest.raises(SoldOut):
        hold_seat(full)


def test_release_hold_makes_the_seat_available_again() -> None:
    inventory = release_hold(SeatInventory(concert_id="c1", capacity=2, held=1))

    assert (inventory.held, inventory.available) == (0, 2)


def test_sell_held_seat_moves_a_hold_to_sold() -> None:
    inventory = sell_held_seat(SeatInventory(concert_id="c1", capacity=2, held=1))

    assert (inventory.held, inventory.sold, inventory.available) == (0, 1, 1)


@pytest.mark.parametrize(
    "change",
    [release_hold, sell_held_seat],
)
def test_releasing_or_selling_without_a_hold_violates_the_invariant(
    change: Callable[[SeatInventory], SeatInventory],
) -> None:
    with pytest.raises(InvariantViolation):
        change(SeatInventory(concert_id="c1", capacity=2))


@pytest.mark.parametrize(
    ("capacity", "held", "sold"),
    [(2, 2, 1), (-1, 0, 0), (2, -1, 0), (2, 0, -1)],
)
def test_inventory_rejects_counts_that_could_oversell_or_go_negative(
    capacity: int, held: int, sold: int
) -> None:
    with pytest.raises(InvariantViolation):
        SeatInventory(concert_id="c1", capacity=capacity, held=held, sold=sold)
