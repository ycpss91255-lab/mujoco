"""Discovered MJCF sensors and on-demand Python frames."""

import os
from collections import defaultdict
from functools import partial
from typing import NamedTuple

KINDS = {"rgb", "depth", "joint_state", "imu", "lidar_2d", "lidar_3d"}


class _FrameFields(NamedTuple):
    name: str
    kind: str
    stamp: float
    data: object


class Frame(_FrameFields):
    def __new__(cls, name, kind, stamp, data, *, physics_step=None, stamp_estimated=True):
        frame = super().__new__(cls, name, kind, stamp, data)
        frame.physics_step = physics_step
        frame.stamp_estimated = stamp_estimated
        return frame


def resolve_output_mode(environ=None):
    env = os.environ if environ is None else environ
    mode = env.get("MJ_OUTPUT_MODE", "python")
    if mode != "python":
        raise ValueError(f"MJ_OUTPUT_MODE={mode!r}; allowed: python")
    return mode


class OutputHub:
    mode = "python"

    def __init__(self, sources, close, native_count=0, refresh=None):
        self.sources = sources
        self.close = close
        self.subscribers = []
        self.native_count = native_count
        self.refresh = refresh

    def register(self, callback, kinds=None):
        kinds = KINDS if kinds is None else frozenset(kinds)
        if kinds - KINDS:
            raise ValueError(f"Unknown output kinds: {sorted(kinds - KINDS)}")
        self.subscribers.append((callback, kinds))

    def unregister(self, callback):
        self.subscribers = [(cb, kinds) for cb, kinds in self.subscribers if cb != callback]

    def step(self, stamp, *, physics_step=None, synchronized=False):
        subscribers = tuple(self.subscribers)
        refreshed = False
        for index, (name, kind, read) in enumerate(self.sources):
            callbacks = [cb for cb, kinds in subscribers if kind in kinds]
            if callbacks:
                exact = synchronized and index < self.native_count
                if exact and not refreshed:
                    self.refresh()
                    refreshed = True
                frame = Frame(name, kind, stamp, read(), physics_step=physics_step,
                              stamp_estimated=not exact)
                for callback in callbacks:
                    callback(frame)


def setup_output(environ=None, *, model=None, data=None, cameras=None, joint=True,
                 imu=True, lidars=True, sources=()):
    """Select camera names and sensor groups, or accept explicit reader triples."""
    resolve_output_mode(environ)
    if model is None:
        return OutputHub(tuple(sources), lambda: None)
    import mujoco

    readers = SensorReaders(model, data)
    names = range(model.ncam) if cameras is None else cameras
    discovered = []
    for camera in names:
        name = model.camera(camera).name or f"camera_{camera}"
        for kind in ("rgb", "depth"):
            discovered.append((name, kind, partial(readers.camera, camera, kind)))
    if joint:
        discovered.append(("joint_state", "joint_state", readers.joints))
    discovered.extend(readers.sensors(imu, lidars))
    return OutputHub((*discovered, *sources), readers.close, len(discovered),
                     partial(mujoco.mj_forward, model, data))


class SensorReaders:
    def __init__(self, model, data):
        self.model = model
        self.data = data
        self.renderer = None

    def close(self):
        if self.renderer is not None:
            self.renderer.close()
            self.renderer = None

    def camera(self, camera, kind):
        import mujoco
        import numpy as np

        if self.renderer is None:
            self.renderer = mujoco.Renderer(self.model, height=480, width=640)
        if kind == "depth":
            self.renderer.enable_depth_rendering()
        else:
            self.renderer.disable_depth_rendering()
        self.renderer.update_scene(self.data, camera=camera)
        pixels = self.renderer.render()
        if kind == "depth":
            far = self.model.vis.map.zfar * self.model.stat.extent
            pixels[pixels >= far * .999] = np.inf
        return pixels

    def joints(self):
        from mjviz.ros import joint_state

        names, positions, velocities, efforts = joint_state(self.model, self.data, efforts=True)
        return dict(names=names, positions=positions, velocities=velocities, efforts=efforts)

    def sensors(self, imu, lidars):
        import mujoco

        types = mujoco.mjtSensor
        fields = {types.mjSENS_ACCELEROMETER: "lin_acc", types.mjSENS_GYRO: "ang_vel",
                  types.mjSENS_FRAMEQUAT: "orientation"}
        imus = defaultdict(dict)
        scans = defaultdict(list)
        for i in range(self.model.nsensor):
            kind = types(int(self.model.sensor_type[i]))
            obj = self.model.sensor_objid[i]
            if self.model.sensor_objtype[i] != mujoco.mjtObj.mjOBJ_SITE:
                continue
            if imu and kind in fields:
                imus[obj][fields[kind]] = i
            if lidars and kind == types.mjSENS_RANGEFINDER:
                scans[self.model.site_bodyid[obj]].append((i, obj))
        for site, channels in imus.items():
            if len(channels) == len(fields):
                name = self.model.site(site).name or f"site_{site}"
                yield name, "imu", partial(self.imu, channels)
        for body, sensors in scans.items():
            name = self.model.body(body).name or f"body_{body}"
            for kind in ("lidar_2d", "lidar_3d"):
                yield name, kind, partial(self.lidar, sensors, kind)

    def imu(self, channels):
        return {field: self.data.sensor(sensor).data.tolist()
                for field, sensor in channels.items()}

    def lidar(self, sensors, kind):
        import numpy as np

        ids, sites = zip(*sensors)
        ranges = np.array([self.data.sensor(i).data[0] for i in ids], dtype=np.float32)
        rotations = self.data.site_xmat[list(sites)].reshape(-1, 3, 3)
        directions = rotations[:, :, 2]
        if kind == "lidar_2d":
            return dict(ranges=ranges, angles=np.arctan2(directions[:, 1],
                                                        directions[:, 0]).astype(np.float32))
        valid = ranges >= 0
        points = self.data.site_xpos[list(sites)] + directions * ranges[:, None]
        return np.asarray(points[valid], dtype=np.float32, order="C")
