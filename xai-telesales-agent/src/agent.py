import asyncio
import base64
import json
import logging
import uuid
from datetime import datetime
from typing import Optional

import websockets
from websockets.exceptions import ConnectionClosed

from src.config import AppConfig
from src.database import CallRecord, get_db_manager
from src.monitoring import MonitoringManager, active_calls, call_counter, track_call, websocket_errors
from src.tools import ToolManager


logger = logging.getLogger(__name__)


class XAIVoiceAgent:
    MAX_RECONNECT_ATTEMPTS = 3
    RECONNECT_DELAY = 2

    def __init__(self, call_id: Optional[str] = None, room_name: Optional[str] = None):
        xai = AppConfig.xai()
        self._xai = xai
        self.api_key = xai.api_key
        if not self.api_key:
            raise ValueError("XAI_API_KEY not configured")

        self.call_id = call_id or str(uuid.uuid4())
        self.room_name = room_name
        self.ws: Optional[websockets.WebSocketClientProtocol] = None
        self.reconnect_attempts = 0
        self.running = False
        self.start_time: Optional[datetime] = None
        self.user_name: Optional[str] = None
        self.tool_manager = ToolManager()

        logger.info("Agent initialisiert: %s", self.call_id)

    async def connect(self) -> bool:
        url = f"{self._xai.ws_url}?model={self._xai.model}"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            self.ws = await asyncio.wait_for(
                websockets.connect(url, additional_headers=headers),
                timeout=self._xai.timeout,
            )

            self.reconnect_attempts = 0
            self.start_time = datetime.utcnow()
            active_calls.inc()
            return True
        except asyncio.TimeoutError:
            websocket_errors.labels(error_type="timeout").inc()
            return False
        except Exception as exc:
            websocket_errors.labels(error_type=type(exc).__name__).inc()
            self.reconnect_attempts += 1
            return False

    async def _configure_session(self) -> None:
        if not self.ws:
            return
        config = {
            "type": "session.update",
            "session": {
                "voice": self._xai.voice,
                "instructions": "Du bist ein professioneller deutscher Telesales-Agent. Buche Termine via Tools.",
                "tools": self.tool_manager.get_tool_definitions(),
            },
        }
        await self.ws.send(json.dumps(config))

    async def _execute_tool(self, tool_name: str, arguments: dict) -> str:
        return await self.tool_manager.execute_tool(tool_name, arguments)

    async def process_message(self, event: dict) -> None:
        event_type = event.get("type")
        if event_type == "response.function_call_arguments.done":
            tool_name = event.get("name")
            arguments = json.loads(event.get("arguments", "{}"))
            tool_result = await self._execute_tool(tool_name, arguments)
            if self.ws:
                await self.ws.send(
                    json.dumps({"type": "tool_result", "tool_name": tool_name, "result": tool_result})
                )
        elif event_type == "response.output_audio.delta":
            _ = base64.b64decode(event.get("delta", ""))
        elif event_type == "user.transcript.delta":
            text = event.get("delta", "")
            if "mein name ist" in text.lower() or "ich heiße" in text.lower():
                self.user_name = text
        elif event_type == "error":
            logger.error("API-Fehler: %s", event.get("message"))

    async def run(self) -> None:
        self.running = True
        while self.running:
            try:
                if not self.ws or self.ws.closed:
                    if self.reconnect_attempts >= self._xai.max_retries:
                        call_counter.labels(status="failed", outcome="max_retries").inc()
                        break
                    if not await self.connect():
                        await asyncio.sleep(self.RECONNECT_DELAY)
                        continue
                    await self._configure_session()

                assert self.ws is not None
                async for message in self.ws:
                    event = json.loads(message)
                    await self.process_message(event)
            except ConnectionClosed:
                self.ws = None
                websocket_errors.labels(error_type="connection_closed").inc()
                if self.running:
                    await asyncio.sleep(self.RECONNECT_DELAY)
            except Exception as exc:
                logger.error("Unerwarteter Fehler: %s", exc)
                websocket_errors.labels(error_type="unexpected").inc()
                await asyncio.sleep(self.RECONNECT_DELAY)

    async def disconnect(self) -> None:
        self.running = False
        if self.ws:
            await self.ws.close()

        try:
            duration = (datetime.utcnow() - self.start_time).total_seconds() if self.start_time else 0
            session = get_db_manager().get_session()
            session.add(
                CallRecord(
                    call_id=self.call_id,
                    customer_name=self.user_name,
                    duration_seconds=duration,
                    call_status="completed",
                )
            )
            session.commit()
            session.close()
        except Exception as exc:
            logger.error("Fehler beim Speichern des Call-Records: %s", exc)

        active_calls.dec()


@track_call
async def handle_call(call_id: str, room_name: Optional[str] = None) -> None:
    agent = XAIVoiceAgent(call_id=call_id, room_name=room_name)
    try:
        await agent.run()
    finally:
        await agent.disconnect()


async def main() -> None:
    AppConfig.validate()
    MonitoringManager.init()
    await handle_call(str(uuid.uuid4()))


if __name__ == "__main__":
    asyncio.run(main())
