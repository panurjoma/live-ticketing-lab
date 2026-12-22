from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import psycopg
import pytest
from psycopg import errors

from booking.adapters.sql.transaction import _backoff_seconds, run_in_transaction


class FakeConnection:
    def __init__(self) -> None:
        self.closed = False
        self.transactions = 0

    @contextmanager
    def transaction(self) -> Iterator[None]:
        self.transactions += 1
        yield

    def close(self) -> None:
        self.closed = True


def _runner(connection: FakeConnection) -> Any:
    return lambda: connection


def test_returns_the_result_and_closes_the_connection() -> None:
    connection = FakeConnection()

    result = run_in_transaction(_runner(connection), lambda conn: 42, sleep=lambda _: None)

    assert result == 42
    assert connection.closed
    assert connection.transactions == 1


def test_retries_serialization_failures_then_succeeds() -> None:
    calls: list[int] = []
    sleeps: list[float] = []

    def work(conn: psycopg.Connection[Any]) -> str:
        calls.append(1)
        if len(calls) < 3:
            raise errors.SerializationFailure("restart transaction")
        return "ok"

    result = run_in_transaction(
        _runner(FakeConnection()), work, max_attempts=5, sleep=sleeps.append
    )

    assert result == "ok"
    assert len(calls) == 3
    assert len(sleeps) == 2


def test_gives_up_after_max_attempts() -> None:
    def work(conn: psycopg.Connection[Any]) -> None:
        raise errors.SerializationFailure("restart transaction")

    with pytest.raises(errors.SerializationFailure):
        run_in_transaction(_runner(FakeConnection()), work, max_attempts=2, sleep=lambda _: None)


def test_other_errors_are_not_retried() -> None:
    calls: list[int] = []

    def work(conn: psycopg.Connection[Any]) -> None:
        calls.append(1)
        raise errors.UniqueViolation("duplicate")

    with pytest.raises(errors.UniqueViolation):
        run_in_transaction(_runner(FakeConnection()), work, sleep=lambda _: None)

    assert calls == [1]


def test_backoff_grows_exponentially_and_is_capped_with_jitter() -> None:
    no_jitter = lambda: 1.0  # noqa: E731
    assert _backoff_seconds(0, base=0.01, cap=1.0, jitter=no_jitter) == 0.01
    assert _backoff_seconds(3, base=0.01, cap=1.0, jitter=no_jitter) == 0.08
    assert _backoff_seconds(20, base=0.01, cap=1.0, jitter=no_jitter) == 1.0
    assert _backoff_seconds(3, base=0.01, cap=1.0, jitter=lambda: 0.5) == 0.04
