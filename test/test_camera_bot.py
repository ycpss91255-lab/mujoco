from pathlib import Path

import mujoco
import numpy as np

from mj_devkit.scene import build_mjcf, load_scene
from mjviz.ros import wheel_targets


def test_camera_bot_moves_with_differential_drive(tmp_path):
    scene = Path("example/camera_bot.yaml").resolve()
    entry = build_mjcf(load_scene(scene), tmp_path, [scene.parent])
    model = mujoco.MjModel.from_xml_path(str(entry))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    before = data.body("robot_base").xpos.copy()
    assert model.camera("robot_camera").id >= 0
    data.ctrl[:] = wheel_targets(.3, 0.)
    mujoco.mj_step(model, data, nstep=round(2 / model.opt.timestep))
    displacement = data.body("robot_base").xpos - before
    assert displacement[0] > .05
    assert np.linalg.norm(displacement[1:]) < .1
    assert wheel_targets(0, 1)[0] < 0 < wheel_targets(0, 1)[1]
