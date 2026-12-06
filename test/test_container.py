from pathlib import Path
import re
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def test_container_stages_and_gui_mount():
    assert (ROOT / "Dockerfile").is_file(), "MuJoCo Dockerfile is missing"
    docker = (ROOT / "Dockerfile").read_text()
    assert 'ARG BASE_IMAGE="osrf/ros:jazzy-desktop-full"' in docker
    for stage in ("gui", "headless", "stream"):
        assert re.search(rf'^FROM devel AS {stage}\nCMD \["mj-up", "{stage}"\]$', docker, re.M)
    for package in ("ros-jazzy-mujoco-vendor", "ros-jazzy-mujoco-ros2-control"):
        assert package in docker
    with (ROOT / "setup.toml").open("rb") as config:
        settings = tomllib.load(config)
    assert settings["gui"]["mode"] == "off"
    assert settings["stage:gui"]["gui.mode"] == "force"
