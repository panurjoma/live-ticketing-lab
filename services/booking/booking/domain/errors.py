class DomainError(Exception):
    """A business rule was broken. Adapters map these to HTTP problem details."""


class SoldOut(DomainError):
    pass


class HoldExpired(DomainError):
    pass


class InvalidTransition(DomainError):
    pass
