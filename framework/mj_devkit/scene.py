"""Resolve Scene YAML and assemble a self-contained MJCF directory."""

import math
import os
import shutil
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SpawnSpec:
    name: str
    model: Path
    xyz: tuple
    quat: tuple
    mobility: str | None
    visible: bool = True


@dataclass(frozen=True)
class Chassis:
    left_actuator: str
    right_actuator: str
    wheel_radius: float
    track_width: float


def scene_chassis(scene):
    settings = scene["robot"].get("chassis")
    if settings is None:
        return None
    fields = {"left_actuator", "right_actuator", "wheel_radius", "track_width"}
    if not isinstance(settings, Mapping) or settings.keys() != fields:
        raise ValueError(f"robot.chassis requires {', '.join(sorted(fields))}")
    left, right = settings["left_actuator"], settings["right_actuator"]
    if not all(isinstance(name, str) and name for name in (left, right)) or left == right:
        raise ValueError("robot.chassis requires distinct wheel actuator names")
    radius, track = float(settings["wheel_radius"]), float(settings["track_width"])
    if not all(math.isfinite(value) and value > 0 for value in (radius, track)):
        raise ValueError("robot.chassis wheel_radius and track_width must be finite and positive")
    return Chassis(f"robot_{left}", f"robot_{right}", radius, track)


def _reject_sensors(value):
    if isinstance(value, Mapping):
        if "sensors" in value:
            raise ValueError("sensors must come from the MJCF asset")
        for child in value.values():
            _reject_sensors(child)
    elif isinstance(value, list):
        for child in value:
            _reject_sensors(child)


def load_scene(path):
    import yaml

    scene = yaml.safe_load(Path(path).read_text())
    if not isinstance(scene, Mapping):
        raise ValueError("Scene YAML must contain a mapping")
    _reject_sensors(scene)
    return scene


def resolve_model_path(model, roots):
    if not isinstance(model, str) or not model:
        raise ValueError("Each scene asset needs a model path")
    package = model.startswith("package://")
    path = Path(model.removeprefix("package://"))
    if package and (path.is_absolute() or len(path.parts) < 2 or ".." in path.parts):
        raise ValueError(f"Invalid package URI: {model}")
    candidates = [path] if path.is_absolute() else [root / path for root in roots]
    for candidate in candidates:
        if candidate.suffix.lower() == ".xml" and candidate.is_file():
            return candidate.resolve()
    raise FileNotFoundError(f"Model {model!r} not found (searched: {', '.join(map(str, roots))})")


def _vector(values):
    if not isinstance(values, (list, tuple)) or len(values) != 3:
        raise ValueError("xyz, rpy and spacing must contain three numbers")
    result = tuple(float(value) for value in values)
    if not all(math.isfinite(value) for value in result):
        raise ValueError("xyz, rpy and spacing must be finite")
    return result


def rpy_to_quat(rpy):
    roll, pitch, yaw = (math.radians(value) / 2 for value in _vector(rpy))
    cr, cp, cy = map(math.cos, (roll, pitch, yaw))
    sr, sp, sy = map(math.sin, (roll, pitch, yaw))
    return (cr * cp * cy + sr * sp * sy, sr * cp * cy - cr * sp * sy,
            cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy)


def to_spawn_specs(scene, roots=None):
    """Expand robot and object poses without importing MuJoCo."""
    _reject_sensors(scene)
    if roots is None:
        roots = os.getenv("MODEL_PATH", "").split(os.pathsep)
    roots = [Path(root) for root in roots if root]
    robot, objects = scene.get("robot"), scene.get("objects", [])
    if not isinstance(robot, Mapping) or not isinstance(objects, list):
        raise ValueError("Scene requires a robot mapping and an optional objects list")
    specs = []
    for index, entry in enumerate([robot, *objects]):
        if not isinstance(entry, Mapping):
            raise ValueError("Each object must contain a mapping")
        model = resolve_model_path(entry.get("model"), roots)
        variant = entry.get("variant")
        if variant is not None:
            if not isinstance(variant, str) or not variant or Path(variant).name != variant:
                raise ValueError("variant must be a sibling MJCF variant name")
            model = resolve_model_path(str(model.with_stem(f"{model.stem}.{variant}")), roots)
        overrides = entry.get("spawn_overrides", {})
        if not isinstance(overrides, Mapping):
            raise ValueError("spawn_overrides must contain a mapping")
        for key in overrides:
            if key != "visible":
                raise ValueError(f"Unsupported spawn_overrides key: {key!r}; allowed: visible")
        visible = overrides.get("visible", True)
        if not isinstance(visible, bool):
            raise ValueError("spawn_overrides.visible must be a boolean")
        pose = entry.get("pose", {})
        if not isinstance(pose, Mapping):
            raise ValueError("pose must contain an xyz/rpy mapping")
        xyz = _vector(pose.get("xyz", (0, 0, 0)))
        quat = rpy_to_quat(pose.get("rpy", (0, 0, 0)))
        spacing = _vector(entry.get("spacing", (0, 0, 0)))
        count = entry.get("count", 1) if index else 1
        mobility = entry.get("mobility")
        if type(count) is not int or count < 1 or mobility not in (None, "dynamic", "static"):
            raise ValueError("count must be positive and mobility must be static or dynamic")
        for instance in range(count):
            name = f"object_{index}_{instance + 1}" if index else "robot"
            position = tuple(base + instance * delta for base, delta in zip(xyz, spacing))
            specs.append(SpawnSpec(name, model, position, quat, mobility, visible))
    return specs


