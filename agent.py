import asyncio
import json
import os
import base64
import logging
from typing import Optional
from dataclasses import dataclass
from datetime import datetime
import websockets
from websockets.exceptions import ConnectionClosed
from dotenv import load_dotenv

load_dotenv()

# Logging konfigurieren
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class AppointmentSlot:
    name: str
    time: str
    phone: Optional[str] = None
    booked_at: datetime = None

    def __post_init__(self):
        if self.booked_at is None:
            self.booked_at = datetime.now()

class AppointmentManager:
    """Verwaltung der gebuchten Termine"""
    def __init__(self):
        self.appointments = []

    def book(self, name: str, time: str, phone: Optional[str] = None) -> dict:
        """Buche einen Termin"""
        slot = AppointmentSlot(name=name, time=time, phone=phone)
        self.appointments.append(slot)
        logger.info(f"Termin gebucht: {name} um {time}")
        return {
            "success": True,
            "message": f"Termin für {name} um {time} wurde erfolgreich gebucht.",
            "confirmation": f"Bestätigung: {name}, {time}"
        }

    def get_available_slots(self) -> list:
        """Gebe verfügbare Termine zurück"""
        return ["09:00", "10:00", "11:00", "14:00", "15:00", "16:00"]

class XAIVoiceAgent:
    """Production-ready xAI Voice Agent mit Error Handling"""

    MAX_RECONNECT_ATTEMPTS = 3
    RECONNECT_DELAY = 2  # seconds
    HEARTBEAT_INTERVAL = 30  # seconds

    def __init__(self, room_name: Optional[str] = None):
        self.api_key = os.getenv("XAI_API_KEY")
        if not self.api_key:
            raise ValueError("XAI_API_KEY environment variable not set")
        
        self.ws: Optional[websockets.WebSocketClientProtocol] = None
        self.room_name = room_name
        self.appointment_manager = AppointmentManager()
        self.reconnect_attempts = 0
        self.running = False
        
    async def connect(self) -> bool:
        """Verbinde zu xAI Voice Agent API mit Retry Logic"""
        url = "wss://api.x.ai/v1/realtime?model=grok-voice-think-fast-1.0"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        try:
            logger.info(f"Verbinde zu {url}...")
            self.ws = await websockets.connect(url, additional_headers=headers)
            logger.info("✓ WebSocket verbunden")
            
            # Warte auf Server Ready Signal
            response = json.loads(await self.ws.recv())
            if response.get("type") != "session.created":
                logger.warning(f"Unerwartete Antwort: {response}")
            
            # Konfiguriere Session
            await self._configure_session()
            
            self.reconnect_attempts = 0
            return True
            
        except Exception as e:
            logger.error(f"Verbindungsfehler: {e}")
            self.reconnect_attempts += 1
            return False

    async def _configure_session(self):
        """Konfiguriere xAI Session mit Tools"""
        config = {
            "type": "session.update",
            "session": {
                "voice": "ara",  # Deutsche Stimme
                "instructions": """Du bist ein professioneller deutscher Telesales-Agent für ein Beratungsunternehmen.
Deine Aufgaben:
1. Begrüße den Anrufer freundlich auf Deutsch
2. Stelle offene Fragen um die Bedürfnisse zu verstehen
3. Handle Einwände professionell
4. Buche Termine mit dem get_available_slots und book_appointment Tool
5. Bestätige am Ende den Termin

Stil: Natural, freundlich, professionell, keine Roboterantworten.""",
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": 0.5,
                    "silence_duration": 1000
                },
                "tools": [
                    {
                        "type": "function",
                        "function": {
                            "name": "book_appointment",
                            "description": "Buche einen Termin für einen Kunden",
                            "parameters": {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string", "description": "Name des Kunden"},
                                    "time": {"type": "string", "description": "Uhrzeit des Termins (HH:MM format)"},
                                    "phone": {"type": "string", "description": "Telefonnummer (optional)"}
                                },
                                "required": ["name", "time"]
                            }
                        }
                    },
                    {
                        "type": "function",
                        "function": {
                            "name": "get_available_slots",
                            "description": "Hole verfügbare Terminslots",
                            "parameters": {"type": "object", "properties": {}}
                        }
                    }
                ]
            }
        }
        
        await self.ws.send(json.dumps(config))
        logger.info("✓ Session konfiguriert")

    async def _execute_tool(self, tool_name: str, arguments: dict) -> str:
        """Führe Tool aus und gebe Ergebnis zurück"""
        try:
            if tool_name == "book_appointment":
                result = self.appointment_manager.book(
                    name=arguments.get("name"),
                    time=arguments.get("time"),
                    phone=arguments.get("phone")
                )
                return json.dumps(result)
            
            elif tool_name == "get_available_slots":
                slots = self.appointment_manager.get_available_slots()
                return json.dumps({"slots": slots})
            
            else:
                logger.warning(f"Unbekanntes Tool: {tool_name}")
                return json.dumps({"error": f"Unknown tool: {tool_name}"})
                
        except Exception as e:
            logger.error(f"Tool-Fehler: {e}")
            return json.dumps({"error": str(e)})

    async def process_message(self, event: dict):
        """Verarbeite WebSocket-Events"""
        event_type = event.get("type")
        
        try:
            if event_type == "response.function_call_arguments.delta":
                logger.info(f"Tool wird aufgerufen: {event.get('name')}")
            
            elif event_type == "response.function_call_arguments.done":
                tool_name = event.get("name")
                arguments = json.loads(event.get("arguments", "{}"))
                
                logger.info(f"Führe Tool aus: {tool_name} mit Args: {arguments}")
                tool_result = await self._execute_tool(tool_name, arguments)
                
                # Sende Tool-Ergebnis zurück
                await self.ws.send(json.dumps({
                    "type": "tool_result",
                    "tool_name": tool_name,
                    "result": tool_result
                }))
            
            elif event_type == "response.output_audio.delta":
                # Audio an LiveKit senden (wenn verbunden)
                audio_data = base64.b64decode(event.get("delta", ""))
                if self.room_name:
                    logger.debug(f"Audio-Chunk gesendet: {len(audio_data)} bytes")
            
            elif event_type == "response.transcript.delta":
                text = event.get("delta", "")
                logger.info(f"Agent: {text}")
            
            elif event_type == "user.transcript.delta":
                text = event.get("delta", "")
                logger.info(f"Benutzer: {text}")
            
            elif event_type == "error":
                logger.error(f"API-Fehler: {event.get('message')}")
        
        except Exception as e:
            logger.error(f"Fehler bei Event-Verarbeitung: {e}")

    async def run(self):
        """Hauptschleife mit Reconnection Logic"""
        self.running = True
        
        while self.running:
            try:
                if not self.ws or self.ws.closed:
                    if self.reconnect_attempts >= self.MAX_RECONNECT_ATTEMPTS:
                        logger.error("Max reconnection attempts reached")
                        break
                    
                    if not await self.connect():
                        await asyncio.sleep(self.RECONNECT_DELAY ** self.reconnect_attempts)
                        continue
                
                # Empfange Nachrichten
                async for message in self.ws:
                    try:
                        event = json.loads(message)
                        await self.process_message(event)
                    except json.JSONDecodeError:
                        logger.warning(f"Invalid JSON: {message}")
            
            except ConnectionClosed:
                logger.warning("WebSocket verbindung geschlossen")
                self.ws = None
                if self.running:
                    await asyncio.sleep(self.RECONNECT_DELAY)
            
            except Exception as e:
                logger.error(f"Unerwarteter Fehler: {e}")
                await asyncio.sleep(self.RECONNECT_DELAY)

    async def disconnect(self):
        """Trenne Verbindung"""
        self.running = False
        if self.ws:
            await self.ws.close()
        logger.info("Agent getrennt")

async def main():
    """Haupt-Entry Point"""
    agent = XAIVoiceAgent(room_name="telesales-room")
    
    try:
        await agent.run()
    except KeyboardInterrupt:
        logger.info("Agent manuell gestoppt")
    finally:
        await agent.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
