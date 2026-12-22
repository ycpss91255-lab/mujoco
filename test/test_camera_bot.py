from pathlib import Path
from unittest.mock import Mock

import mujoco
import numpy as np

from mj_devkit.io import _command_step
from mj_devkit.scene import build_mjcf, load_scene, scene_chassis


def test_camera_bot_moves_with_differential_drive(tmp_path):
    scene = Path("example/camera_bot.yaml").resolve()
    spec = load_scene(scene)
    entry = build_mjcf(spec, tmp_path, [scene.parent])
    model = mujoco.MjModel.from_xml_path(str(entry))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    before = data.body("robot_base").xpos.copy()
    assert model.camera("robot_camera").id >= 0
    plugin = Mock(spec=["get_cmd_vel"])
    plugin.get_cmd_vel.return_value = (.3, 0.)
    apply = _command_step(model, data, scene_chassis(spec), plugin)
    apply()
    mujoco.mj_step(model, data, nstep=round(2 / model.opt.timestep))
    displacement = data.body("robot_base").xpos - before
    assert displacement[0] > .05
    assert np.linalg.norm(displacement[1:]) < .1
    plugin.get_cmd_vel.return_value = (0., 1.)
    apply()
    assert data.ctrl[0] < 0 < data.ctrl[1]
