-- No CHECK (held + sold <= capacity) on purpose: #14 must be able to show the oversell,
-- and #15 adds the guard.
CREATE TABLE concerts (
    id   STRING PRIMARY KEY,
    name STRING NOT NULL
);

CREATE TABLE inventory (
    concert_id STRING PRIMARY KEY REFERENCES concerts (id),
    capacity   INT NOT NULL,
    held       INT NOT NULL DEFAULT 0,
    sold       INT NOT NULL DEFAULT 0,
    version    INT NOT NULL DEFAULT 0
);

CREATE TABLE reservations (
    id         UUID PRIMARY KEY,
    concert_id STRING NOT NULL REFERENCES concerts (id),
    buyer_id   STRING NOT NULL,
    status     STRING NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL
);
