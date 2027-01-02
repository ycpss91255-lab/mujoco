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
                "CONTAINER_OWNER", "MUJOCO_GUI_TEST_OWNER", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT",
                "HEADLESS_IMAGE", "VIEWER_IMAGE", "RUNNING_VIEWER_URL"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("ROS_STREAM_IMAGE", "ros-stream")
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    monkeypatch.setenv("LOG", str(tmp_path / "calls"))
    monkeypatch.setenv("VIEWER_SRC", "viewer-src")
    monkeypatch.setenv("TEST_TOOLS_IMAGE", "tools")
    monkeypatch.setenv("FFMPEG", "true")
    monkeypatch.setenv("MJ_PYTHON", "python3")
    (tmp_path / "script").mkdir()
    (tmp_path / "script/mj-up").symlink_to("/bin/true")
    for name, body in {
        "curl": "exit 0",
        "git": "echo revision",
        "python3": 'if [[ "$1" == - ]]; then echo 1234 5678; else echo 1234; fi',
        "docker": r"""
case "$1" in
  build|buildx|run)
    printf '%s\0' "$@" >> "$LOG"
    printf '\1' >> "$LOG"
    case "$*" in
      *'mujoco-checkout-viewer:'*|*'--target headless '*|*'target=/output'*) exit 42 ;;
      *'--target stream .'*) echo 'MUJOCO_REVISION must be a full 40-character git commit SHA'; exit 1 ;;
      *'printenv'*) echo revision ;;
      *'topic list'*)
        if [[ "$*" == *'ROS_DOMAIN_ID=0'*SYSTEM_DEFAULT* ]]; then printf '/clock\n/cmd_vel\n'; fi ;;
    esac ;;
  image) echo revision ;;
  top) exit 42 ;;
  logs) echo 'ros_io discovery: range=LOCALHOST domain=0 profile=/etc/mujoco_ros_io/fastdds-localhost.xml' ;;
  exec)
    case "$*" in
      *printenv*) printf '0\nSYSTEM_DEFAULT\n/etc/mujoco_ros_io/fastdds-localhost.xml\n' ;;
      *joint_states*) echo robot_left_wheel_joint ;;
      *camera_subscriber*) echo '[FRAME OK] 640x480 encoding=rgb8 frame_id=robot_camera_color' ;;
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
    args = {
        "uid_matrix": [],
        "uid_workload": ["23453", "23454"],
        "checkout_smoke": ["stream"],
    }.get(script, [directory / "output"])
    if script == "uid_workload":
        script = "uid_matrix"
    return subprocess.run(
        ["bash", ROOT / f"script/ci/{script}.sh", *args],
        cwd=directory if script == "record_viewer" else ROOT,
        capture_output=True, text=True, timeout=10,
    )


@pytest.mark.parametrize("script", [
    "ros_example", "stream_smoke", "gui_runtime", "uid_matrix", "uid_workload",
    "headless_smoke", "checkout_smoke", "record_viewer", "stream_visual_e2e",
])
@pytest.mark.parametrize("labels,builder", [(False, False), (True, False), (False, True), (True, True)])
def test_docker_argv(commands, monkeypatch, script, labels, builder):
    if labels:
        monkeypatch.setenv("MUJOCO_DOCKER_LABELS", "a=1 b=2")
    if builder:
        monkeypatch.setenv("MUJOCO_DOCKER_BUILDER", "x")
    if script == "stream_visual_e2e":
        monkeypatch.setenv("VIEWER_IMAGE", "viewer")
    result = run_script(commands, script)
    stopped = {"stream_smoke", "headless_smoke", "checkout_smoke", "uid_workload"}
    assert result.returncode == (42 if script in stopped else 0), result.stderr
    log = (commands / "calls").read_bytes().decode()
    log = re.sub(r"mujoco-ros-\w+|mujoco-gui-local-1-\d+", "NAME", log)
    log = re.sub(r"(?<=uid-matrix-)\d+-\d+", "ID", log)
    log = re.sub(r"(mujoco-(?:headless-|visual-|checkout-viewer:|uid-23453-23454-))\w+", r"\1ID", log)
    log = re.sub(r"source=[^,]+,target=/output", "source=OUTPUT,target=/output", log)
    log = re.sub(r"[^\0]+/fastdds.xml:", "WORK/fastdds.xml:", log)
    actual = [call.split("\0") for call in log.split("\0\1")[:-1]]
    fixture = ROOT / f"test/fixtures/{script}.argv"
    owner = {"ros_example": "mujoco-90", "gui_runtime": "mujoco-ci"}.get(script, "mujoco-codex")
    expected = [
        [arg.replace("$OWNER", owner).replace("$ROOT", str(ROOT)) for arg in json.loads(line)]
        for line in fixture.read_text().splitlines()
    ]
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


def test_source_preserves_caller_variables(monkeypatch):
    monkeypatch.setenv("MUJOCO_DOCKER_LABELS", "a=1 b=2")
    result = subprocess.run(
        ["bash", "-ec", """
labels=(original array)
label=original
labels_input=input
source script/ci/docker_opts.sh
echo "${labels[*]}" "$label" "$labels_input"
"""], cwd=ROOT, capture_output=True, text=True, check=True,
    )
    assert result.stdout == "original array original input\n"
