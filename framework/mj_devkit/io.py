"""Resolve the optional simulation IO plugin."""

import importlib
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


def attach_io(sim, cleanup):
    plugin = load_io_plugin(sim.config.ros)
    if plugin:
        sim.publisher = plugin(sim.model, sim.data, sim.config)
        if sim.publisher is not None:
            cleanup(sim.publisher.close)
