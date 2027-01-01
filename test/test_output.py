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
    sources = [("camera", "rgb", lambda: reads.append("rgb") or [[[7, 8, 9, 255]]]),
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
    assert frames[0][:3] == ("camera", "rgb", 2)
    assert frames[0].data.tolist() == [[[7, 8, 9]]]
    assert frames[0].physics_step is None
    assert frames[0].stamp_estimated is True
    output.step(3, physics_step=20)
    assert frames[-1].physics_step == 20
    assert frames[-1].stamp_estimated is True


def test_default_driver_reports_completed_physics_step():
    class Driver(MjDriver):
        def setup(self, model, data):
            self.dt = model.opt.timestep
            self.output.register(self.check, ("joint_state",))

        def check(self, frame):
            assert frame.physics_step >= 1
            assert frame.stamp == pytest.approx(frame.physics_step * self.dt)
            assert frame.stamp_estimated is False
            self._should_quit = True

    assert Driver(MODEL).run() == 0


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
        assert "mujoco_ros_io" not in sys.modules

sys.exit(Driver(sys.argv[1]).run())
""", str(ROOT / "example/camera_bot.yaml")], env={**os.environ, "MUJOCO_GL": "egl",
                       "PYTHONPATH": str(ROOT / "framework") + os.pathsep + str(ROOT)}, check=True)


@pytest.mark.parametrize("framequat", [False, True])
def test_native_imu_frame(framequat):
    import mujoco
    import numpy as np

    from mj_devkit.output import setup_output

    orientation = '<framequat objtype="site" objname="imu"/>' if framequat else ""
    model = mujoco.MjModel.from_xml_string(f"""
    <mujoco>
      <worldbody>
        <body><freejoint/><geom size=".1"/>
          <site name="imu" quat=".7071067812 0 0 .7071067812"/>
        </body>
      </worldbody>
      <sensor>
        <accelerometer site="imu"/>
        <gyro site="imu"/>
        {orientation}
      </sensor>
    </mujoco>
    """)
    data = mujoco.MjData(model)
    data.qvel[3:6] = [1, 0, 0]
    mujoco.mj_forward(model, data)
    frames = []
    output = setup_output(model=model, data=data, joint=False)
    assert [(name, kind) for name, kind, _ in output.sources] == [("imu", "imu")]
    if not framequat:
        assert output.sources[0][2]()["orientation"] is None
    output.register(frames.append)
    output.step(.25)
    assert len(frames) == 1
    frame, = frames
    assert frame[:3] == ("imu", "imu", .25)
    assert frame.data.keys() == {"lin_acc", "ang_vel", "orientation"}
    np.testing.assert_allclose(frame.data["lin_acc"], [0, 0, 0], atol=1e-7)
    np.testing.assert_allclose(frame.data["ang_vel"], [0, -1, 0], atol=1e-7)
    if framequat:
        np.testing.assert_allclose(frame.data["orientation"], [2**-.5, 0, 0, 2**-.5])
    else:
        assert frame.data["orientation"] is None


def test_native_depth_orientation_and_no_hit():
    subprocess.run([sys.executable, "-c", """
import sys
import mujoco
import numpy as np

from mj_devkit.output import setup_output

model = mujoco.MjModel.from_xml_path(sys.argv[1])
data = mujoco.MjData(model)
mujoco.mj_forward(model, data)
frames = []
output = setup_output(model=model, data=data, joint=False, lidars=False)
try:
    output.register(frames.append, ("depth",))
    output.step(.25)
    frame, = frames
    assert frame[:3] == ("depth_cam", "depth", .25)
    depth = frame.data
    assert depth.shape == (480, 640) and depth.dtype == np.float32
    assert depth.flags.c_contiguous
    np.testing.assert_allclose(depth[120, 200], 4.75, atol=.001)
    assert np.isposinf(depth[360, 200])
    assert np.isposinf(depth[120, 440])
finally:
    output.close()
""", str(ROOT / "test/fixtures/output_sensors.xml")],
                   env={**os.environ, "MUJOCO_GL": "egl", "PYTHONPATH": str(ROOT / "framework")},
                   check=True)


def test_native_lidar_angles_points_and_no_hit():
    import mujoco
    import numpy as np

    from mj_devkit.output import setup_output

    model = mujoco.MjModel.from_xml_path(str(ROOT / "test/fixtures/output_sensors.xml"))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    frames = []
    output = setup_output(model=model, data=data, cameras=(), joint=False, imu=False)
    output.register(frames.append)
    output.step(.25)
    scan, cloud = frames
    assert scan[:3] == ("scan", "lidar_2d", .25)
    assert cloud[:3] == ("scan", "lidar_3d", .25)
    assert scan.data.keys() == {"ranges", "angles"}
    for values in scan.data.values():
        assert values.shape == (2,) and values.dtype == np.float32
        assert values.flags.c_contiguous
    np.testing.assert_allclose(scan.data["ranges"], [1.75, -1])
    np.testing.assert_allclose(scan.data["angles"], [0, -np.pi / 2], atol=1e-7)
    assert cloud.data.shape == (1, 3) and cloud.data.dtype == np.float32
    assert cloud.data.flags.c_contiguous
    np.testing.assert_allclose(cloud.data, [[1.75, 0, 0]], atol=1e-7)


def test_native_lidar_parent_body_frame():
    import mujoco
    import numpy as np

    from mj_devkit.output import setup_output

    model = mujoco.MjModel.from_xml_string("""
    <mujoco>
      <worldbody>
        <body name="scan" pos="3 4 1" euler="0 0 90">
          <site name="beam" pos=".5 .25 .5" zaxis="0 1 0"/>
        </body>
        <geom type="sphere" pos=".5 4.5 1.5" size=".25"/>
      </worldbody>
      <sensor>
        <rangefinder site="beam"/>
      </sensor>
    </mujoco>
    """)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    frames = []
    output = setup_output(model=model, data=data, cameras=(), joint=False, imu=False)
    output.register(frames.append)
    output.step(.25)
    scan, cloud = frames
    np.testing.assert_allclose(scan.data["angles"], [np.pi / 2])
    np.testing.assert_allclose(cloud.data, [[.5, 2.25, .5]])
