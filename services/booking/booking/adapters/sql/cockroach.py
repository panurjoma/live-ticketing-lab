from pathlib import Path
from typing import Any

import psycopg

from booking.adapters.sql.transaction import Connect, run_in_transaction
from booking.domain.errors import ConcertNotFound
from booking.domain.inventory import SeatInventory
from booking.domain.reservation import Reservation, ReservationStatus

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


class CockroachInventories:
    def __init__(self, connect: Connect) -> None:
        self._connect = connect

    def get(self, concert_id: str) -> SeatInventory:
        def work(conn: psycopg.Connection[Any]) -> SeatInventory:
            row = conn.execute(
                "SELECT capacity, held, sold FROM inventory WHERE concert_id = %s",
                (concert_id,),
            ).fetchone()
            if row is None:
                raise ConcertNotFound(concert_id)
            capacity, held, sold = row
            return SeatInventory(concert_id=concert_id, capacity=capacity, held=held, sold=sold)

        return run_in_transaction(self._connect, work)

    def save(self, inventory: SeatInventory) -> None:
        def work(conn: psycopg.Connection[Any]) -> None:
            conn.execute(
                """
                INSERT INTO inventory (concert_id, capacity, held, sold)
                VALUES (%(concert_id)s, %(capacity)s, %(held)s, %(sold)s)
                ON CONFLICT (concert_id) DO UPDATE
                SET capacity = excluded.capacity,
                    held = excluded.held,
                    sold = excluded.sold,
                    version = inventory.version + 1
                """,
                {
                    "concert_id": inventory.concert_id,
                    "capacity": inventory.capacity,
                    "held": inventory.held,
                    "sold": inventory.sold,
                },
            )

        run_in_transaction(self._connect, work)


class CockroachReservations:
    def __init__(self, connect: Connect) -> None:
        self._connect = connect

    def get(self, reservation_id: str) -> Reservation:
        def work(conn: psycopg.Connection[Any]) -> Reservation:
            row = conn.execute(
                "SELECT concert_id, buyer_id, status, expires_at FROM reservations WHERE id = %s",
                (reservation_id,),
            ).fetchone()
            if row is None:
                raise KeyError(reservation_id)
            concert_id, buyer_id, status, expires_at = row
            return Reservation(
                reservation_id=reservation_id,
                concert_id=concert_id,
                buyer_id=buyer_id,
                status=ReservationStatus(status),
                expires_at=expires_at,
            )

        return run_in_transaction(self._connect, work)

    def save(self, reservation: Reservation) -> None:
        def work(conn: psycopg.Connection[Any]) -> None:
            conn.execute(
                """
                INSERT INTO reservations (id, concert_id, buyer_id, status, expires_at)
                VALUES (%(id)s, %(concert_id)s, %(buyer_id)s, %(status)s, %(expires_at)s)
                ON CONFLICT (id) DO UPDATE SET status = excluded.status
                """,
                {
                    "id": reservation.reservation_id,
                    "concert_id": reservation.concert_id,
                    "buyer_id": reservation.buyer_id,
                    "status": reservation.status.value,
                    "expires_at": reservation.expires_at,
                },
            )

        run_in_transaction(self._connect, work)


def apply_migrations(connect: Connect, *, directory: Path = MIGRATIONS_DIR) -> list[str]:
    """Apply, in name order, the migration files not yet recorded. Forward-only."""

    def work(conn: psycopg.Connection[Any]) -> list[str]:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations "
            "(name STRING PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"
        )
        done = {row[0] for row in conn.execute("SELECT name FROM schema_migrations")}
        applied: list[str] = []
        for path in sorted(directory.glob("*.sql")):
            if path.name in done:
                continue
            conn.execute(path.read_text())
            conn.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (path.name,))
            applied.append(path.name)
        return applied

    return run_in_transaction(connect, work)
