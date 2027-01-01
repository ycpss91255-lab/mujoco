import numpy as np
import pytest

from mj_devkit import output


@pytest.mark.parametrize(("kind", "raw", "expected"), [
    ("rgb", np.ones((2, 3, 4)), np.ones((2, 3, 3), dtype=np.uint8)),
    ("depth", [[[2.5], [np.inf]]], np.array([[2.5, np.inf]], dtype=np.float32)),
    ("joint_state", dict(names=("j",), positions=(1,), velocities=(2,), efforts=(3,)),
     dict(names=["j"], positions=[1], velocities=[2], efforts=[3])),
    ("imu", dict(lin_acc=(1, 2, 3), ang_vel=(4, 5, 6), orientation=(1, 0, 0, 0)),
     dict(lin_acc=[1., 2., 3.], ang_vel=[4., 5., 6.], orientation=[1., 0., 0., 0.])),
    ("lidar_2d", dict(ranges=[-1, 2], angles=[0, 1]),
     dict(ranges=np.array([-1, 2], np.float32), angles=np.array([0, 1], np.float32))),
    ("lidar_3d", np.arange(6).reshape(3, 2).T,
     np.arange(6, dtype=np.float32).reshape(3, 2).T),
])
def test_emit_normalizes_each_kind(kind, raw, expected):
    hub = output.setup_output({})
    assert callable(getattr(hub, "emit", None))
    frames = []
    hub.register(frames.append)
    hub.emit(1.25, [("sensor", kind, lambda: raw)], physics_step=20)
    frame, = frames
    assert (frame.name, frame.kind, frame.stamp, frame.physics_step, frame.stamp_estimated) == (
        "sensor", kind, 1.25, 20, True)
    if isinstance(expected, dict):
        assert frame.data.keys() == expected.keys()
        pairs = [(frame.data[key], value) for key, value in expected.items()]
    else:
        pairs = [(frame.data, expected)]
    for actual, value in pairs:
        if isinstance(value, np.ndarray):
            assert actual.dtype == value.dtype and actual.flags.c_contiguous
            np.testing.assert_array_equal(actual, value)
        else:
            assert isinstance(actual, list) and actual == value


@pytest.mark.parametrize("extra", [{}, {"orientation": None}])
def test_normalize_imu_unknown_orientation(extra):
    reading = dict(lin_acc=(1, 2, 3), ang_vel=(4, 5, 6), **extra)
    assert output._normalize_imu(reading) == dict(
        lin_acc=[1., 2., 3.], ang_vel=[4., 5., 6.], orientation=None)


@pytest.mark.parametrize("field,size", [("lin_acc", 3), ("ang_vel", 3), ("orientation", 4)])
def test_normalize_imu_validates_channels(field, size):
    reading = dict(lin_acc=[0] * 3, ang_vel=[0] * 3)
    if field != "orientation":
        with pytest.raises(ValueError, match=field):
            output._normalize_imu({key: value for key, value in reading.items() if key != field})
    for length in (size - 1, size + 1):
        with pytest.raises(ValueError, match=field):
            output._normalize_imu({**reading, field: [0] * length})


def test_filtered_emit_and_unregister_preserve_reader_timing():
    hub = output.setup_output({})
    assert callable(getattr(hub, "emit", None))
    frames = []
    calls = []
    sources = [
        ("color", "rgb", lambda: pytest.fail("unsubscribed reader called")),
        ("depth", "depth", lambda: calls.append(1) or output.Reading([[2]], .5, 10, False)),
        ("waiting", "depth", lambda: None),
    ]
    hub.register(frames.append, kinds=iter(["depth"]))
    hub.emit(1.25, sources, physics_step=20)
    frame, = frames
    assert tuple(frame)[:3] == ("depth", "depth", .5)
    assert (frame.physics_step, frame.stamp_estimated) == (10, False)
    hub.unregister(frames.append)
    hub.emit(2.5, sources, physics_step=40)
    assert calls == [1]
    assert len(frames) == 1


def test_emit_requires_timing_for_raw_payload_and_checks_shape():
    hub = output.setup_output({})
    assert callable(getattr(hub, "emit", None))
    hub.register(lambda frame: None)
    source = [("sensor", "depth", lambda: np.zeros((2, 3, 3)))]
    with pytest.raises(ValueError, match="stamp and physics_step"):
        hub.emit(0., source)
    with pytest.raises(ValueError, match="depth reading"):
        hub.emit(0., source, physics_step=0)
    with pytest.raises(ValueError, match="invalid"):
        hub.register(lambda frame: None, kinds=["invalid"])


def test_plugin_handoff_and_writeback(monkeypatch, tmp_path):
    from mj_devkit import MjDriver
    from mj_devkit import io

    model_path = tmp_path / "drive.xml"
    model_path.write_text("""
    <mujoco>
      <default><geom contype="0" conaffinity="0"/></default>
      <worldbody>
        <body><joint name="arm"/><geom size=".1"/></body>
        <body><joint name="lift" type="slide"/><geom size=".1"/></body>
        <body><joint name="tool"/><geom size=".1"/></body>
        <body><joint name="left"/><geom size=".1"/></body>
        <body><joint name="right"/><geom size=".1"/></body>
      </worldbody>
      <actuator>
        <position joint="arm" kp="10" gear="2"/>
        <velocity joint="lift" kv="3"/>
        <motor joint="tool" gear="4"/>
        <velocity name="left_motor" joint="left" kv="2" ctrlrange="-3 3"/>
        <velocity name="right_motor" joint="right" kv="2"/>
        <motor joint="arm"/>
      </actuator>
    </mujoco>
    """)
    scene = tmp_path / "scene.yaml"
    scene.write_text("""
robot:
  model: drive.xml
  chassis:
    left_actuator: left_motor
    right_actuator: right_motor
    wheel_radius: 0.1
    track_width: 0.4
""")
    attached, registered, closed, frames, steps = [], [], [], [], []

    class Plugin:
        def register_output(self, hub):
            registered.append(hub)
            hub.register(frames.append, kinds=["joint_state"])

        def get_joint_commands(self):
            steps.append(self.data.time)
            return {
                "robot_arm": {"position": .25, "effort": .1},
                "robot_lift": {"velocity": .4, "position": 99.},
                "robot_tool": {"effort": 2.},
            }

        def get_cmd_vel(self):
            return (.4, -1.)

        def close(self):
            closed.append(True)

    def hook(model, data, config):
        attached.append((model, data, config))
        plugin = Plugin()
        plugin.data = data
        return plugin

    monkeypatch.setattr(io, "load_io_plugin", lambda: hook)

    class Driver(MjDriver):
        def setup(self, model, data):
            assert attached == [(model, data, self.sim.config)]
            assert registered == [self.output]
            assert self.sim.config.entry.name == "scene.xml"

        async def main(self):
            await self.sim.run(should_quit=lambda: self.sim.physics_step >= 3)
            np.testing.assert_allclose(self.sim.data.ctrl, [.5, .4, .5, 3., 2., .1])
            assert self.sim.data.qpos[0] > 0
            assert len(steps) == self.sim.physics_step
            np.testing.assert_allclose(np.diff(steps), self.sim.model.opt.timestep)

    assert Driver(scene).run() == 0
    assert closed == [True]
    assert len(steps) >= 3
    assert steps[0] == 0
    assert frames[0].physics_step >= 1
