FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY services/booking/booking ./booking
EXPOSE 8000
CMD ["uv", "run", "--no-sync", "uvicorn", "booking.main:app", "--host", "0.0.0.0", "--port", "8000"]
