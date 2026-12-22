import os
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg
import pytest

from booking.adapters.sql.cockroach import (
    CockroachInventories,
    CockroachReservations,
    apply_migrations,
)
from booking.application.reserve_seat import reserve_seat
from booking.domain.errors import ConcertNotFound, SoldOut
from booking.domain.inventory import SeatInventory

pytestmark = pytest.mark.integration

DSN = os.environ.get("COCKROACH_DSN", "postgresql://root@localhost:26257/defaultdb?sslmode=disable")


def _connect() -> psycopg.Connection[Any]:
    return psycopg.connect(DSN, autocommit=True)


@pytest.fixture(scope="module", autouse=True)
def _migrated() -> None:
    apply_migrations(_connect)


@pytest.fixture
def concert_id() -> Iterator[str]:
    concert = f"concert-{uuid.uuid4()}"
    with _connect() as conn:
        conn.execute("INSERT INTO concerts (id, name) VALUES (%s, 'Test')", (concert,))
    yield concert


def test_inventory_round_trip(concert_id: str) -> None:
    inventories = CockroachInventories(_connect)
    inventories.save(SeatInventory(concert_id=concert_id, capacity=3, held=1, sold=1))

    assert inventories.get(concert_id) == SeatInventory(
        concert_id=concert_id, capacity=3, held=1, sold=1
    )


def test_unknown_concert_raises_concert_not_found() -> None:
    with pytest.raises(ConcertNotFound):
        CockroachInventories(_connect).get("does-not-exist")


def test_reserve_seat_end_to_end_until_sold_out(concert_id: str) -> None:
    inventories = CockroachInventories(_connect)
    reservations = CockroachReservations(_connect)
    inventories.save(SeatInventory(concert_id=concert_id, capacity=1))
    now = datetime.now(UTC)

    reservation = reserve_seat(
        inventories=inventories,
        reservations=reservations,
        concert_id=concert_id,
        buyer_id="b1",
        reservation_id=str(uuid.uuid4()),
        now=now,
        hold_for=timedelta(minutes=5),
    )

    stored = reservations.get(reservation.reservation_id)
    assert stored.status == reservation.status
    assert stored.expires_at == reservation.expires_at
    assert inventories.get(concert_id).held == 1
    with pytest.raises(SoldOut):
        reserve_seat(
            inventories=inventories,
            reservations=reservations,
            concert_id=concert_id,
            buyer_id="b2",
            reservation_id=str(uuid.uuid4()),
            now=now,
            hold_for=timedelta(minutes=5),
        )
