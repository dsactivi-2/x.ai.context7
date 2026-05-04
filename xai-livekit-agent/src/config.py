import os

from dotenv import load_dotenv


load_dotenv()


class Config:
    # xAI API
    XAI_API_KEY = os.getenv("XAI_API_KEY")
    XAI_BASE_URL = os.getenv("XAI_BASE_URL", "https://api.x.ai/v1")
    XAI_MODEL = os.getenv("XAI_MODEL", "grok-voice-think-fast-1.0")
    XAI_VOICE = os.getenv("XAI_VOICE", "ara")

    # LiveKit
    LIVEKIT_URL = os.getenv("LIVEKIT_URL", "ws://localhost:7880")
    LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY")
    LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET")

    # Database
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///appointments.db")

    # Monitoring
    PROMETHEUS_PORT = int(os.getenv("PROMETHEUS_PORT", "8000"))
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # Agent Config
    MAX_RECONNECT_ATTEMPTS = int(os.getenv("MAX_RECONNECT_ATTEMPTS", "3"))
    RECONNECT_DELAY = float(os.getenv("RECONNECT_DELAY", "2"))
    REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "30"))

    @staticmethod
    def validate() -> None:
        required = ["XAI_API_KEY"]
        for key in required:
            if not getattr(Config, key, None):
                raise ValueError(f"Missing required config: {key}")


def sqlite_path_from_database_url(database_url: str) -> str:
    if database_url.startswith("sqlite:///"):
        return database_url[len("sqlite:///") :]
    if database_url.startswith("sqlite://"):
        return database_url[len("sqlite://") :]
    raise ValueError("Only sqlite DATABASE_URL is supported for now (sqlite:///path.db)")

