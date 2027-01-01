"""Discovered MJCF sensors and on-demand Python frames."""

import os
from collections import defaultdict
from functools import partial
from typing import NamedTuple

from .joint_state import joint_state

KINDS = {"rgb", "depth", "joint_state", "imu", "lidar_2d", "lidar_3d"}


class Reading(NamedTuple):
    data: object
    stamp: float
    physics_step: int | None
    stamp_estimated: bool


class Frame(NamedTuple):
    name: str
    kind: str
    stamp: float
    data: object
    physics_step: int | None = None
    stamp_estimated: bool = True


def _normalize_rgb(data):
    import numpy as np

    arr = np.asarray(data)
    if arr.ndim != 3 or arr.shape[2] not in (3, 4):
        raise ValueError(
            f"rgb reading must be (H, W, 3|4), got shape {arr.shape}"
        )
    return np.ascontiguousarray(arr[:, :, :3], dtype=np.uint8)


def _normalize_depth(data):
    import numpy as np

    arr = np.asarray(data)
    if arr.ndim == 3 and arr.shape[2] == 1:
        arr = arr[:, :, 0]
    if arr.ndim != 2:
        raise ValueError(
            f"depth reading must be (H, W) or (H, W, 1), got {arr.shape}"
        )
    return np.ascontiguousarray(arr, dtype=np.float32)


def _normalize_joint_state(data):
    out = {}
    for key in ("names", "positions", "velocities", "efforts"):
        if key not in data:
            raise ValueError(f"joint_state reading is missing {key!r}")
        out[key] = list(data[key])
    sizes = {len(v) for v in out.values()}
    if len(sizes) != 1:
        raise ValueError(f"joint_state fields differ in length: {sizes}")
    return out


def _normalize_imu(data):
    sizes = {"lin_acc": 3, "ang_vel": 3, "orientation": 4}
    out = {}
    for key, size in sizes.items():
        if key == "orientation" and data.get(key) is None:
            out[key] = None
            continue
        if key not in data:
            raise ValueError(f"imu reading is missing {key!r}")
        values = [float(v) for v in data[key]]
        if len(values) != size:
            raise ValueError(
                f"imu {key!r} needs {size} values, got {len(values)}"
            )
        out[key] = values
    return out


def _normalize_lidar_3d(data):
    import numpy as np

    points = np.asarray(data, dtype=np.float32)
    if points.ndim != 2 or points.shape[1] != 3:
        raise ValueError(f"lidar_3d points must be (N, 3), got {points.shape}")
    if not np.isfinite(points).all():
        raise ValueError("lidar_3d points must be finite")
    return np.ascontiguousarray(points)


def _normalize_lidar_2d(data):
    import numpy as np

    scan = {}
    for key in ("ranges", "angles"):
        if key not in data:
            raise ValueError(f"lidar_2d reading is missing {key!r}")
        vector = np.asarray(data[key], dtype=np.float32)
        if vector.ndim != 1 or not np.isfinite(vector).all():
            raise ValueError(f"lidar_2d {key} must be a finite (N,) vector")
        scan[key] = np.ascontiguousarray(vector)
    if scan["ranges"].shape != scan["angles"].shape:
        raise ValueError("lidar_2d ranges and angles must have equal lengths")
    return scan


_NORMALIZERS = {
    "rgb": _normalize_rgb,
    "depth": _normalize_depth,
    "joint_state": _normalize_joint_state,
    "imu": _normalize_imu,
    "lidar_3d": _normalize_lidar_3d,
    "lidar_2d": _normalize_lidar_2d,
}


def resolve_output_mode(environ=None):
    env = os.environ if environ is None else environ
    mode = env.get("MJ_OUTPUT_MODE", "python")
    if mode != "python":
        raise ValueError(f"MJ_OUTPUT_MODE={mode!r}; allowed: python")
    return mode


class OutputHub:
    mode = "python"

    def __init__(self, sources=(), close=lambda: None, native_count=0, refresh=None):
        self.sources = sources
        self.close = close
        self.subscribers = []
        self.native_count = native_count
        self.refresh = refresh

    def register(self, callback, kinds=None):
        kinds = None if kinds is None else frozenset(kinds)
        if kinds is not None and kinds - KINDS:
            raise ValueError(f"Unknown output kinds: {sorted(kinds - KINDS)}")
        self.subscribers.append((callback, kinds))

    def unregister(self, callback):
        self.subscribers = [(cb, kinds) for cb, kinds in self.subscribers if cb != callback]

    def emit(self, stamp, sources, *, physics_step=None):
        subscribers = tuple(self.subscribers)
        for name, kind, read in sources:
            callbacks = [cb for cb, kinds in subscribers if kinds is None or kind in kinds]
            if not callbacks:
                continue
            if kind not in _NORMALIZERS:
                raise ValueError(f"Unknown output kind: {kind!r}")
            reading = read()
            if reading is None:
                continue
            if not isinstance(reading, Reading):
                if stamp is None or physics_step is None:
                    raise ValueError("An untimed reader needs a readout stamp and physics_step")
                reading = Reading(reading, float(stamp), int(physics_step), True)
            frame = Frame(name, kind, reading.stamp, _NORMALIZERS[kind](reading.data),
                          reading.physics_step, reading.stamp_estimated)
            for callback in callbacks:
                callback(frame)

    def step(self, stamp, *, physics_step=None, synchronized=False):
        refreshed = False

        def read_at_step(read, exact):
            nonlocal refreshed
            if exact and not refreshed:
                self.refresh()
                refreshed = True
            value = read()
            if value is None or isinstance(value, Reading):
                return value
            return Reading(value, stamp, physics_step, not exact)

        sources = (
            (name, kind, partial(read_at_step, read, synchronized and index < self.native_count))
            for index, (name, kind, read) in enumerate(self.sources)
        )
        self.emit(stamp, sources, physics_step=physics_step)


def setup_output(environ=None, *, model=None, data=None, cameras=None, joint=True,
                 imu=True, lidars=True, sources=()):
    """Select camera names and sensor groups, or accept explicit reader triples."""
    resolve_output_mode(environ)
    if model is None:
        return OutputHub(tuple(sources))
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
            if "lin_acc" in channels and "ang_vel" in channels:
                name = self.model.site(site).name or f"site_{site}"
                yield name, "imu", partial(self.imu, channels)
        for body, sensors in scans.items():
            name = self.model.body(body).name or f"body_{body}"
            for kind in ("lidar_2d", "lidar_3d"):
                yield name, kind, partial(self.lidar, body, sensors, kind)

    def imu(self, channels):
        reading = {field: self.data.sensor(sensor).data.tolist()
                   for field, sensor in channels.items()}
        reading.setdefault("orientation", None)
        return reading

    def lidar(self, body, sensors, kind):
        import numpy as np

        ids, sites = zip(*sensors)
        ranges = np.array([self.data.sensor(i).data[0] for i in ids], dtype=np.float32)
        rotations = self.data.site_xmat[list(sites)].reshape(-1, 3, 3)
        body_rotation = self.data.xmat[body].reshape(3, 3)
        directions = rotations[:, :, 2] @ body_rotation
        if kind == "lidar_2d":
            return dict(ranges=ranges, angles=np.arctan2(directions[:, 1],
                                                        directions[:, 0]).astype(np.float32))
        valid = ranges >= 0
        origins = (self.data.site_xpos[list(sites)] - self.data.xpos[body]) @ body_rotation
        points = origins + directions * ranges[:, None]
        return np.asarray(points[valid], dtype=np.float32, order="C")
