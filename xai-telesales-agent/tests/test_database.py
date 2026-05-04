from src.database import Appointment, get_db_manager


def test_database_roundtrip(sqlite_db_url: str, monkeypatch) -> None:
    monkeypatch.setenv("XAI_API_KEY", "test")
    session = get_db_manager().get_session()
    try:
        appt = Appointment(customer_name="Max", appointment_time="10:00", status="pending")
        session.add(appt)
        session.commit()
        assert appt.id is not None
    finally:
        session.close()
