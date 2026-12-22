class DomainError(Exception):
    """Base class for every rule violation raised by the booking domain."""


class SoldOut(DomainError):
    """No seat is available to hold."""


class ReservationExpired(DomainError):
    """The hold ran out before it was confirmed."""


class InvalidTransition(DomainError):
    """The requested state change is not allowed from the current state."""


class InvariantViolation(DomainError):
    """A change would make the inventory counts inconsistent (for example oversell)."""


class ConcertNotFound(DomainError):
    """No inventory exists for the requested concert."""
