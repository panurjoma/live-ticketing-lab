from dataclasses import dataclass
from uuid import UUID

from booking.application.ports import Clock, ReservationStore
from booking.domain.model import Reservation


@dataclass(frozen=True)
class ReserveSeat:
    """Use case: hold one seat for a buyer. Raises ``SoldOut``."""

    store: ReservationStore
    clock: Clock

    def __call__(self, concert_id: UUID, user_id: UUID) -> Reservation:
        return self.store.hold_seat(concert_id, user_id, self.clock.now())
