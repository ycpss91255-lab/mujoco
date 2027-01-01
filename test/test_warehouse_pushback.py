from pathlib import Path

import mujoco

from mj_devkit.output import setup_output
from mj_devkit.scene import build_mjcf, load_scene


def test_warehouse_pushback_compiles_with_pallets_and_sensors(tmp_path):
    entry = Path("example/warehouse_pushback.yaml")
    scene = load_scene(entry)
    assert scene["objects"][1]["count"] == 3
    assert scene["objects"][1]["spacing"] == [0, 0.2, 0]
    model = mujoco.MjModel.from_xml_path(str(build_mjcf(scene, tmp_path, [entry.parent])))
    assert model.ncam == 1
    assert model.nsensor == 5
    assert set(model.sensor_type) == {int(mujoco.mjtSensor.mjSENS_RANGEFINDER),
                                     int(mujoco.mjtSensor.mjSENS_ACCELEROMETER),
                                     int(mujoco.mjtSensor.mjSENS_GYRO)}
    data = mujoco.MjData(model)
    for _ in range(120):
        mujoco.mj_step(model, data)
    assert data.time > 0
    assert not any(data.warning.number)


def test_warehouse_pushback_discovers_imu(tmp_path):
    entry = Path("example/warehouse_pushback.yaml")
    xml = build_mjcf(load_scene(entry), tmp_path, [entry.parent])
    model = mujoco.MjModel.from_xml_path(str(xml))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    output = setup_output(model=model, data=data)
    imus = {(name, kind): read for name, kind, read in output.sources if kind == "imu"}
    assert list(imus) == [("robot_imu", "imu")]
    reading = imus["robot_imu", "imu"]()
    for field in ("lin_acc", "ang_vel"):
        assert len(reading[field]) == 3
        assert all(isinstance(value, float) for value in reading[field])
    assert reading["orientation"] is None
