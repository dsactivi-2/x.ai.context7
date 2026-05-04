from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Dict, List, Optional

from src.database import Appointment, get_db_manager


logger = logging.getLogger(__name__)


class ToolManager:
    AVAILABLE_SLOTS = [
        "09:00",
        "09:30",
        "10:00",
        "10:30",
        "11:00",
        "11:30",
        "14:00",
        "14:30",
        "15:00",
        "15:30",
        "16:00",
        "16:30",
    ]

    @staticmethod
    def get_tool_definitions() -> List[Dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "book_appointment",
                    "description": "Buche einen Termin für einen Kunden",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "customer_name": {"type": "string", "description": "Name des Kunden"},
                            "appointment_time": {"type": "string", "description": "Uhrzeit (HH:MM)"},
                            "customer_phone": {"type": "string", "description": "Telefonnummer (optional)"},
                            "notes": {"type": "string", "description": "Notizen (optional)"},
                        },
                        "required": ["customer_name", "appointment_time"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_available_slots",
                    "description": "Hole die verfügbaren Terminslots",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "confirm_appointment",
                    "description": "Bestätige einen bereits gebuchten Termin",
                    "parameters": {
                        "type": "object",
                        "properties": {"appointment_id": {"type": "integer", "description": "Termin-ID"}},
                        "required": ["appointment_id"],
                    },
                },
            },
        ]

    @staticmethod
    def book_appointment(
        customer_name: str,
        appointment_time: str,
        customer_phone: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict:
        if appointment_time not in ToolManager.AVAILABLE_SLOTS:
            return {
                "success": False,
                "error": f"Ungültige Zeit. Verfügbare Zeiten: {', '.join(ToolManager.AVAILABLE_SLOTS)}",
            }

        session = get_db_manager().get_session()
        try:
            existing = (
                session.query(Appointment)
                .filter(Appointment.appointment_time == appointment_time, Appointment.status == "confirmed")
                .first()
            )
            if existing:
                return {
                    "success": False,
                    "error": f"Slot {appointment_time} ist bereits gebucht. Bitte wähle einen anderen Termin.",
                }

            appointment = Appointment(
                customer_name=customer_name,
                customer_phone=customer_phone,
                appointment_time=appointment_time,
                notes=notes,
                status="pending",
                updated_at=datetime.utcnow(),
            )
            session.add(appointment)
            session.commit()
            session.refresh(appointment)

            logger.info("Termin gebucht: %s um %s", customer_name, appointment_time)
            return {
                "success": True,
                "message": f"Termin für {customer_name} um {appointment_time} wurde gebucht.",
                "appointment_id": appointment.id,
                "confirmation": f"Bestätigung: {customer_name}, {appointment_time}",
            }
        except Exception as exc:
            session.rollback()
            logger.error("Fehler beim Buchen: %s", exc)
            return {"success": False, "error": str(exc)}
        finally:
            session.close()

    @staticmethod
    def get_available_slots() -> Dict:
        session = get_db_manager().get_session()
        try:
            booked = (
                session.query(Appointment.appointment_time)
                .filter(Appointment.status.in_(["confirmed", "pending"]))
                .all()
            )
            booked_times = [b[0] for b in booked]
            available = [s for s in ToolManager.AVAILABLE_SLOTS if s not in booked_times]
            return {"available_slots": available, "booked_slots": booked_times, "total_available": len(available)}
        except Exception as exc:
            logger.error("Fehler beim Abrufen von Slots: %s", exc)
            return {"available_slots": ToolManager.AVAILABLE_SLOTS}
        finally:
            session.close()

    @staticmethod
    def confirm_appointment(appointment_id: int) -> Dict:
        session = get_db_manager().get_session()
        try:
            appointment = session.query(Appointment).filter(Appointment.id == appointment_id).first()
            if not appointment:
                return {"success": False, "error": "Termin nicht gefunden"}

            appointment.status = "confirmed"
            appointment.confirmed_by_agent = True
            appointment.updated_at = datetime.utcnow()
            session.commit()

            logger.info("Termin %s bestätigt", appointment_id)
            return {
                "success": True,
                "message": f"Termin für {appointment.customer_name} um {appointment.appointment_time} wurde bestätigt.",
            }
        except Exception as exc:
            session.rollback()
            logger.error("Fehler beim Bestätigen: %s", exc)
            return {"success": False, "error": str(exc)}
        finally:
            session.close()

    @staticmethod
    async def execute_tool(tool_name: str, arguments: Dict) -> str:
        try:
            if tool_name == "book_appointment":
                result = ToolManager.book_appointment(
                    customer_name=arguments.get("customer_name"),
                    appointment_time=arguments.get("appointment_time"),
                    customer_phone=arguments.get("customer_phone"),
                    notes=arguments.get("notes"),
                )
            elif tool_name == "get_available_slots":
                result = ToolManager.get_available_slots()
            elif tool_name == "confirm_appointment":
                result = ToolManager.confirm_appointment(appointment_id=arguments.get("appointment_id"))
            else:
                result = {"error": f"Unknown tool: {tool_name}"}
            return json.dumps(result)
        except Exception as exc:
            logger.error("Tool-Fehler: %s", exc)
            return json.dumps({"error": str(exc)})
