import pytest

from src.agent import XAIVoiceAgent


@pytest.mark.asyncio
async def test_agent_requires_api_key(sqlite_db_url: str) -> None:
    with pytest.raises(ValueError):
        XAIVoiceAgent()

