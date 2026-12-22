from datetime import datetime, timedelta

from booking.domain.ports import InventoryRepository, ReservationRepository
from booking.domain.reservation import Reservation, reserve


def reserve_seat(
    *,
    inventories: InventoryRepository,
    reservations: ReservationRepository,
    concert_id: str,
    buyer_id: str,
    reservation_id: str,
    now: datetime,
    hold_for: timedelta,
) -> Reservation:
    # DELIBERATELY NAIVE (fixed in #15): read, decide in memory, write back. Two buyers can both
    # read the last free seat and both save "held + 1", so one hold is lost and the seat is
    # oversold. The two saves are also separate transactions.
    inventory = inventories.get(concert_id)
    held_inventory, reservation = reserve(
        inventory,
        reservation_id=reservation_id,
        buyer_id=buyer_id,
        now=now,
        hold_for=hold_for,
    )
    inventories.save(held_inventory)
    reservations.save(reservation)
    return reservation
