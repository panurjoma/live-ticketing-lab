-- Seat inventory and holds. Forward-only: never edit after it has been applied.
CREATE DATABASE IF NOT EXISTS booking;

CREATE TABLE IF NOT EXISTS booking.concerts (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        STRING NOT NULL,
    starts_at   TIMESTAMPTZ NOT NULL,
    capacity    INT NOT NULL CHECK (capacity > 0),
    price_cents INT NOT NULL CHECK (price_cents >= 0)
);

-- One row per concert. Every sale updates this row: it becomes the hot spot in #15 and #35.
CREATE TABLE IF NOT EXISTS booking.inventory (
    concert_id UUID PRIMARY KEY REFERENCES booking.concerts (id),
    capacity   INT NOT NULL,
    available  INT NOT NULL,
    version    INT NOT NULL DEFAULT 0
);

-- UUID keys spread inserts across ranges instead of piling onto the last one.
CREATE TABLE IF NOT EXISTS booking.reservations (
    id         UUID PRIMARY KEY,
    concert_id UUID NOT NULL REFERENCES booking.concerts (id),
    user_id    UUID NOT NULL,
    status     STRING NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    INDEX reservations_by_status_expiry (status, expires_at)
);
