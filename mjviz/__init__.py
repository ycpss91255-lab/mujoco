"""MuJoCo simulation and mjviz.v1 transport."""

import asyncio
import hashlib
import hmac
import json
import math
import os
import re
import socket
import struct
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from ipaddress import IPv4Address
from pathlib import Path
from urllib.parse import unquote

import mujoco
from aiohttp import WSMsgType, web
from mj_devkit.io import attach_io
from mj_devkit.output import setup_output
from mj_devkit.scene import Chassis

VERSION = "3.12.0"
PROTOCOL = "mjviz.v1"
SIMULATION = web.AppKey("simulation", object)


@dataclass(frozen=True)
class Config:
    entry: Path
    port: int
    rate: int
    key: str
    chassis: Chassis | None = None
    bind: str = str(IPv4Address(socket.INADDR_LOOPBACK))

    @classmethod
    def from_env(cls, env=os.environ):
        if env.get("MJ_ROS", "0") != "0":
            raise ValueError("MJ_ROS has been removed. Use MJ_IO_PLUGIN=mujoco_ros_io:setup "
                             "with the mujoco_ros_io layer.")
        settings = {}
        stream_env = Path(env.get("MJ_STREAM_ENV_FILE", "/etc/mujoco/stream.env"))
        try:
            contents = stream_env.read_text()
        except FileNotFoundError:
            pass
        else:
            for line in contents.splitlines():
                name, separator, value = line.partition("=")
                if separator and name in ("MJ_WS_BIND", "MJ_WS_PORT", "MJ_WS_RATE_HZ", "MJ_WS_AUTH_KEY"):
                    settings[name] = value
        settings.update(env)
        env = settings

        def integer(name, default, maximum):
            value = env.get(name, default)
            if not re.fullmatch(r"[0-9]{1,5}", value) or not 1 <= int(value) <= maximum:
                raise ValueError(f"{name} must be an integer from 1 to {maximum}")
            return int(value)

        entry = Path(env.get("MJ_MODEL", "/opt/mujoco/example/models/pendulum/pendulum.xml"))
        if not entry.is_absolute() and not entry.is_file():
            roots = [Path(root) for root in env.get("MODEL_PATH", "").split(os.pathsep) if root]
            candidates = [Path("models") / entry, *(root / entry for root in roots)]
            entry = next((candidate for candidate in candidates if candidate.is_file()), entry)
        if entry.suffix.lower() != ".xml" or not entry.is_file():
            raise ValueError("MJ_MODEL must name an existing MJCF .xml file")
        key = env.get("MJ_WS_AUTH_KEY", "")
        if key and not re.fullmatch(r"[A-Za-z0-9._~-]{1,256}", key):
            raise ValueError("MJ_WS_AUTH_KEY contains invalid characters or length")
        bind = env.get("MJ_WS_BIND", cls.bind)
        try:
            address = IPv4Address(socket.INADDR_ANY if bind == "all" else bind)
        except ValueError as error:
            raise ValueError("MJ_WS_BIND must be an IPv4 address or 'all'") from error
        return cls(entry.resolve(), integer("MJ_WS_PORT", "9010", 65535),
                   integer("MJ_WS_RATE_HZ", "60", 1000), key, bind=str(address))


class Peer:
    def __init__(self):
        self.frames = asyncio.Queue(maxsize=1)

    def offer(self, value):
        if self.frames.full():
            self.frames.get_nowait()
        self.frames.put_nowait(value)


