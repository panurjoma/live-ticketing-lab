# Booking domain model

Issue #7. Code: `services/booking/booking/domain/`, ports in `application/ports.py`.

**Entities.**
- `SeatInventory`: seats left for a concert. Invariant `0 <= available <= capacity`. `version` grows on every change, ready for optimistic locking (#16).
- `Reservation`: a *hold* on one seat with an expiry. States: `HELD -> CONFIRMED | EXPIRED | RELEASED`. Finished reservations never change again.
- `Order`: created only from a confirmed reservation, with the payment id.
- `OrderPlaced`: the domain event written to the outbox with the order (#10). It has `event_id`, `event_type` and `schema_version` so consumers can deduplicate and evolve.

**Why a hold, not an immediate sale?** Payment is slow and can fail. Holding a seat for a few minutes keeps it from being sold twice while payment runs, and the expiry guarantees seats come back if the buyer disappears (#19).

**Ports.** `ReservationStore` (CockroachDB, #8), `PaymentGateway` (mock, #9), `OrderStore` (PostgreSQL + outbox, #10), `Clock` (tests control time). The domain imports none of them; adapters implement them.

**Interview angle: where should "never oversell" be enforced?** In both places, for different reasons. The domain states the rule (`take_one` raises `SoldOut`) and makes it testable in milliseconds. But two processes each load `available = 1` and both pass the check, so only the database can enforce it under concurrency: an atomic conditional update or a constraint (#14 proves the race, #15 fixes it). The domain rule documents intent; the database guarantees it.
