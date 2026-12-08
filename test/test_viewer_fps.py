import pytest

from script.ci.measure_viewer_fps import rates


def test_rates_use_elapsed_page_time():
    assert rates({"elapsed_ms": 10000, "raf": 598, "messages": 300}) == {
        "elapsed_ms": 10000, "render_fps": 59.8, "websocket_messages_per_second": 30.0
    }


def test_rates_reject_disconnected_scene():
    with pytest.raises(ValueError, match="WebSocket"):
        rates({"elapsed_ms": 10000, "raf": 600, "messages": 0})