class Simulation:
    def __init__(self, config):
        self.config = config
        self.peers = set()
        self.ready = False
        self.seq = 0
        self.generation = 0
        self.publisher = None
        self.publish_step = None
        self.apply_io_commands = None
        self.output = None
        self._model_io = None
        self.reload()

    @contextmanager
    def open_io(self):
        with ExitStack() as cleanup:
            self._model_io = cleanup
            try:
                self._attach_model_io()
                yield
            finally:
                self._model_io = None

    def _attach_model_io(self):
        with ExitStack() as cleanup:
            hub = setup_output(model=self.model, data=self.data)
            self.output = hub
            cleanup.callback(hub.close)
            cleanup.callback(setattr, self, "output", None)
            attach_io(self, cleanup.callback)
            self._model_io.enter_context(cleanup.pop_all())

    def reload(self):
        entry = self.config.entry.resolve()
        root = entry.parent
        if mujoco.__version__ != VERSION or mujoco.mj_versionString() != VERSION:
            raise RuntimeError(f"MuJoCo {VERSION} is required")
        assets = {}
        for name in mujoco.mju_getXMLDependencies(str(entry)):
            path = root / name
            relative = path.relative_to(root).as_posix()
            if ".." in Path(relative).parts or not path.resolve().is_relative_to(root):
                raise ValueError("MJCF dependencies must stay inside the entry directory")
            assets[relative] = path.read_bytes()
        digest = hashlib.sha256()
        for name, content in sorted(assets.items()):
            encoded = name.encode()
            digest.update(struct.pack("<QQ", len(encoded), len(content)))
            digest.update(encoded)
            digest.update(content)
        with mujoco.MjVfs() as vfs:
            for name, content in assets.items():
                vfs[name] = content
            model = mujoco.MjModel.from_xml_path(entry.name, vfs=vfs)
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        if self._model_io is not None:
            self._model_io.close()
        self.model, self.data, self.assets = model, data, assets
        self.manifest = {
            "protocol": PROTOCOL, "mujoco_version": VERSION, "entry": entry.name,
            "files": sorted(assets), "model_sha256": digest.hexdigest(),
        }
        self.ready = False
        self.physics_step = 0
        self.generation += 1
        for peer in self.peers:
            peer.offer((self.generation, None))
        if self._model_io is not None:
            self._attach_model_io()

    def frame(self):
        model, data = self.model, self.data
        header = struct.pack("<4sIdII", b"MJS1", self.seq, data.time, model.nq, model.nmocap)
        self.seq = (self.seq + 1) & 0xFFFFFFFF
        return header + b"".join(array.astype("<f8", copy=False).tobytes()
                                 for array in (data.qpos, data.mocap_pos, data.mocap_quat))

    def advance(self):
        if self.apply_io_commands is not None:
            self.apply_io_commands()
        mujoco.mj_step(self.model, self.data)
        self.physics_step += 1
        if self.publish_step is not None:
            self.publish_step(self.model, self.data)
        self.ready = True

    def publish_io(self, *, physics_step=None):
        if self.output is not None:
            if physics_step is None:
                physics_step = self.physics_step
            self.output.step(self.data.time, physics_step=physics_step, synchronized=True)
        publish = getattr(self.publisher, "publish", None)
        if publish is not None:
            publish(self.model, self.data)

    async def run(self, should_quit=lambda: False, report_progress=False):
        loop = asyncio.get_running_loop()
        generation = self.generation
        step_at = frame_at = loop.time()
        period = 1 / self.config.rate
        markers = iter((.002, .1))
        marker = next(markers)
        while not should_quit():
            now = loop.time()
            if generation != self.generation:
                generation = self.generation
                step_at = now
            timestep = self.model.opt.timestep
            if not math.isfinite(timestep) or timestep <= 0:
                raise ValueError("MuJoCo requires a finite positive timestep")
            # Bound catch-up after host stalls so HTTP/WS can still make progress.
            step_at = max(step_at, now - 0.05)
            while step_at <= now:
                self.advance()
                if report_progress and self.data.time >= marker:
                    print(f"MuJoCo stepping: time={self.data.time:.6f}", flush=True)
                    marker = next(markers, float("inf"))
                step_at += timestep
            if now >= frame_at:
                frame_at = now + period
                self.publish_io()
                if self.peers:
                    packet = (generation, self.frame())
                    for peer in self.peers:
                        peer.offer(packet)
            await asyncio.sleep(max(0, min(step_at, frame_at) - loop.time()))


@web.middleware
async def http_policy(request, handler):
    # Inspect the raw path because routing uses a decoded URL.
    path = request.rel_url.raw_path
    if path.startswith("/model/"):
        original = path[len("/model/"):]
        decoded = original
        while True:
            if (decoded.startswith("/") or re.match(r"^[A-Za-z]:", decoded)
                    or "\\" in decoded or "\0" in decoded or ".." in decoded.split("/")):
                return web.Response(status=400, headers={"Access-Control-Allow-Origin": "*"})
            next_path = unquote(decoded)
            if next_path == decoded:
                break
            decoded = next_path
    try:
        response = await handler(request)
    except web.HTTPException as error:
        response = error
    if not response.prepared:
        response.headers["Access-Control-Allow-Origin"] = "*"
    return response


async def health(request):
    if request.app[SIMULATION].ready:
        return web.Response(text="ok")
    return web.Response(status=503)


async def manifest(request):
    return web.json_response(request.app[SIMULATION].manifest)


async def asset(request):
    content = request.app[SIMULATION].assets.get(request.match_info["path"])
    return web.Response(body=content) if content is not None else web.Response(status=404)


async def authenticate(ws, key):
    if not key:
        return True
    try:
        first = await ws.receive(timeout=5)
        if first.type != WSMsgType.TEXT:
            return False
        payload = json.loads(first.data)
        return (isinstance(payload, dict) and payload.get("type") == "auth"
                and isinstance(payload.get("key"), str)
                and hmac.compare_digest(payload["key"].encode(), key.encode()))
    except (TimeoutError, ValueError):
        return False


async def websocket(request):
    sim = request.app[SIMULATION]
    ws = web.WebSocketResponse(max_msg_size=4096)
    await ws.prepare(request)
    if not await authenticate(ws, sim.config.key):
        await ws.close(code=4401)
        return ws

    generation = sim.generation
    model = sim.model
    await ws.send_json({
        "type": "hello", "protocol": PROTOCOL, "model_sha256": sim.manifest["model_sha256"],
        "nq": model.nq, "nmocap": model.nmocap, "rate_hz": sim.config.rate,
        "timestep": model.opt.timestep,
    })
    peer = Peer()
    sim.peers.add(peer)
    if generation != sim.generation:
        peer.offer((sim.generation, None))

    async def send():
        nonlocal generation
        while True:
            update, frame = await peer.frames.get()
            if update != generation:
                generation = sim.generation
                await ws.send_json({"type": "model_changed", "model_sha256": sim.manifest["model_sha256"]})
            if frame is not None and update == sim.generation:
                await ws.send_bytes(frame)

    async def receive():
        async for _ in ws:
            pass

    tasks = [asyncio.create_task(operation()) for operation in (send, receive)]
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        sim.peers.discard(peer)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
    return ws


async def run_physics(app):
    task = asyncio.create_task(app[SIMULATION].run())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


def create_app(sim, *, run_simulation=True):
    app = web.Application(middlewares=[http_policy])
    app[SIMULATION] = sim
    if run_simulation:
        app.cleanup_ctx.append(run_physics)
    app.router.add_get("/healthz", health)
    app.router.add_get("/model/manifest.json", manifest)
    app.router.add_get("/model/{path:.*}", asset)
    app.router.add_get("/ws", websocket, allow_head=False)
    return app
