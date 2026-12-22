from datetime import UTC, datetime
from uuid import UUID

from booking.domain.model import Concert, Reservation, SeatInventory


class FixedClock:
    def __init__(self, now: datetime = datetime(2026, 12, 23, 11, 0, tzinfo=UTC)) -> None:
        self.current = now

    def now(self) -> datetime:
        return self.current


class InMemoryReservationStore:
    def __init__(self) -> None:
        self.concerts: dict[UUID, Concert] = {}
        self.inventory: dict[UUID, SeatInventory] = {}
        self.reservations: dict[UUID, Reservation] = {}

    def add_concert(self, concert: Concert) -> None:
        self.concerts[concert.id] = concert
        self.inventory[concert.id] = SeatInventory(concert.id, concert.capacity, concert.capacity)

    def get_concert(self, concert_id: UUID) -> Concert | None:
        return self.concerts.get(concert_id)

    def available(self, concert_id: UUID) -> int:
        return self.inventory[concert_id].available

    def hold_seat(self, concert_id: UUID, user_id: UUID, now: datetime) -> Reservation:
        self.inventory[concert_id].take_one()
        r = Reservation.hold(concert_id, user_id, now)
        self.reservations[r.id] = r
        return r

    def get_reservation(self, reservation_id: UUID) -> Reservation | None:
        return self.reservations.get(reservation_id)

    def save_reservation(self, reservation: Reservation) -> None:
        self.reservations[reservation.id] = reservation
