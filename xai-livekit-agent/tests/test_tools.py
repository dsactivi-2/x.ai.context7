from src.appointment_manager import Appointment, AppointmentDatabase


def test_appointment_db_book(sqlite_path: str) -> None:
    db = AppointmentDatabase(db_path=sqlite_path)
    result = db.book_appointment(Appointment(name="Max", time="10:00", phone="+49123"))
    assert result["success"] is True

