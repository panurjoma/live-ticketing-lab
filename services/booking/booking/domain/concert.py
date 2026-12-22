from dataclasses import dataclass

from booking.domain.inventory import SeatInventory


@dataclass(frozen=True)
class Concert:
    concert_id: str
    name: str
    capacity: int


def open_inventory(concert: Concert) -> SeatInventory:
    return SeatInventory(concert_id=concert.concert_id, capacity=concert.capacity)
