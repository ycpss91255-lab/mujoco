"""Resolve the optional simulation IO plugin."""

import importlib
import inspect
import math
import os
import re
import warnings


def load_io_plugin(legacy_ros=False):
    path = os.getenv("MJ_IO_PLUGIN", "")
    if not path and legacy_ros:
        warnings.warn("MJ_ROS is deprecated; use MJ_IO_PLUGIN=mjviz.ros:setup_ros",
                      DeprecationWarning, stacklevel=2)
        path = "mjviz.ros:setup_ros"
    if not path:
        return None
    if not re.fullmatch(r"[\w.]+:\w+", path):
        raise ValueError("MJ_IO_PLUGIN must be module:function")
    module, name = path.split(":")
    try:
        hook = getattr(importlib.import_module(module), name)
    except (ImportError, AttributeError) as error:
        raise ValueError(f"MJ_IO_PLUGIN cannot load {path!r}") from error
    if not callable(hook):
        raise ValueError(f"MJ_IO_PLUGIN {path!r} is not callable")
    return hook


def _joint_drives(model):
    import mujoco

    for index, transmission in enumerate(model.actuator_trntype):
        if transmission not in (int(mujoco.mjtTrn.mjTRN_JOINT), int(mujoco.mjtTrn.mjTRN_JOINTINPARENT)):
            continue
        joint = model.joint(model.actuator_trnid[index, 0])
        if int(joint.type[0]) not in (int(mujoco.mjtJoint.mjJNT_HINGE), int(mujoco.mjtJoint.mjJNT_SLIDE)):
            continue
        if (model.actuator_dyntype[index] != int(mujoco.mjtDyn.mjDYN_NONE)
                or model.actuator_gaintype[index] != int(mujoco.mjtGain.mjGAIN_FIXED)):
            continue
        gain = model.actuator_gainprm[index, 0]
        gear = model.actuator_gear[index, 0]
        if gain == 0 or gear == 0:
            continue
        bias = model.actuator_biastype[index]
        offset, stiffness, damping = model.actuator_biasprm[index, :3]
        if bias == int(mujoco.mjtBias.mjBIAS_NONE):
            mode, scale = "effort", 1 / (gain * gear)
        elif bias == int(mujoco.mjtBias.mjBIAS_AFFINE) and offset == 0 and stiffness < 0:
            mode, scale = "position", -stiffness * gear / gain
        elif bias == int(mujoco.mjtBias.mjBIAS_AFFINE) and offset == stiffness == 0 and damping < 0:
            mode, scale = "velocity", -damping * gear / gain
        else:
            continue
        yield index, joint.name or f"joint_{joint.id}", mode, scale


def _command_step(model, data, chassis, plugin):
    get_joints = getattr(plugin, "get_joint_commands", None)
    get_velocity = getattr(plugin, "get_cmd_vel", None) if chassis is not None else None
    if get_joints is None and get_velocity is None:
        return None
    drives = tuple(_joint_drives(model))
    if get_velocity is not None:
        import mujoco

        wheel_ids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, name)
                     for name in (chassis.left_actuator, chassis.right_actuator)]
        wheel_scales = {index: scale for index, _, mode, scale in drives
                        if mode == "velocity"
                        and model.jnt_type[model.actuator_trnid[index, 0]] == int(mujoco.mjtJoint.mjJNT_HINGE)}
        if any(index not in wheel_scales for index in wheel_ids):
            raise ValueError("robot.chassis requires velocity drives on hinge joints")

    def write(index, target, scale):
        value = target * scale
        if math.isfinite(value):
            if model.actuator_ctrllimited[index]:
                low, high = model.actuator_ctrlrange[index]
                value = min(high, max(low, value))
            data.ctrl[index] = value

    def apply():
        commands = get_joints() if get_joints is not None else None
        if commands:
            for index, joint, mode, scale in drives:
                target = commands.get(joint, {}).get(mode)
                if target is not None:
                    write(index, target, scale)
        velocity = get_velocity() if get_velocity is not None else None
        if velocity is not None:
            linear, angular = velocity
            turn = angular * chassis.track_width / 2
            for index, speed in zip(wheel_ids, (linear - turn, linear + turn)):
                write(index, speed / chassis.wheel_radius, wheel_scales[index])

    return apply


def attach_io(sim, cleanup):
    hook = load_io_plugin(sim.config.ros)
    if hook is None:
        return
    if sim.output is None:
        from .output import setup_output

        sim.output = setup_output(model=sim.model, data=sim.data)
        cleanup(sim.output.close)
        cleanup(setattr, sim, "output", None)

    args = (sim.model, sim.data, sim.config)
    kwargs = {"output_hub": sim.output}
    try:
        signature = inspect.signature(hook)
    except (TypeError, ValueError):
        signature = None
    if signature is not None:
        try:
            signature.bind(*args, **kwargs)
        except TypeError:
            signature.bind(*args)
            kwargs = {}
    plugin = hook(*args, **kwargs)
    close = getattr(plugin, "close", None)
    if close is not None:
        cleanup(close)
    sim.publisher = plugin
    cleanup(setattr, sim, "publisher", None)
    sim.apply_io_commands = _command_step(sim.model, sim.data, sim.config.chassis, plugin)
    cleanup(setattr, sim, "apply_io_commands", None)
