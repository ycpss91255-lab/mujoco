"""Check the camera bot's base displacement through its staged MJCF stream."""

import asyncio
import math
import struct
import sys

from aiohttp import ClientSession, WSMsgType


async def probe(base):
    async with ClientSession(raise_for_status=True) as client:
        async with client.get(base + "/model/manifest.json") as response:
            manifest = await response.json()
        assert manifest["entry"] == "scene.xml"
        async with client.ws_connect(base + "/ws") as ws:
            hello = await ws.receive_json()
            assert hello["model_sha256"] == manifest["model_sha256"]
            assert hello["nq"] == 9
            origin = None
            async for message in ws:
                assert message.type == WSMsgType.BINARY
                xyz = struct.unpack_from("<3d", message.data, 24)
                if origin is None:
                    origin = xyz
                distance = math.dist(origin, xyz)
                if distance > .05:
                    print(f"Camera bot base moved {distance:.3f} m")
                    return
            raise RuntimeError("Stream closed before the camera bot drove")


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(probe(sys.argv[1]), timeout=10))
