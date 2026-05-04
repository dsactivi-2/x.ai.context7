import pytest

from src.tools import ToolManager


@pytest.mark.asyncio
async def test_book_appointment(sqlite_db_url: str, monkeypatch) -> None:
    monkeypatch.setenv("XAI_API_KEY", "test")
    result = ToolManager.book_appointment(
        customer_name="Max Mustermann",
        appointment_time="10:00",
        customer_phone="01234567890",
    )
    assert result["success"] is True
    assert "appointment_id" in result


@pytest.mark.asyncio
async def test_get_available_slots(sqlite_db_url: str, monkeypatch) -> None:
    monkeypatch.setenv("XAI_API_KEY", "test")
    result = ToolManager.get_available_slots()
    assert "available_slots" in result
    assert len(result["available_slots"]) > 0


@pytest.mark.asyncio
async def test_invalid_slot(sqlite_db_url: str, monkeypatch) -> None:
    monkeypatch.setenv("XAI_API_KEY", "test")
    result = ToolManager.book_appointment(customer_name="Max Mustermann", appointment_time="25:00")
    assert result["success"] is False
    assert "error" in result

