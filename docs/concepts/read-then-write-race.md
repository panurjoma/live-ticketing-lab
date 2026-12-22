# Read-then-write race (issue #8)

`reserve_seat` does: read the inventory, decide in memory (`hold_seat`), write it back. The domain rule is correct on its own, but the database is not part of the decision.

## The race
Two buyers, one seat left (`held = 0`, `sold = 0`, `capacity = 1`):
1. A reads `available = 1`. B reads `available = 1`.
2. A saves `held = 1`. B saves `held = 1` (it overwrites A's write; it does not add to it).
3. Both get a reservation. One seat, two holds: oversold, and the counts do not show it.

The comment in `application/reserve_seat.py` marks the spot. The schema has no `CHECK (held + sold <= capacity)` and `save` writes without checking `version`, both on purpose.

## How to prove it exists
Run many concurrent requests against the last seat and count the holds against `capacity`. That is issue #14. Do not rely on reading the code alone.

## Why CockroachDB does not save us here
SERIALIZABLE only protects statements inside one transaction. Here the read and the write are separate transactions (and so are the two saves), so nothing links them. The `40001` retry wrapper only helps when a transaction itself conflicts.

## Fixes later
Atomic `UPDATE ... WHERE held + sold < capacity` (#15), a `version` column (#16), and one transaction for the whole use case.
