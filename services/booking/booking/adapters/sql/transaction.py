import random
import time
from collections.abc import Callable
from typing import Any

import psycopg
from psycopg import errors

Connect = Callable[[], psycopg.Connection[Any]]


def run_in_transaction[T](
    connect: Connect,
    work: Callable[[psycopg.Connection[Any]], T],
    *,
    max_attempts: int = 5,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Run `work` in one transaction, retrying SQLSTATE 40001 (CockroachDB restarts)."""
    for attempt in range(max_attempts):
        connection = connect()
        try:
            with connection.transaction():
                return work(connection)
        except errors.SerializationFailure:
            if attempt == max_attempts - 1:
                raise
            sleep(_backoff_seconds(attempt))
        finally:
            connection.close()
    raise AssertionError("unreachable")


def _backoff_seconds(
    attempt: int,
    *,
    base: float = 0.01,
    cap: float = 1.0,
    jitter: Callable[[], float] = random.random,
) -> float:
    return min(cap, base * 2**attempt) * jitter()
