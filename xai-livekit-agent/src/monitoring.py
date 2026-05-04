import logging
import time
from functools import wraps
from typing import Callable, TypeVar

from prometheus_client import Counter, Gauge, Histogram, start_http_server


call_counter = Counter("xai_calls_total", "Total calls", ["status"])
call_duration = Histogram("xai_call_duration_seconds", "Call duration in seconds")
active_calls = Gauge("xai_active_calls", "Number of active calls")
appointments_booked = Counter("appointments_booked_total", "Total appointments booked")
tool_calls = Counter("tool_calls_total", "Tool function calls", ["tool_name", "status"])
websocket_reconnects = Counter("websocket_reconnects_total", "WebSocket reconnects")
errors = Counter("errors_total", "Total errors", ["type"])


def setup_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def start_metrics_server(port: int) -> None:
    start_http_server(port)


F = TypeVar("F", bound=Callable[..., object])


def measure_tool(tool_name: str) -> Callable[[F], F]:
    def decorator(fn: F) -> F:
        @wraps(fn)
        def wrapper(*args, **kwargs):
            start = time.perf_counter()
            try:
                result = fn(*args, **kwargs)
                tool_calls.labels(tool_name=tool_name, status="ok").inc()
                return result
            except Exception:
                tool_calls.labels(tool_name=tool_name, status="error").inc()
                errors.labels(type=f"tool:{tool_name}").inc()
                raise
            finally:
                _ = time.perf_counter() - start

        return wrapper  # type: ignore[return-value]

    return decorator

