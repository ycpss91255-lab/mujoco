import json
import os
from pathlib import Path
import re
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def commands(tmp_path, monkeypatch):
    for key in ("MUJOCO_DOCKER_LABELS", "MUJOCO_DOCKER_BUILDER", "STREAM_IMAGE",
                "CONTAINER_OWNER", "MUJOCO_GUI_TEST_OWNER", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("ROS_STREAM_IMAGE", "ros-stream")
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    monkeypatch.setenv("LOG", str(tmp_path / "calls"))
    for name, body in {
        "curl": "exit 0",
        "git": "echo revision",
        "python3": "echo 1234",
        "docker": r"""
case "$1" in
  build|buildx|run)
    printf '%s\0' "$@" >> "$LOG"
    printf '\0' >> "$LOG"
    case "$*" in
      *'--target stream .'*) echo 'MUJOCO_REVISION must be a full 40-character git commit SHA'; exit 1 ;;
      *'printenv'*) echo revision ;;
      *'topic list'*)
        if [[ "$*" == *'ROS_DOMAIN_ID=73'*LOCALHOST* ]]; then printf '/clock\n/cmd_vel\n'; fi ;;
    esac ;;
  image) echo revision ;;
  top) exit 42 ;;
  exec)
    case "$*" in
      *printenv*) printf '73\nLOCALHOST\n' ;;
      *joint_states*) echo robot_left_wheel_joint ;;
      *camera_subscriber*) echo '[FRAME OK] 640x480 encoding=rgb8' ;;
      *'mj-up scene'*) sleep .1 ;;
    esac ;;
esac
""",
    }.items():
        path = tmp_path / name
        path.write_text("#!/bin/bash\n" + body)
        path.chmod(0o755)
    return tmp_path


def run_script(directory, script):
    return subprocess.run(
        ["bash", ROOT / f"script/ci/{script}.sh", directory / "output"],
        capture_output=True, text=True, timeout=10,
    )


@pytest.mark.parametrize("script", ["ros_example", "stream_smoke", "gui_runtime"])
@pytest.mark.parametrize("labels,builder", [(False, False), (True, False), (False, True), (True, True)])
def test_docker_argv(commands, monkeypatch, script, labels, builder):
    if labels:
        monkeypatch.setenv("MUJOCO_DOCKER_LABELS", "a=1 b=2")
    if builder:
        monkeypatch.setenv("MUJOCO_DOCKER_BUILDER", "x")
    result = run_script(commands, script)
    assert result.returncode == (42 if script == "stream_smoke" else 0), result.stderr
    log = (commands / "calls").read_bytes().decode().replace(str(ROOT), "$ROOT")
    log = re.sub(r"mujoco-ros-\w+|mujoco-gui-local-1-\d+", "NAME", log)
    actual = [call.split("\0") for call in log.split("\0\0")[:-1]]
    fixture = ROOT / f"test/fixtures/{script}.argv"
    owner = {"ros_example": "mujoco-90", "gui_runtime": "mujoco-ci", "stream_smoke": "mujoco-codex"}[script]
    expected = [json.loads(line) for line in fixture.read_text().replace("$OWNER", owner).splitlines()]
    for call in expected:
        if labels:
            index = call.index("--label") + 2
            call[index:index] = ["--label", "a=1", "--label", "b=2"]
        if builder and call[0] == "build":
            call[:1] = ["buildx", "build", "--builder", "x", "--load"]
    assert actual == expected


@pytest.mark.parametrize("invalid", ["missing", "=empty"])
def test_invalid_label(commands, monkeypatch, invalid):
    monkeypatch.setenv("MUJOCO_DOCKER_LABELS", f"a=1 {invalid}")
    result = run_script(commands, "gui_runtime")
    assert result.returncode != 0
    assert "MUJOCO_DOCKER_LABELS" in result.stderr
    assert not (commands / "calls").exists()
