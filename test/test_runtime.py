import os
from pathlib import Path
import subprocess
import sys

import mujoco
import pytest

ROOT = Path(__file__).resolve().parents[1]
PENDULUM = ROOT / "example/models/pendulum/pendulum.xml"


def test_launcher_validates_model_and_runs_headless(tmp_path):
    launcher = ROOT / "script/mj-up"
    environment = os.environ | {"MJ_PYTHON": sys.executable, "MJ_MODEL": str(tmp_path / "absent.xml")}
    invalid = subprocess.run([launcher, "headless"], env=environment, capture_output=True, text=True)
    assert invalid.returncode != 0 and "MJ_MODEL" in invalid.stderr
    environment["MJ_MODEL"] = str(PENDULUM)
    valid = subprocess.run([launcher, "headless", "--steps", "10"], env=environment,
                           capture_output=True, text=True, timeout=10)
    assert valid.returncode == 0, valid.stderr


def test_pendulum_has_mesh_and_moves():
    from mjviz import Config, Simulation
    sim = Simulation(Config(PENDULUM, 0, 60, ""))
    assert "meshes/bob.obj" in sim.manifest["files"]
    initial = sim.data.qpos.copy()
    mujoco.mj_step(sim.model, sim.data, nstep=250)
    assert abs(sim.data.qpos[0] - initial[0]) > 0.1


def test_probe_rejects_static_model():
    from script.ci.stream_probe import require_motion, decode
    import struct
    frame = struct.pack("<4sIdII2d", b"MJS1", 3, .5, 2, 0, .25, .75)
    assert decode(frame, 2, 0) == (3, .5, (.25, .75))
    with pytest.raises(ValueError, match="length"):
        decode(frame[:-1], 2, 0)
    with pytest.raises(ValueError, match="qpos"):
        require_motion((1.,), (1.,))
    require_motion((1.,), (2.,))


def test_joint_state_maps_only_scalar_joints():
    from mj_devkit.joint_state import joint_state
    model = mujoco.MjModel.from_xml_string(
        '<mujoco><worldbody><body><freejoint/><geom size=".1"/></body>'
        '<body><joint name="slide" type="slide"/><geom size=".1"/></body>'
        '</worldbody></mujoco>')
    data = mujoco.MjData(model)
    data.qpos[7] = .2
    data.qvel[6] = .3
    assert joint_state(model, data) == (["slide"], [.2], [.3])


def test_ros_probe_accepts_jazzy_init_returning_none(monkeypatch):
    import runpy
    from types import SimpleNamespace

    events = []
    subscriptions = {}
    ticks = iter((0, 1))

    def subscribe(message_type, topic, callback, depth):
        subscriptions[topic] = callback

    def spin_once(node, timeout_sec):
        tick = next(ticks)
        subscriptions["/clock"](SimpleNamespace(clock=SimpleNamespace(sec=tick, nanosec=0)))
        subscriptions["/joint_states"](SimpleNamespace(name=["swing"], position=[float(tick)]))

    node = SimpleNamespace(create_subscription=subscribe,
                           destroy_node=lambda: events.append("destroy"))
    monkeypatch.setitem(sys.modules, "rclpy", SimpleNamespace(
        init=lambda: None, shutdown=lambda: events.append("shutdown"),
        create_node=lambda name: node, spin_once=spin_once,
    ))
    monkeypatch.setitem(sys.modules, "rosgraph_msgs.msg", SimpleNamespace(Clock=object))
    monkeypatch.setitem(sys.modules, "sensor_msgs.msg", SimpleNamespace(JointState=object))
    runpy.run_path(str(ROOT / "script/ci/ros_probe.py"))
    assert events == ["destroy", "shutdown"]


def test_launcher_prints_stream_config_and_environment_overrides(tmp_path):
    stream_env = tmp_path / "stream.env"
    stream_env.write_text("MJ_WS_PORT=19010\nMJ_WS_RATE_HZ=45\nMJ_WS_AUTH_KEY=test-secret\n")
    environment = os.environ | {
        "MJ_PYTHON": sys.executable, "MJ_STREAM_ENV_FILE": str(stream_env),
        "MJ_WS_PORT": "19011",
    }
    result = subprocess.run([ROOT / "script/mj-up", "--print-config"], env=environment,
                            capture_output=True, text=True, check=True)
    assert "MJ_WS_PORT=19011" in result.stdout
    assert "MJ_WS_RATE_HZ=45" in result.stdout
    assert "MJ_WS_AUTH_KEY=set" in result.stdout
    assert "test-secret" not in result.stdout


def test_launcher_loads_relative_mjcf_from_model_path(tmp_path):
    import shutil

    assets = tmp_path / "sim_asset"
    shutil.copytree(PENDULUM.parent, assets / "parity-example")
    environment = os.environ | {
        "MJ_PYTHON": sys.executable, "MJ_MODEL": "parity-example/pendulum.xml",
        "MODEL_PATH": f"{tmp_path / 'missing'}:{assets}",
    }
    subprocess.run([ROOT / "script/mj-up", "headless", "--steps", "1"], check=True,
                   env=environment, cwd=tmp_path)


@pytest.mark.parametrize("setting,plugin,mode", [
    (None, "", "headless"),
    ("0", "", "headless"),
    ("1", "", "headless"),
    ("1", "missing:setup", "headless"),
    ("1", "", "scene"),
    ("1", "", "stream"),
])
def test_mj_ros_startup(setting, plugin, mode):
    environment = os.environ | {"MJ_PYTHON": sys.executable, "MJ_MODEL": str(PENDULUM)}
    if plugin:
        environment["MJ_IO_PLUGIN"] = plugin
    if setting is not None:
        environment["MJ_ROS"] = setting
    args = {
        "headless": ["--steps", "1"],
        "scene": [ROOT / "example/warehouse_pushback.yaml"],
        "stream": [],
    }[mode]
    result = subprocess.run([ROOT / "script/mj-up", mode, *args],
                            env=environment, capture_output=True, text=True, timeout=10)
    if setting == "1":
        assert result.returncode == 2, result.stderr
        assert result.stderr == (
            "mj-up: MJ_ROS has been removed. Use MJ_IO_PLUGIN=mujoco_ros_io:setup "
            "with the mujoco_ros_io layer.\n"
        )
    else:
        assert result.returncode == 0, result.stderr
