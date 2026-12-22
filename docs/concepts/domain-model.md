# Domain model: aggregates, invariants and state machines (issue #7)

## The model
- `SeatInventory` is the aggregate that protects the invariant `held + sold <= capacity`. Its constructor rejects any counts that break it, so an invalid inventory cannot exist.
- `Reservation` is a state machine: `HELD` is the only state that can change, to `CONFIRMED`, `EXPIRED` or `RELEASED`.
- `Order` is a second state machine: `CONFIRMED` to `REFUNDED`. An order exists only for a confirmed reservation (the plan writes the order after payment succeeds).
- Functions are pure: they take the current state and the time (`now`) and return the new state, or raise a `DomainError`. Tests need no clock, database or framework.
- Ports (`InventoryRepository`, `ReservationRepository`, `OrderRepository`, `PaymentGateway`) are `typing.Protocol` classes. Adapters implement them in later issues.

## Rules covered by tests
No hold when sold out; a hold expires at `expires_at` (the boundary instant is already too late); an expired hold cannot be confirmed; every other illegal transition raises `InvalidTransition`.

## Interview question: where is "never oversell" enforced, in code or in the database?
In both, for different reasons.
- **Code (domain):** states the rule in one place, gives fast tests and clear errors. It cannot protect against two requests running at once, because each reads the same inventory before either writes.
- **Database:** only the database sees every concurrent writer. A serializable transaction or a constraint (for example `CHECK (held + sold <= capacity)`, or a compare-and-set on a version) is the final guard that makes oversell impossible.
- The domain explains and tests the rule. The database enforces it under concurrency. Issue #8 is deliberately naive, #14 proves it breaks, and #15 fixes it in CockroachDB.
