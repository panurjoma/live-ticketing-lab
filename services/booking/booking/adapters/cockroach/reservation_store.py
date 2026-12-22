"""CockroachDB adapter for seat inventory and holds.

``hold_seat`` is deliberately naive: it reads the seat count in one statement and writes
it back in another, each in its own transaction. Two buyers can read the same count and
both write ``count - 1``, so seats are oversold. #14 proves it with a failing test and #15
fixes it. Do not fix it here.
"""

from datetime import datetime
from uuid import UUID

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from booking.domain.errors import SoldOut
from booking.domain.model import Concert, Reservation, ReservationStatus


class CockroachReservationStore:
    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    def add_concert(self, concert: Concert) -> None:
        with self._pool.connection() as conn, conn.transaction():
            conn.execute(
                "INSERT INTO concerts (id, name, starts_at, capacity, price_cents)"
                " VALUES (%s, %s, %s, %s, %s)",
                (
                    concert.id,
                    concert.name,
                    concert.starts_at,
                    concert.capacity,
                    concert.price_cents,
                ),
            )
            conn.execute(
                "INSERT INTO inventory (concert_id, capacity, available) VALUES (%s, %s, %s)",
                (concert.id, concert.capacity, concert.capacity),
            )

    def get_concert(self, concert_id: UUID) -> Concert | None:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT id, name, starts_at, capacity, price_cents FROM concerts WHERE id = %s",
                (concert_id,),
            ).fetchone()
        return Concert(*row) if row else None

    def available(self, concert_id: UUID) -> int:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT available FROM inventory WHERE concert_id = %s", (concert_id,)
            ).fetchone()
        return int(row[0]) if row else 0

    def hold_seat(self, concert_id: UUID, user_id: UUID, now: datetime) -> Reservation:
        with self._pool.connection() as conn:
            conn.autocommit = True
            # RACE: read here ...
            row = conn.execute(
                "SELECT available FROM inventory WHERE concert_id = %s", (concert_id,)
            ).fetchone()
            if row is None or row[0] <= 0:
                raise SoldOut(str(concert_id))
            # ... and another buyer can read the same value before we write it back.
            conn.execute(
                "UPDATE inventory SET available = %s, version = version + 1 WHERE concert_id = %s",
                (row[0] - 1, concert_id),
            )
            reservation = Reservation.hold(concert_id, user_id, now)
            self.save_reservation(reservation)
        return reservation

    def get_reservation(self, reservation_id: UUID) -> Reservation | None:
        with self._pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            row = cur.execute(
                "SELECT id, concert_id, user_id, status, expires_at FROM reservations"
                " WHERE id = %s",
                (reservation_id,),
            ).fetchone()
        if row is None:
            return None
        return Reservation(
            row["id"],
            row["concert_id"],
            row["user_id"],
            ReservationStatus(row["status"]),
            row["expires_at"],
        )

    def save_reservation(self, reservation: Reservation) -> None:
        with self._pool.connection() as conn, conn.transaction():
            conn.execute(
                "UPSERT INTO reservations (id, concert_id, user_id, status, expires_at)"
                " VALUES (%s, %s, %s, %s, %s)",
                (
                    reservation.id,
                    reservation.concert_id,
                    reservation.user_id,
                    str(reservation.status),
                    reservation.expires_at,
                ),
            )
