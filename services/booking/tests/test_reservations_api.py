from uuid import uuid4

from fakes import FixedClock, InMemoryReservationStore
from fastapi.testclient import TestClient

from booking.adapters.http.app import Dependencies, create_app
from booking.application.reserve import ReserveSeat


def client(store: InMemoryReservationStore) -> TestClient:
    deps = Dependencies(catalog=store, reserve=ReserveSeat(store, FixedClock()))
    return TestClient(create_app(deps))


def new_concert(api: TestClient, capacity: int) -> str:
    body = {
        "name": "Night",
        "starts_at": "2027-01-10T20:00:00Z",
        "capacity": capacity,
        "price_cents": 4500,
    }
    resp = api.post("/v1/concerts", json=body)
    assert resp.status_code == 201
    return str(resp.json()["id"])


def test_reserve_holds_a_seat_for_five_minutes() -> None:
    api = client(InMemoryReservationStore())
    concert_id = new_concert(api, capacity=2)

    resp = api.post("/v1/reservations", json={"concert_id": concert_id, "user_id": str(uuid4())})

    assert resp.status_code == 201
    assert resp.json()["status"] == "held"
    assert resp.json()["expires_at"].startswith("2026-12-23T11:05:00")
    assert api.get(f"/v1/concerts/{concert_id}").json()["available"] == 1


def test_sold_out_is_a_409_problem() -> None:
    api = client(InMemoryReservationStore())
    concert_id = new_concert(api, capacity=1)
    api.post("/v1/reservations", json={"concert_id": concert_id, "user_id": str(uuid4())})

    resp = api.post("/v1/reservations", json={"concert_id": concert_id, "user_id": str(uuid4())})

    assert resp.status_code == 409
    assert resp.headers["content-type"] == "application/problem+json"
    assert resp.json()["title"] == "Sold out"


def test_unknown_concert_is_a_404() -> None:
    api = client(InMemoryReservationStore())
    resp = api.post("/v1/reservations", json={"concert_id": str(uuid4()), "user_id": str(uuid4())})
    assert resp.status_code == 404