def _stage_assets(child, source, stage, name):
    for elements, directory in (
        ((*child.meshes, *child.skins), child.meshdir),
        ((*child.textures, *child.hfields), child.texturedir),
    ):
        for asset in elements:
            for field in ("file", "fileleft", "fileright", "fileup", "filedown", "filefront", "fileback"):
                filename = getattr(asset, field, "")
                if not filename:
                    continue
                path = Path(filename)
                if child.strippath:
                    path = Path(path.name)
                path = (source.parent / directory / path).resolve()
                relative = Path("assets") / name
                if path.is_relative_to(source.parent):
                    relative /= path.relative_to(source.parent)
                else:
                    import hashlib

                    relative /= Path(hashlib.sha256(str(path).encode()).hexdigest()) / path.name
                target = stage / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
                setattr(asset, field, relative.as_posix())
    child.meshdir = child.texturedir = ""
    child.modelfiledir = ""
    child.strippath = False


def build_mjcf(scene, stage, roots=None):
    """Flatten includes with MjSpec and stage file assets under the emitted MJCF."""
    import mujoco

    stage = Path(stage)
    stage.mkdir(parents=True, exist_ok=True)
    model = mujoco.MjSpec()
    model.modelname = "Scene"
    model.visual.global_.offwidth = 640
    model.visual.global_.offheight = 480
    environment = scene.get("environment") or {}
    if not isinstance(environment, Mapping):
        raise ValueError("environment must contain a mapping")
    if environment.get("ground_plane", True):
        model.worldbody.add_geom(name="ground", type=mujoco.mjtGeom.mjGEOM_PLANE,
                                 size=[8, 8, .1], rgba=[.22, .26, .31, 1])
    light = environment.get("light", True)
    if light:
        options = light if isinstance(light, Mapping) else {}
        model.worldbody.add_light(name="sun", pos=options.get("pos", [0, 0, 6]),
                                  dir=options.get("dir", [0, 0, -1]))
    for spawn in to_spawn_specs(scene, roots):
        child = mujoco.MjSpec.from_file(str(spawn.model))
        if not spawn.visible:
            for geom in child.geoms:
                # Materials can supply their own alpha. Detach them from hidden geoms.
                geom.material = ""
                geom.rgba = [0, 0, 0, 0]
        _stage_assets(child, spawn.model, stage, spawn.name)
        parent = model.worldbody
        if spawn.mobility is not None:
            for joint in list(child.joints):
                if joint.type == mujoco.mjtJoint.mjJNT_FREE:
                    child.delete(joint)
        if spawn.mobility == "dynamic":
            parent = parent.add_body(name=spawn.name, pos=spawn.xyz, quat=spawn.quat)
            parent.add_freejoint()
            frame = parent.add_frame()
        else:
            frame = parent.add_frame(pos=spawn.xyz, quat=spawn.quat)
        model.attach(child, frame=frame, prefix=f"{spawn.name}_")
    entry = stage / "scene.xml"
    model.modelfiledir = str(stage.resolve())
    with mujoco.MjVfs() as vfs:
        for asset in stage.glob("assets/**/*"):
            if asset.is_file():
                vfs[asset.relative_to(stage).as_posix()] = asset.read_bytes()
        model.compile(vfs=vfs)
    model.to_file(str(entry))
    mujoco.MjModel.from_xml_path(str(entry))
    return entry
