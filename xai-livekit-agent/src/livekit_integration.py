import logging
import time
from dataclasses import dataclass
from typing import Optional

from .monitoring import websocket_reconnects


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LiveKitConfig:
    url: str
    api_key: Optional[str]
    api_secret: Optional[str]
    max_reconnect_attempts: int = 3
    reconnect_delay: float = 2.0


class LiveKitBridge:
    def __init__(self, config: LiveKitConfig) -> None:
        self.config = config
        self.connected = False

    def connect(self) -> None:
        attempts = 0
        while attempts <= self.config.max_reconnect_attempts:
            try:
                logger.info("Connecting to LiveKit at %s", self.config.url)
                self.connected = True
                return
            except Exception as exc:
                attempts += 1
                websocket_reconnects.inc()
                logger.warning("LiveKit connect failed (%s), attempt=%s", exc, attempts)
                time.sleep(self.config.reconnect_delay)
        raise RuntimeError("Failed to connect to LiveKit after retries")

    def disconnect(self) -> None:
        if self.connected:
            logger.info("Disconnecting from LiveKit")
        self.connected = False

