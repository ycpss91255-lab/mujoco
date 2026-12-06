"""Reference mjviz.v1 client for the stream smoke test."""

import argparse
import asyncio
import hashlib
import math
import os
import struct

from aiohttp import ClientSession, ClientTimeout, WSMsgType


def decode(frame, nq, nmocap):
    if len(frame) != 24 + 8 * (nq + 7 * nmocap):
        raise ValueError("bad frame length")
    magic, sequence, timestamp, frame_nq, frame_nmocap = struct.unpack_from("<4sIdII", frame)
    if (magic, frame_nq, frame_nmocap) != (b"MJS1", nq, nmocap):
        raise ValueError("bad frame header")
    return sequence, timestamp, struct.unpack_from(f"<{nq}d", frame, 24)


def require_motion(before, after):
    if len(before) != len(after) or not any(
            math.isfinite(a) and math.isfinite(b) and abs(a - b) > 1e-6
            for a, b in zip(before, after)):
        raise ValueError("qpos did not change")


async def probe(base, key):
    async with ClientSession(timeout=ClientTimeout(total=15), raise_for_status=True) as client:
        async with client.get(base + "/healthz") as response:
            assert await response.text() == "ok"
        async with client.get(base + "/model/manifest.json") as response:
            manifest = await response.json()
        digest = hashlib.sha256()
        assert manifest["protocol"] == "mjviz.v1" and manifest["mujoco_version"] == "3.12.0"
        assert manifest["entry"] in manifest["files"]
        for path in sorted(manifest["files"]):
            async with client.get(base + "/model/" + path) as response:
                content = await response.read()
            name = path.encode()
            digest.update(struct.pack("<QQ", len(name), len(content)) + name + content)
        assert digest.hexdigest() == manifest["model_sha256"]
        async with client.ws_connect(base + "/ws") as ws:
            if key:
                await ws.send_json({"type": "auth", "key": key})
            hello = await ws.receive_json(timeout=6)
            assert hello["type"] == "hello" and hello["protocol"] == "mjviz.v1"
            assert hello["model_sha256"] == manifest["model_sha256"]
            assert 1 <= hello["rate_hz"] <= 1000 and hello["timestep"] > 0

            async def state():
                message = await ws.receive(timeout=3)
                assert message.type == WSMsgType.BINARY
                return decode(message.data, hello["nq"], hello["nmocap"])

            sequence, timestamp, before = await state()
            while True:
                next_sequence, next_time, after = await state()
                if next_time - timestamp >= .25:
                    assert next_sequence != sequence
                    require_motion(before, after)
                    print(f"mjviz.v1 qpos changed over {next_time - timestamp:.3f} sim seconds")
                    return


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base")
    asyncio.run(asyncio.wait_for(probe(parser.parse_args().base, os.getenv("MJ_WS_AUTH_KEY")), 15))
