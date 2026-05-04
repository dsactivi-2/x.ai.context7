import signal
import time

from .agent import XaiLiveKitAgent
from .config import Config
from .monitoring import setup_logging, start_metrics_server


def main() -> None:
    setup_logging(Config.LOG_LEVEL)
    start_metrics_server(Config.PROMETHEUS_PORT)

    agent = XaiLiveKitAgent()
    agent.start()

    stop_requested = {"stop": False}

    def _handle_sig(_signum, _frame):
        stop_requested["stop"] = True

    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    while not stop_requested["stop"]:
        time.sleep(1)

    agent.stop()


if __name__ == "__main__":
    main()

