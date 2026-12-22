"""Composition root: the only place that knows which adapter implements which port."""

import os

from psycopg_pool import ConnectionPool

from booking.adapters.clock import SystemClock
from booking.adapters.cockroach.reservation_store import CockroachReservationStore
from booking.adapters.http.app import Dependencies, create_app
from booking.adapters.telemetry import configure_telemetry
from booking.application.reserve import ReserveSeat

CRDB_URL = os.environ.get(
    "BOOKING_CRDB_URL", "postgresql://root@localhost:26257/booking?sslmode=disable"
)

configure_telemetry("booking")
_pool = ConnectionPool(CRDB_URL, min_size=1, max_size=20, open=False)
_store = CockroachReservationStore(_pool)
app = create_app(Dependencies(catalog=_store, reserve=ReserveSeat(_store, SystemClock())))
app.router.on_startup.append(_pool.open)
app.router.on_shutdown.append(_pool.close)
