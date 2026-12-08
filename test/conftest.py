import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "framework"))


@pytest.fixture(autouse=True)
def isolate_optional_io(monkeypatch):
    monkeypatch.delenv("MJ_IO_PLUGIN", raising=False)
    monkeypatch.delenv("MJ_ROS", raising=False)
