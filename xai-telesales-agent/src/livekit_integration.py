import asyncio
import logging
from typing import Optional

from livekit import api

from src.config import AppConfig


logger = logging.getLogger(__name__)


class LiveKitManager:
    def __init__(self) -> None:
        livekit = AppConfig.livekit()
        self.enabled = livekit.enabled
        self.client: Optional[api.LiveKitAPI] = None
        if self.enabled:
            self.client = api.LiveKitAPI(
                livekit.url,
                livekit.api_key,
                livekit.secret_key,
            )

    async def create_room(self, room_name: str):
        if not self.enabled or self.client is None:
            return None
        try:
            options = api.RoomOptions(max_participants=2, empty_timeout=300)
            room_info = await asyncio.to_thread(self.client.room.create, room_name, options)
            logger.info("LiveKit Room erstellt: %s", room_name)
            return room_info
        except Exception as exc:
            logger.error("Fehler beim Erstellen des Rooms: %s", exc)
            return None

    async def delete_room(self, room_name: str) -> bool:
        if not self.enabled or self.client is None:
            return True
        try:
            await asyncio.to_thread(self.client.room.delete, room_name)
            logger.info("LiveKit Room gelöscht: %s", room_name)
            return True
        except Exception as exc:
            logger.error("Fehler beim Löschen des Rooms: %s", exc)
            return False

    async def get_participants(self, room_name: str) -> list:
        if not self.enabled or self.client is None:
            return []
        try:
            participants = await asyncio.to_thread(self.client.room.list_participants, room_name)
            return participants
        except Exception as exc:
            logger.error("Fehler beim Abrufen der Teilnehmer: %s", exc)
            return []


livekit_manager = LiveKitManager()
