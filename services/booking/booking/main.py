from booking.adapters.http.app import create_app
from booking.adapters.telemetry import configure_telemetry

configure_telemetry("booking")
app = create_app()
