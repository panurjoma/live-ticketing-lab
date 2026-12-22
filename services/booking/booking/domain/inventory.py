from dataclasses import dataclass, replace

from booking.domain.errors import InvariantViolation, SoldOut


@dataclass(frozen=True)
class SeatInventory:
    """Seat counts of one concert. Invariant: held + sold never exceeds capacity."""

    concert_id: str
    capacity: int
    held: int = 0
    sold: int = 0

    def __post_init__(self) -> None:
        if min(self.capacity, self.held, self.sold) < 0:
            raise InvariantViolation(f"negative seat count in {self}")
        if self.held + self.sold > self.capacity:
            raise InvariantViolation(f"held + sold exceeds capacity in {self}")

    @property
    def available(self) -> int:
        return self.capacity - self.held - self.sold


def hold_seat(inventory: SeatInventory) -> SeatInventory:
    if inventory.available == 0:
        raise SoldOut(inventory.concert_id)
    return replace(inventory, held=inventory.held + 1)


def release_hold(inventory: SeatInventory) -> SeatInventory:
    return replace(inventory, held=inventory.held - 1)


def sell_held_seat(inventory: SeatInventory) -> SeatInventory:
    return replace(inventory, held=inventory.held - 1, sold=inventory.sold + 1)
