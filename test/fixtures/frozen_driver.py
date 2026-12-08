"""Keep the engine and transport live while freezing the native physics step."""

import mujoco

from mj_devkit.default_driver import DefaultSceneDriver


class FrozenDriver(DefaultSceneDriver):
    def setup(self, model, data):
        mujoco.mj_step = lambda *_: None
        print("Frozen physics installed", flush=True)
