# Read-then-write race (the naive reservation)

Issue #8. Code: `adapters/cockroach/reservation_store.py`, schema `infra/cockroach/migrations/001_reservations.sql`.

**What the code does.** `hold_seat` runs `SELECT available` and then, in a separate statement, `UPDATE inventory SET available = <value read> - 1`. Each statement commits on its own (autocommit).

**The race.** Two buyers, one seat left:

| Time | Buyer A | Buyer B |
|---|---|---|
| t1 | reads `available = 1` | |
| t2 | | reads `available = 1` |
| t3 | writes `available = 0`, creates hold | |
| t4 | | writes `available = 0`, creates hold |

Both get a hold for the same last seat: a *lost update*. The counter says 0, but two reservations exist. Under 5,000 buyers this oversells by many seats (#14 measures how many).

**Why it is kept on purpose.** Test-driven: #14 writes the failing concurrency test against this code, #15 makes it pass. Seeing the failure first is the point.

**Why autocommit matters here.** CockroachDB runs every transaction at SERIALIZABLE. If the read and the write were in *one* transaction, CockroachDB would detect the conflict and abort one buyer with SQLSTATE `40001`, so it would not oversell, but the client would need to retry. Splitting them into two transactions removes that protection, which is the bug most real code has when it reads a value into application memory and writes it back later.

**Other details.**
- UUID primary keys spread inserts across ranges; a sequential key would make every insert hit the same range.
- `inventory` has one row per concert: every sale writes it, which makes it a hot row (#15, #35).
- Migrations run in the `cockroach-migrate` one-shot container before booking starts.

**Interview angle: spot the race and prove it.** Point at the gap between read and write. Prove it with many concurrent requests against a real database (threads, not mocks), asserting `reservations == capacity`, and run it repeatedly; a single sequential test will always pass.
