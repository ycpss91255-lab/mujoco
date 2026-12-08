import os
import subprocess
import sys
from pathlib import Path

import pytest

from mj_devkit import MjDriver

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "example/models/pendulum/pendulum.xml"


def test_output_mode_and_dispatch():
    from mj_devkit.output import setup_output

    reads = []
    sources = [("camera", "rgb", lambda: reads.append("rgb") or 7),
               ("camera", "depth", lambda: reads.append("depth"))]
    with pytest.raises(ValueError, match="MJ_OUTPUT_MODE.*python"):
        setup_output({"MJ_OUTPUT_MODE": "ros"})
    output = setup_output({}, sources=sources)
    output.step(1)
    assert not reads
    frames = []
    output.register(frames.append, ("rgb",))
    output.step(2)
    assert reads == ["rgb"]
    assert tuple(frames[0]) == ("camera", "rgb", 2, 7)


def test_plugin_runs_before_setup(monkeypatch, tmp_path, capsys):
    module = tmp_path / "example_plugin.py"
    module.write_text("def hook(model, data, config):\n data.qvel[:] = 2\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setenv("MJ_IO_PLUGIN", "example_plugin:hook")

    class Driver(MjDriver):
        def setup(self, model, data):
            assert data.qvel.tolist() == [2]

        def main(self):
            pass

    assert Driver(MODEL).run() == 0
    monkeypatch.setenv("MJ_IO_PLUGIN", "broken")
    assert Driver(MODEL).run() == 1
    assert "MJ_IO_PLUGIN" in capsys.readouterr().err


def test_camera_output_without_ros():
    subprocess.run([sys.executable, "-c", """
import sys
import numpy as np
from mj_devkit import MjDriver

class Driver(MjDriver):
    def setup(self, model, data):
        self.frames = []
        self.output.register(self.frames.append, ("rgb", "depth", "joint_state"))

    def main(self):
        self.output.step(self.sim.data.time)
        rgb, depth, joints = self.frames
        assert rgb.data.shape == (480, 640, 3) and rgb.data.dtype == np.uint8
        assert np.ptp(rgb.data[..., 0]) > 10
        assert depth.data.shape == (480, 640) and depth.data.dtype == np.float32
        assert np.isinf(depth.data).any()
        assert joints.data["names"] == ["robot_left_wheel_joint", "robot_right_wheel_joint"]
        assert "rclpy" not in sys.modules

sys.exit(Driver(sys.argv[1]).run())
""", str(ROOT / "example/camera_bot.yaml")], env={**os.environ, "MUJOCO_GL": "egl",
                       "PYTHONPATH": str(ROOT / "framework") + os.pathsep + str(ROOT)}, check=True)
