import asyncio
import socket
import struct
import sys
import time
from ipaddress import IPv4Address
from unittest.mock import AsyncMock, patch

import aiohttp
import pytest
from aiohttp import web, WSMsgType
from yarl import URL


@pytest.mark.parametrize("mode", ["stream", "scene"])
@pytest.mark.parametrize("public,override", [(False, False), (True, False), (True, True)])
def test_stream_bind(tmp_path, monkeypatch, mode, public, override):
    from mj_devkit.driver import MjDriver
    from mjviz import __main__ as cli

    model = tmp_path / "model.xml"
    model.write_text("<mujoco/>")
    settings = tmp_path / "stream.env"
    settings.write_text("MJ_WS_BIND=all\n" if public else "")
    monkeypatch.setenv("MJ_STREAM_ENV_FILE", str(settings))
    monkeypatch.setenv("MJ_MODEL", str(model))
    monkeypatch.setenv("MJ_STREAM", "1")
    monkeypatch.delenv("MJ_WS_BIND", raising=False)
    loopback = str(IPv4Address(socket.INADDR_LOOPBACK))
    if override:
        monkeypatch.setenv("MJ_WS_BIND", loopback)
    expected = str(IPv4Address(socket.INADDR_ANY)) if public and not override else loopback
    if mode == "stream":
        monkeypatch.setattr(sys, "argv", ["mjviz", "stream"])
        with patch.object(web, "run_app") as run_app:
            cli.main()
        assert run_app.call_args.kwargs["host"] == expected
    else:
        driver = MjDriver(model)
        monkeypatch.setattr(driver, "main", AsyncMock())
        with patch.object(web, "TCPSite") as site:
            site.return_value.start = AsyncMock()
            assert driver.run() == 0
        assert site.call_args.args[1] == expected


def test_configuration(tmp_path):
    from mjviz import Config
    model = tmp_path / "model.xml"
    model.touch()
    config = Config.from_env({"MJ_MODEL": str(model)})
    assert (config.port, config.rate, config.key) == (9010, 60, "")
    for key, value in [("MJ_WS_BIND", ""), ("MJ_WS_BIND", "invalid"),
                       ("MJ_WS_PORT", "0"), ("MJ_WS_PORT", "65536"),
                       ("MJ_WS_RATE_HZ", "1.0"), ("MJ_WS_RATE_HZ", "1001"),
                       ("MJ_WS_AUTH_KEY", "a\n"), ("MJ_ROS", "maybe")]:
        with pytest.raises(ValueError, match=key):
            Config.from_env({"MJ_MODEL": str(model), key: value})


def test_stream(tmp_path):
    from mjviz import Config, Simulation, create_app
    model = tmp_path / "entry.xml"
    model.write_text('<mujoco><include file="body.xml"/></mujoco>')
    body = tmp_path / "body.xml"
    body.write_text('<mujocoinclude><worldbody><body pos="0 0 2"><freejoint/>'
                    '<geom size=".1"/></body><body mocap="true" pos="1 2 3">'
                    '<geom size=".1"/></body></worldbody></mujocoinclude>')
    (tmp_path / "private.txt").write_text("not an asset")

    async def scenario():
        sim = Simulation(Config(model, 0, 25, "test-key"))
        assert sim.manifest == Simulation(sim.config).manifest
        runner = web.AppRunner(create_app(sim))
        await runner.setup()
        await web.TCPSite(runner, "127.0.0.1", 0).start()
        base = f"http://127.0.0.1:{runner.addresses[0][1]}"
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=12)) as client:
                async with client.get(base + "/healthz") as response:
                    assert (response.status, await response.text()) == (200, "ok")
                async with client.get(base + "/model/manifest.json") as response:
                    manifest = await response.json()
                    assert response.headers["Access-Control-Allow-Origin"] == "*"
                assert manifest == {
                    "protocol": "mjviz.v1", "mujoco_version": "3.12.0", "entry": "entry.xml",
                    "files": ["body.xml", "entry.xml"], "model_sha256": sim.manifest["model_sha256"],
                }
                async with client.head(base + "/model/body.xml") as response:
                    assert response.status == 200 and await response.read() == b""
                async with client.get(base + "/model/body.xml") as response:
                    assert await response.read() == body.read_bytes()
                for path in ("%2e%2e/secret", "../secret", "/etc/passwd", "a%5cb", "a%00b", "%252e%252e/secret"):
                    async with client.get(URL(base + "/model/" + path, encoded=True)) as response:
                        assert response.status == 400, path
                async with client.get(base + "/model/private.txt") as response:
                    assert response.status == 404
                async with client.ws_connect(base + "/ws") as ws:
                    await ws.send_json({"type": "auth", "key": "wrong"})
                    assert (await ws.receive()).data == 4401
                async with client.ws_connect(base + "/ws") as ws:
                    before = time.monotonic()
                    assert (await ws.receive()).data == 4401
                    assert 4.8 <= time.monotonic() - before <= 6
                async with client.ws_connect(base + "/ws") as ws:
                    await ws.send_json({"type": "auth", "key": "test-key"})
                    assert await ws.receive_json() == {
                        "type": "hello", "protocol": "mjviz.v1",
                        "model_sha256": manifest["model_sha256"], "nq": 7, "nmocap": 1,
                        "rate_hz": 25, "timestep": sim.model.opt.timestep,
                    }

                    async def frame():
                        message = await ws.receive(timeout=2)
                        assert message.type == WSMsgType.BINARY
                        assert len(message.data) == 24 + 8 * 14
                        return struct.unpack("<4sIdII14d", message.data)

                    first = await frame()
                    start = time.monotonic()
                    for _ in range(5):
                        last = await frame()
                    assert first[0] == b"MJS1" and first[3:5] == (7, 1)
                    assert last[1] > first[1] and last[2] > first[2] and last[7] != first[7]
                    assert last[-7:] == (1, 2, 3, 1, 0, 0, 0)
                    assert time.monotonic() - start >= .15
                    body.write_text(body.read_text().replace('0 0 2', '0 0 3'))
                    sim.reload()
                    assert await ws.receive_json(timeout=2) == {
                        "type": "model_changed", "model_sha256": sim.manifest["model_sha256"],
                    }
                    assert manifest["model_sha256"] != sim.manifest["model_sha256"]
        finally:
            await runner.cleanup()

    asyncio.run(scenario())


def test_slow_peer_keeps_only_latest():
    from mjviz import Peer
    peer = Peer()
    peer.offer(b"old")
    peer.offer(b"new")
    assert peer.frames.qsize() == 1
    assert peer.frames.get_nowait() == b"new"
