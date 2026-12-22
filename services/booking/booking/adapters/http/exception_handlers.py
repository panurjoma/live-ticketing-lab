from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from booking.domain.errors import ConcertNotFound, SoldOut


def _problem(*, status: int, title: str, detail: str) -> JSONResponse:
    """RFC 9457 problem details."""
    return JSONResponse(
        status_code=status,
        content={"type": "about:blank", "title": title, "status": status, "detail": detail},
        media_type="application/problem+json",
    )


def _sold_out(request: Request, exc: Any) -> JSONResponse:
    return _problem(status=409, title="Sold out", detail=f"No seats left for {exc}")


def _concert_not_found(request: Request, exc: Any) -> JSONResponse:
    return _problem(status=404, title="Concert not found", detail=str(exc))


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(SoldOut, _sold_out)
    app.add_exception_handler(ConcertNotFound, _concert_not_found)
