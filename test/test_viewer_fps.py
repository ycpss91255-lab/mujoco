import pytest

from script.ci.measure_viewer_fps import browser_args, rates


def test_rates_use_elapsed_page_time():
    assert rates({"elapsed_ms": 10000, "raf": 598, "messages": 300}) == {
        "elapsed_ms": 10000, "render_fps": 59.8, "websocket_messages_per_second": 30.0
    }


def test_rates_reject_disconnected_scene():
    with pytest.raises(ValueError, match="WebSocket"):
        rates({"elapsed_ms": 10000, "raf": 600, "messages": 0})


def test_gpu_flags_select_angle_egl():
    args = browser_args(hardware=True)
    assert "--use-gl=angle" in args
    assert "--use-angle=gl-egl" in args
    assert "--enable-gpu" in args
    assert "--use-angle=swiftshader" in browser_args(hardware=False)
