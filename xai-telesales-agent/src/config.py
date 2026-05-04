import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class DatabaseConfig:
    url: str = os.getenv("DATABASE_URL", "sqlite:///./telesales.db")
    echo: bool = os.getenv("DB_ECHO", "false").lower() == "true"
    pool_size: int = int(os.getenv("DB_POOL_SIZE", "10"))
    max_overflow: int = int(os.getenv("DB_MAX_OVERFLOW", "20"))


@dataclass
class XAIConfig:
    api_key: str = os.getenv("XAI_API_KEY", "")
    model: str = os.getenv("XAI_MODEL", "grok-voice-think-fast-1.0")
    voice: str = os.getenv("XAI_VOICE", "ara")
    ws_url: str = os.getenv("XAI_WS_URL", "wss://api.x.ai/v1/realtime")
    max_retries: int = int(os.getenv("XAI_MAX_RETRIES", "3"))
    timeout: int = int(os.getenv("XAI_TIMEOUT", "30"))


@dataclass
class LiveKitConfig:
    url: str = os.getenv("LIVEKIT_URL", "")
    api_key: str = os.getenv("LIVEKIT_API_KEY", "")
    secret_key: str = os.getenv("LIVEKIT_SECRET_KEY", "")
    enabled: bool = os.getenv("LIVEKIT_ENABLED", "false").lower() == "true"


@dataclass
class MonitoringConfig:
    prometheus_enabled: bool = os.getenv("PROMETHEUS_ENABLED", "true").lower() == "true"
    prometheus_port: int = int(os.getenv("PROMETHEUS_PORT", "8000"))
    sentry_dsn: Optional[str] = os.getenv("SENTRY_DSN")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


class AppConfig:
    @staticmethod
    def db() -> DatabaseConfig:
        return DatabaseConfig()

    @staticmethod
    def xai() -> XAIConfig:
        return XAIConfig()

    @staticmethod
    def livekit() -> LiveKitConfig:
        return LiveKitConfig()

    @staticmethod
    def monitoring() -> MonitoringConfig:
        return MonitoringConfig()

    @staticmethod
    def environment() -> str:
        return os.getenv("ENVIRONMENT", "development")

    @staticmethod
    def debug() -> bool:
        return AppConfig.environment() == "development"

    @staticmethod
    def validate() -> None:
        xai = AppConfig.xai()
        livekit = AppConfig.livekit()
        if not xai.api_key:
            raise ValueError("XAI_API_KEY not set")
        if livekit.enabled and not livekit.api_key:
            raise ValueError("LIVEKIT enabled but LIVEKIT_API_KEY not set")
