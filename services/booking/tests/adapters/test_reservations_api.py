from datetime import UTC, datetime

from fastapi.testclient import TestClient

from booking.adapters.http.app import create_app
from booking.domain.errors import ConcertNotFound, SoldOut
from booking.domain.reservation import Reservation, ReservationStatus

EXPIRES = datetime(2026, 12, 23, 10, 5, tzinfo=UTC)


def _ok(concert_id: str, buyer_id: str) -> Reservation:
    return Reservation(
        reservation_id="r1",
        concert_id=concert_id,
        buyer_id=buyer_id,
        status=ReservationStatus.HELD,
        expires_at=EXPIRES,
    )


def _sold_out(concert_id: str, buyer_id: str) -> Reservation:
    raise SoldOut(concert_id)


def _unknown(concert_id: str, buyer_id: str) -> Reservation:
    raise ConcertNotFound(concert_id)


def test_post_reservation_returns_201_with_the_hold() -> None:
    client = TestClient(create_app(reserve=_ok))

    response = client.post("/v1/reservations", json={"concert_id": "c1", "buyer_id": "b1"})

    assert response.status_code == 201
    assert response.json() == {
        "reservation_id": "r1",
        "concert_id": "c1",
        "buyer_id": "b1",
        "status": "held",
        "expires_at": "2026-12-23T10:05:00Z",
    }


def test_sold_out_is_a_409_problem_details() -> None:
    client = TestClient(create_app(reserve=_sold_out))

    response = client.post("/v1/reservations", json={"concert_id": "c1", "buyer_id": "b1"})

    assert response.status_code == 409
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["title"] == "Sold out"


def test_unknown_concert_is_a_404_problem_details() -> None:
    client = TestClient(create_app(reserve=_unknown))

    response = client.post("/v1/reservations", json={"concert_id": "nope", "buyer_id": "b1"})

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"


def test_missing_fields_are_rejected_with_422() -> None:
    client = TestClient(create_app(reserve=_ok))

    assert client.post("/v1/reservations", json={"concert_id": "c1"}).status_code == 422
