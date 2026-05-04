from src.agent import XaiLiveKitAgent
from src.config import Config


def test_agent_echo(monkeypatch, sqlite_path: str) -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{sqlite_path}")
    monkeypatch.setenv("XAI_API_KEY", "test")
    Config.DATABASE_URL = f"sqlite:///{sqlite_path}"
    Config.XAI_API_KEY = "test"

    agent = XaiLiveKitAgent()
    resp = agent.handle_text("Hallo")
    assert "Echo:" in resp.text


def test_agent_create_appointment(monkeypatch, sqlite_path: str) -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{sqlite_path}")
    monkeypatch.setenv("XAI_API_KEY", "test")
    Config.DATABASE_URL = f"sqlite:///{sqlite_path}"
    Config.XAI_API_KEY = "test"

    agent = XaiLiveKitAgent()
    resp = agent.handle_text("termin: Max; 10:00; +49123; max@example.com; Test")
    assert "Termin" in resp.text
    assert resp.data is not None
    assert resp.data.get("success") is True

