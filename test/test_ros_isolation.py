import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from mj_devkit.io import load_io_plugin
from mjviz.ros import setup_ros


ROOT = Path(__file__).resolve().parents[1]
DEFAULTS = {"ROS_DOMAIN_ID": "37", "ROS_AUTOMATIC_DISCOVERY_RANGE": "LOCALHOST"}
OVERRIDE = {"ROS_DOMAIN_ID": "51", "ROS_AUTOMATIC_DISCOVERY_RANGE": "SUBNET"}


def discovery_env():
    return {key: os.getenv(key) for key in DEFAULTS}


class TestRosIsolation(unittest.TestCase):
    def test_setup_defaults_for_compose_and_image(self):
        with (ROOT / "setup.toml").open("rb") as config_file:
            config = tomllib.load(config_file)
        environment = dict(value.split("=", 1) for value in config["environment"].values())
        self.assertEqual({key: environment.get(key) for key in DEFAULTS}, DEFAULTS)

    def test_mj_up_for_viewer_and_scene(self):
        for args in (["stream"], ["scene", "warehouse.yaml"]):
            for override in ({}, OVERRIDE):
                with self.subTest(args=args, override=override):
                    with tempfile.TemporaryDirectory() as directory:
                        probe = Path(directory) / "probe"
                        probe.write_text("#!/bin/sh\nprintenv ROS_DOMAIN_ID ROS_AUTOMATIC_DISCOVERY_RANGE\n")
                        probe.chmod(0o700)
                        process = subprocess.run(
                            [ROOT / "script/mj-up", *args],
                            env={"PATH": os.environ["PATH"], "MJ_PYTHON": str(probe), **override},
                            capture_output=True, text=True, check=False,
                        )
                    self.assertEqual(process.stdout.splitlines(), list((override or DEFAULTS).values()))
                    self.assertEqual(process.returncode, 0, process.stderr)

    def test_mj_up_sets_discovery_before_jazzy_setup(self):
        launcher_source = (ROOT / "script/mj-up").read_text()
        with tempfile.TemporaryDirectory() as directory:
            entrypoint = Path(directory) / "entrypoint.sh"
            entrypoint.write_text(
                'export ROS_AUTOMATIC_DISCOVERY_RANGE="${ROS_AUTOMATIC_DISCOVERY_RANGE:-SUBNET}"\n'
                'export ROS_SETUP_SOURCED=yes\n'
            )
            probe = Path(directory) / "probe"
            probe.write_text("#!/bin/sh\nprintenv ROS_SETUP_SOURCED ROS_DOMAIN_ID ROS_AUTOMATIC_DISCOVERY_RANGE\n")
            probe.chmod(0o700)
            launcher = Path(directory) / "mj-up"
            launcher.write_text(launcher_source.replace("/entrypoint.sh", str(entrypoint)))
            for args, route in (
                (["scene", "warehouse.yaml"], {"MJ_IO_PLUGIN": "mjviz.ros:setup_ros"}),
                (["stream"], {"MJ_ROS": "1"}),
            ):
                for override in ({}, OVERRIDE):
                    with self.subTest(route=route, override=override):
                        process = subprocess.run(
                            ["bash", launcher, *args],
                            env={
                                "PATH": os.environ["PATH"], "MJ_PYTHON": str(probe),
                                **route, **override,
                            },
                            capture_output=True, text=True, check=True,
                        )
                        self.assertEqual(
                            process.stdout.splitlines(), ["yes", *(override or DEFAULTS).values()]
                        )

    def test_direct_ros_plugin_and_legacy_alias(self):
        for route in ("direct", "plugin", "legacy"):
            for override in ({}, OVERRIDE):
                with self.subTest(route=route, override=override):
                    rclpy = Mock()
                    rclpy.init.side_effect = lambda **kwargs: self.assertEqual(
                        discovery_env(), override or DEFAULTS
                    )
                    modules = {
                        "rclpy": rclpy,
                        "rosgraph_msgs.msg": SimpleNamespace(Clock=object),
                        "sensor_msgs.msg": SimpleNamespace(JointState=object),
                    }
                    model = Mock()
                    model.actuator.side_effect = KeyError
                    with patch.dict(os.environ, override, clear=True), patch.dict(sys.modules, modules):
                        if route == "direct":
                            hook = setup_ros
                        elif route == "plugin":
                            os.environ["MJ_IO_PLUGIN"] = "mjviz.ros:setup_ros"
                            hook = load_io_plugin()
                        else:
                            with self.assertWarns(DeprecationWarning):
                                hook = load_io_plugin(legacy_ros=True)
                        hook(model, None, None)
                    rclpy.init.assert_called_once()
