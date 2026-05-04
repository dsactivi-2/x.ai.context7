import os
import tempfile

import pytest


@pytest.fixture()
def sqlite_path() -> str:
    fd, path = tempfile.mkstemp(prefix="appointments_", suffix=".db")
    os.close(fd)
    return path

