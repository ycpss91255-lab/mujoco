from pathlib import Path

import mujoco

from mj_devkit.scene import build_mjcf, load_scene, scene_chassis


def test_warehouse_robot_drives_into_floor_pallet(tmp_path):
    example = Path("example").resolve()
    spec = load_scene(example / "warehouse_pushback.yaml")
    scene = build_mjcf(spec, tmp_path, [example])
    model = mujoco.MjModel.from_xml_path(str(scene))
    data = mujoco.MjData(model)
    chassis = scene_chassis(spec)
    pallet = data.body("object_3_1_pallet")
    mujoco.mj_forward(model, data)
    start = pallet.xpos[0]
    for name in (chassis.left_actuator, chassis.right_actuator):
        data.actuator(name).ctrl[0] = 8
    for _ in range(2000):
        mujoco.mj_step(model, data)
    assert data.body("robot_chassis").xpos[0] > 1.5
    assert pallet.xpos[0] - start > .3
