"""Integration tests: need `make up` (CockroachDB on localhost:26257, migrations applied)."""

import os
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from psycopg_pool import ConnectionPool

from booking.adapters.cockroach.reservation_store import CockroachReservationStore
from booking.domain.errors import SoldOut
from booking.domain.model import Concert, ReservationStatus

pytestmark = pytest.mark.integration
URL = os.environ.get(
    "BOOKING_CRDB_URL", "postgresql://root@localhost:26257/booking?sslmode=disable"
)
NOW = datetime(2026, 12, 23, 11, 0, tzinfo=UTC)


def test_hold_until_sold_out() -> None:
    with ConnectionPool(URL, min_size=1, max_size=2) as pool:
        store = CockroachReservationStore(pool)
        concert = Concert(uuid4(), "Night", NOW, capacity=2, price_cents=4500)
        store.add_concert(concert)

        first = store.hold_seat(concert.id, uuid4(), NOW)
        store.hold_seat(concert.id, uuid4(), NOW)
        with pytest.raises(SoldOut):
            store.hold_seat(concert.id, uuid4(), NOW)

        assert store.available(concert.id) == 0
        loaded = store.get_reservation(first.id)
        assert loaded is not None and loaded.status is ReservationStatus.HELD
