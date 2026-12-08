from pathlib import Path
import subprocess
import sys

import pytest

CHECK = Path(__file__).resolve().parents[1] / "script/ci/check_privacy.py"
SYNTHETIC_ACCOUNT = "fixture" + "account"


@pytest.fixture
def repository(tmp_path, monkeypatch):
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    subprocess.run(["git", "init", "-q", tmp_path], check=True)
    return tmp_path


def scan(repository, content):
    (repository / "evidence.log").write_text(content)
    subprocess.run(["git", "add", "-f", "evidence.log"], cwd=repository, check=True)
    return subprocess.run(
        [sys.executable, CHECK], cwd=repository, capture_output=True, text=True,
    )


@pytest.mark.parametrize(("category", "content"), [
    ("scratch path", "/tmp/" + "claude-123/s/456/scratchpad"),
    ("home path", f"/home/{SYNTHETIC_ACCOUNT}/work"),
    ("home path", f"/home/{1}{SYNTHETIC_ACCOUNT}/work"),
    ("image namespace", f"{SYNTHETIC_ACCOUNT}/sim:latest"),
    ("image namespace", f"{SYNTHETIC_ACCOUNT}/team/sim:latest"),
    ("image namespace", f"docker.io/{SYNTHETIC_ACCOUNT}/sim:latest"),
    ("image namespace", f"ghcr.io/{SYNTHETIC_ACCOUNT}/sim:latest"),
    ("user identity", f"DOCKER_HUB_USER={SYNTHETIC_ACCOUNT}"),
    ("user identity", f"hub={SYNTHETIC_ACCOUNT}"),
    ("user identity", f"uid=1000({SYNTHETIC_ACCOUNT}) gid=1000(user)"),
    ("user identity", f"uid=1000(user) gid=1000({SYNTHETIC_ACCOUNT})"),
    ("user identity", f'{{"user":"{SYNTHETIC_ACCOUNT}"}}'),
    ("user identity", f"owner={SYNTHETIC_ACCOUNT}"),
    ("file ownership", f"{SYNTHETIC_ACCOUNT} 1234 0.0 0.1 4321 1234 ? S 10:00 0:00 cmd"),
    ("user identity", f'USER="{SYNTHETIC_ACCOUNT}"'),
    ("user identity", f"[run]   user         : {SYNTHETIC_ACCOUNT} (uid=1000)"),
    ("file ownership", f"-rw-r--r-- 1 {SYNTHETIC_ACCOUNT} user 64 Dec 8 10:00 demo.mp4"),
])
def test_rejects_private_evidence(repository, category, content):
    result = scan(repository, content + "\n")
    assert result.returncode == 1, result.stderr
    assert f"evidence.log:1: {category}" in result.stderr
    assert SYNTHETIC_ACCOUNT not in result.stderr


def test_accepts_neutral_examples_and_ignores_untracked_and_vendored_files(repository):
    private_path = "/tmp/" + "claude-123/scratchpad"
    (repository / "untracked.log").write_text(private_path)
    (repository / ".base").mkdir()
    (repository / ".base/vendor.log").write_text(private_path)
    subprocess.run(["git", "add", "-f", ".base/vendor.log"], cwd=repository, check=True)
    result = scan(repository, "\n".join([
        "/home/user /home/alice/work /home/runner/.cache",
        'USER="user" USER=alice USER=${USER_NAME}',
        "local/sim:latest osrf/ros:jazzy ghcr.io/ycpss91255-lab/mujoco:stable",
        "docker.io/library/ros:jazzy docker.io/ros:jazzy",
        'DOCKER_HUB_USER=user hub=alice owner=root owner=mujoco-viewer {"user":"runner"}',
        "uid=1000(user) gid=1000(user)",
        "user 1234 0.0 0.1 4321 1234 ? S 10:00 0:00 cmd",
        "script/entrypoint.sh:38 /tmp/frozen_driver.py:ro",
    ]))
    assert result.returncode == 0, result.stderr
