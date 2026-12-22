import os
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg

from booking.adapters.http.app import create_app
from booking.adapters.sql.cockroach import (
    CockroachInventories,
    CockroachReservations,
    apply_migrations,
)
from booking.application.reserve_seat import reserve_seat
from booking.domain.reservation import Reservation

COCKROACH_DSN = os.environ.get(
    "COCKROACH_DSN", "postgresql://root@cockroach:26257/defaultdb?sslmode=disable"
)
HOLD_SECONDS = int(os.environ.get("HOLD_SECONDS", "300"))


def _connect() -> psycopg.Connection[Any]:
    return psycopg.connect(COCKROACH_DSN, autocommit=True)


def _reserve(concert_id: str, buyer_id: str) -> Reservation:
    return reserve_seat(
        inventories=CockroachInventories(_connect),
        reservations=CockroachReservations(_connect),
        concert_id=concert_id,
        buyer_id=buyer_id,
        reservation_id=str(uuid.uuid4()),
        now=datetime.now(UTC),
        hold_for=timedelta(seconds=HOLD_SECONDS),
    )


apply_migrations(_connect)
app = create_app(reserve=_reserve)
