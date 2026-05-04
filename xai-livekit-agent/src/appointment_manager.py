import logging
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import List, Optional


logger = logging.getLogger(__name__)


@dataclass
class Appointment:
    id: Optional[int] = None
    name: str = ""
    time: str = ""
    phone: Optional[str] = None
    email: Optional[str] = None
    notes: Optional[str] = None
    booked_at: Optional[datetime] = None
    status: str = "confirmed"  # confirmed, completed, cancelled
    call_duration: float = 0.0
    call_recording: Optional[str] = None

    def __post_init__(self) -> None:
        if self.booked_at is None:
            self.booked_at = datetime.now()

    def to_dict(self) -> dict:
        data = asdict(self)
        data["booked_at"] = self.booked_at.isoformat() if self.booked_at else None
        return data


class AppointmentDatabase:
    def __init__(self, db_path: str = "appointments.db") -> None:
        self.db_path = db_path
        self.init_db()

    def init_db(self) -> None:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS appointments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    time TEXT NOT NULL,
                    phone TEXT,
                    email TEXT,
                    notes TEXT,
                    booked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'confirmed',
                    call_duration REAL DEFAULT 0,
                    call_recording TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_appointments_status
                ON appointments(status)
                """
            )
            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_appointments_booked_at
                ON appointments(booked_at)
                """
            )

            conn.commit()
            conn.close()
            logger.info("Database initialized")
        except Exception as exc:
            logger.error("Database initialization error: %s", exc)
            raise

    def book_appointment(self, appointment: Appointment) -> dict:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute(
                """
                INSERT INTO appointments
                (name, time, phone, email, notes, status, booked_at, call_duration, call_recording)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    appointment.name,
                    appointment.time,
                    appointment.phone,
                    appointment.email,
                    appointment.notes,
                    appointment.status,
                    appointment.booked_at.isoformat() if appointment.booked_at else None,
                    appointment.call_duration,
                    appointment.call_recording,
                ),
            )

            conn.commit()
            appointment_id = int(cursor.lastrowid)
            conn.close()

            logger.info("Appointment booked: %s at %s", appointment.name, appointment.time)
            return {
                "success": True,
                "message": f"Termin für {appointment.name} um {appointment.time} gebucht",
                "id": appointment_id,
                "confirmation": f"Bestätigung #{appointment_id}: {appointment.name}, {appointment.time}",
            }
        except Exception as exc:
            logger.error("Booking error: %s", exc)
            return {"success": False, "message": f"Fehler beim Buchen: {str(exc)}"}

    def get_available_slots(self, date: Optional[str] = None) -> List[str]:
        _ = date
        return ["09:00", "10:00", "11:00", "14:00", "15:00", "16:00"]

    def get_appointments(self, status: str = "confirmed", limit: int = 10) -> List[dict]:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT * FROM appointments
                WHERE status = ?
                ORDER BY booked_at DESC
                LIMIT ?
                """,
                (status, limit),
            )

            columns = [description[0] for description in cursor.description]
            results: List[dict] = []
            for row in cursor.fetchall():
                results.append(dict(zip(columns, row)))

            conn.close()
            return results
        except Exception as exc:
            logger.error("Query error: %s", exc)
            return []

    def update_appointment(self, appointment_id: int, **kwargs) -> bool:
        if not kwargs:
            return True
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            updates = ", ".join([f"{key} = ?" for key in kwargs.keys()])
            values = list(kwargs.values()) + [appointment_id]

            cursor.execute(
                f"""
                UPDATE appointments
                SET {updates}, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                values,
            )

            conn.commit()
            conn.close()
            return True
        except Exception as exc:
            logger.error("Update error: %s", exc)
            return False

