import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from .appointment_manager import Appointment, AppointmentDatabase
from .config import Config, sqlite_path_from_database_url
from .livekit_integration import LiveKitBridge, LiveKitConfig
from .monitoring import appointments_booked


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AgentResponse:
    text: str
    data: Optional[dict] = None


class XaiLiveKitAgent:
    def __init__(self) -> None:
        db_path = sqlite_path_from_database_url(Config.DATABASE_URL)
        self.db = AppointmentDatabase(db_path=db_path)
        self.livekit = LiveKitBridge(
            LiveKitConfig(
                url=Config.LIVEKIT_URL,
                api_key=Config.LIVEKIT_API_KEY,
                api_secret=Config.LIVEKIT_API_SECRET,
                max_reconnect_attempts=Config.MAX_RECONNECT_ATTEMPTS,
                reconnect_delay=Config.RECONNECT_DELAY,
            )
        )

    def handle_text(self, text: str) -> AgentResponse:
        text_stripped = (text or "").strip()
        if not text_stripped:
            return AgentResponse(text="Bitte gib eine Anfrage ein.")

        if text_stripped.lower().startswith("termin:"):
            # Format: "termin: Name; Uhrzeit; optional Telefon; optional Email; optional Notiz"
            parts = [p.strip() for p in text_stripped[6:].split(";")]
            if len(parts) < 2:
                return AgentResponse(text="Format: termin: Name; Zeit; optional Telefon; optional Email; optional Notiz")

            name = parts[0]
            time_value = parts[1]
            phone = parts[2] if len(parts) >= 3 and parts[2] else None
            email = parts[3] if len(parts) >= 4 and parts[3] else None
            notes = parts[4] if len(parts) >= 5 and parts[4] else None

            appt = Appointment(
                name=name,
                time=time_value,
                phone=phone,
                email=email,
                notes=notes,
                booked_at=datetime.now(),
            )
            result = self.db.book_appointment(appt)
            if result.get("success"):
                appointments_booked.inc()
            return AgentResponse(text=result.get("message", "OK"), data=result)

        return AgentResponse(text=f"Echo: {text_stripped}")

    def start(self) -> None:
        logger.info("Starting agent")
        self.livekit.connect()

    def stop(self) -> None:
        logger.info("Stopping agent")
        self.livekit.disconnect()

