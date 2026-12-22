import asyncio
import importlib
import os
import struct
import subprocess
import sys
from importlib.machinery import PathFinder
from pathlib import Path

import pytest


ROS_ROOT = Path("/opt/ros")
ROS_PACKAGES = ("rclpy", "rosgraph_msgs", "sensor_msgs", "ament_index_python")
KINDS = {"rgb", "depth", "joint_state", "imu", "lidar_2d", "lidar_3d"}
ROOT = Path(__file__).resolve().parents[3]


def under_ros(path):
    return Path(path).resolve().is_relative_to(ROS_ROOT)


class NoRosImports:
    def find_spec(self, fullname, path=None, target=None):
        if fullname.partition(".")[0] in ROS_PACKAGES:
            raise ModuleNotFoundError(f"ROS import blocked: {fullname}", name=fullname)
        spec = PathFinder.find_spec(fullname, path, target)
        if spec is None:
            return None
        locations = list(spec.submodule_search_locations or ())
        if spec.has_location:
            locations.append(spec.origin)
        if any(under_ros(location) for location in locations):
            raise ModuleNotFoundError(f"ROS import blocked: {fullname}", name=fullname)
        return spec


async def assert_stream(base):
    import aiohttp

    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as client:
        async with client.ws_connect(base + "/ws") as ws:
            hello = await ws.receive_json(timeout=5)
            assert (hello["type"], hello["protocol"], hello["nq"], hello["nmocap"]) == (
                "hello", "mjviz.v1", 1, 0,
            )
            packets = [await ws.receive(timeout=5) for _ in range(2)]
            assert all(packet.type == aiohttp.WSMsgType.BINARY for packet in packets)
            first, last = [struct.unpack("<4sIdIId", packet.data) for packet in packets]
            assert first[0] == last[0] == b"MJS1"
            assert first[3:5] == last[3:5] == (1, 0)
            assert last[1] > first[1] and last[2] > first[2]
            assert last[5] != first[5]


async def simulate():
    from aiohttp import web

    from mj_devkit.output import setup_output
    from mjviz import Config, Simulation, create_app

    scene = Path(__file__).with_name("sensors.xml")
    sim = Simulation(Config(scene, 0, 30, ""))
    sim.output = setup_output({}, model=sim.model, data=sim.data)
    frames = []
    sim.output.register(frames.append)
    runner = web.AppRunner(create_app(sim, run_simulation=False))

    async def probe():
        try:
            await assert_stream(f"http://127.0.0.1:{runner.addresses[0][1]}")
        finally:
            finished.set()

    finished = asyncio.Event()
    try:
        await runner.setup()
        await web.TCPSite(runner, "127.0.0.1", 0).start()
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(sim.run(should_quit=finished.is_set))
            tasks.create_task(probe())
        assert {frame.kind for frame in frames} == KINDS
        for frame in frames:
            assert isinstance(frame.physics_step, int)
            assert 0 < frame.physics_step <= sim.physics_step
            assert frame.stamp == pytest.approx(frame.physics_step * sim.model.opt.timestep)
    finally:
        await runner.cleanup()
        sim.output.close()


def run_without_ros():
    assert all(package not in sys.modules for package in ROS_PACKAGES)
    sys.meta_path[sys.meta_path.index(PathFinder)] = NoRosImports()
    for package in ROS_PACKAGES:
        with pytest.raises(ModuleNotFoundError, match="ROS import blocked"):
            importlib.import_module(package)
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("std_msgs")
    asyncio.run(simulate())
    assert "mujoco_ros_io" not in sys.modules, "Python output imported the optional mujoco_ros_io plugin"


def test_stream_and_output_without_ros():
    paths = [str(ROOT / "framework"), str(ROOT)]
    if os.environ.get("PYTHONPATH"):
        paths.append(os.environ["PYTHONPATH"])
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(paths),
        "MUJOCO_GL": "egl",
    }
    result = subprocess.run([sys.executable, str(Path(__file__).resolve())],
                            env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


if __name__ == "__main__":
    run_without_ros()
