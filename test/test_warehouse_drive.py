from pathlib import Path

import mujoco

from mj_devkit.scene import build_mjcf, load_scene
from mjviz.ros import camera_bot_names


def test_warehouse_robot_drives_into_floor_pallet(tmp_path):
    example = Path("example").resolve()
    scene = build_mjcf(load_scene(example / "warehouse_pushback.yaml"), tmp_path, [example])
    model = mujoco.MjModel.from_xml_path(str(scene))
    data = mujoco.MjData(model)
    actuators = camera_bot_names(model)
    assert actuators is not None
    pallet = data.body("object_3_1_pallet")
    mujoco.mj_forward(model, data)
    start = pallet.xpos[0]
    for name in actuators[:2]:
        data.actuator(name).ctrl[0] = 8
    for _ in range(2000):
        mujoco.mj_step(model, data)
    assert data.body("robot_chassis").xpos[0] > 1.5
    assert pallet.xpos[0] - start > .3
