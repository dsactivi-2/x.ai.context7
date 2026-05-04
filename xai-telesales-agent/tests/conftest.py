import os
import tempfile

import pytest


@pytest.fixture()
def sqlite_db_url(monkeypatch) -> str:
    fd, path = tempfile.mkstemp(prefix="telesales_", suffix=".db")
    os.close(fd)
    url = f"sqlite:///{path}"
    monkeypatch.setenv("DATABASE_URL", url)
    return url

