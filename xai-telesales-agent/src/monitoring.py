import logging
import time
from functools import wraps
from typing import Any, Awaitable, Callable, Optional, TypeVar

import sentry_sdk
from prometheus_client import Counter, Gauge, Histogram, start_http_server

from src.config import AppConfig


logger = logging.getLogger(__name__)


call_counter = Counter("xai_agent_calls_total", "Gesamtanzahl der Anrufe", ["status", "outcome"])
call_duration = Histogram(
    "xai_agent_call_duration_seconds",
    "Anrufdauer in Sekunden",
    buckets=(5, 10, 30, 60, 120, 300, 600),
)
appointment_bookings = Counter("xai_agent_appointments_booked_total", "Gesamtanzahl gebuchter Termine")
active_calls = Gauge("xai_agent_active_calls", "Anzahl aktiver Anrufe")
tool_executions = Counter(
    "xai_agent_tool_executions_total",
    "Gesamtanzahl Tool-Ausführungen",
    ["tool_name", "status"],
)
websocket_errors = Counter(
    "xai_agent_websocket_errors_total",
    "Gesamtanzahl WebSocket-Fehler",
    ["error_type"],
)


class MonitoringManager:
    @staticmethod
    def init() -> None:
        monitoring = AppConfig.monitoring()
        if monitoring.prometheus_enabled:
            start_http_server(monitoring.prometheus_port)
            logger.info("Prometheus gestartet auf Port %s", monitoring.prometheus_port)

        if monitoring.sentry_dsn:
            sentry_sdk.init(monitoring.sentry_dsn)
            logger.info("Sentry initialisiert")


F = TypeVar("F", bound=Callable[..., Awaitable[Any]])


def track_call(func: F) -> F:
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        active_calls.inc()
        status = "success"
        try:
            return await func(*args, **kwargs)
        except Exception as exc:
            status = "error"
            logger.error("Fehler in %s: %s", func.__name__, exc)
            raise
        finally:
            duration = time.time() - start_time
            call_duration.observe(duration)
            call_counter.labels(status=status, outcome="completed").inc()
            active_calls.dec()

    return wrapper  # type: ignore[return-value]


def track_tool(func: F) -> F:
    @wraps(func)
    async def wrapper(tool_name: str, *args, **kwargs):
        try:
            result = await func(tool_name, *args, **kwargs)
            tool_executions.labels(tool_name=tool_name, status="success").inc()
            if tool_name == "book_appointment":
                appointment_bookings.inc()
            return result
        except Exception:
            tool_executions.labels(tool_name=tool_name, status="error").inc()
            raise

    return wrapper  # type: ignore[return-value]
