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


def scan(repository, content, name="evidence.log"):
    path = repository / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    subprocess.run(["git", "add", "-f", name], cwd=repository, check=True)
    return subprocess.run(
        [sys.executable, CHECK], cwd=repository, capture_output=True, text=True,
    )


@pytest.mark.parametrize(("category", "content"), [
    ("email", "other@" + "users.noreply.github.com"),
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
    ("image namespace", f"[run]   image / tag  : {SYNTHETIC_ACCOUNT}/mujoco-mujoco-1abc"),
    ("image namespace", f" Image {SYNTHETIC_ACCOUNT}/mujoco-mujoco-7abc"),
    ("image namespace", f"#21 naming to docker.io/{SYNTHETIC_ACCOUNT}/sim"),
    ("image namespace", f"#21 unpacking to {SYNTHETIC_ACCOUNT}/sim done"),
    ("user identity", f"{SYNTHETIC_ACCOUNT}@host:~$ just docker build"),
    ("user identity", f"COPY --chown={SYNTHETIC_ACCOUNT}:root config /config"),
    ("user identity", f"COPY --chown=user:{SYNTHETIC_ACCOUNT} config /config"),
    ("user identity", f'chown -R "root":"{SYNTHETIC_ACCOUNT}" /config'),
    ("user identity", f'chown "{SYNTHETIC_ACCOUNT}:root" /config'),
    ("user identity", f'groupmod -n "{SYNTHETIC_ACCOUNT}" node'),
    ("user identity", f'usermod -l "{SYNTHETIC_ACCOUNT}" node'),
    ("user identity", f'groupadd -g "1000" "{SYNTHETIC_ACCOUNT}"'),
    ("user identity", f'useradd -m -s /bin/bash -u "1000" -g "1000" "{SYNTHETIC_ACCOUNT}"'),
    ("user identity", f'echo "{SYNTHETIC_ACCOUNT} ALL=(ALL) NOPASSWD:ALL" >> /etc/sudoers'),
    ("user identity", f"groups=1000({SYNTHETIC_ACCOUNT}),27(sudo)"),
    ("user identity", f"groups=1000(user),1001({SYNTHETIC_ACCOUNT}),27(sudo)"),
    ("user identity", f"USER_NAME={SYNTHETIC_ACCOUNT}"),
    ("user identity", f"USER_GROUP={SYNTHETIC_ACCOUNT}"),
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
        "[run]   image / tag  : local/sim",
        " Image user/sim",
        "#21 naming to docker.io/local/sim",
        "#21 unpacking to docker.io/user/sim done",
        f"{SYNTHETIC_ACCOUNT}/sim",
        "user@host:~$ just docker build",
        "root@host:/# id",
        "COPY --chown=${USER_NAME}:root config /config",
        'chown -R "root":"user" /config',
        'groupmod -n "user" node && usermod -l "${USER_NAME}" node',
        'groupadd -g "1000" "user" && useradd -m "${USER_NAME}"',
        'echo "root ALL=(ALL) NOPASSWD:ALL" >> /etc/sudoers',
        "groups=1000(user),27(sudo)",
        "sed s@" + "archive.ubuntu.com@mirror@g",
        "owner=mujoco-52 /home/upstream",
        "USER_NAME=user USER_GROUP=root USER_NAME=${USER_NAME}",
    ]))
    assert result.returncode == 0, result.stderr


def test_local_registry_distinguishes_image_from_namespace(repository):
    result = scan(repository, "localhost:5000/viewer:12.3.45")
    assert result.returncode == 0, result.stderr
    result = scan(repository, f"localhost:5000/{SYNTHETIC_ACCOUNT}/viewer:12.3.45")
    assert result.returncode == 1
    assert result.stderr.strip() == "evidence.log:1: image namespace"


@pytest.mark.parametrize(("name", "content", "category"), [
    ("package.xml", '<maintainer email="first.last+dev@' + 'mail.invalid">ycpss91255</maintainer>', "email"),
    ("app.cpp", f"// Copyright 2026 {SYNTHETIC_ACCOUNT}", "user identity"),
    ("app.cpp", f"// Copyright 2025-2026 {SYNTHETIC_ACCOUNT}", "user identity"),
    ("app.cpp", f"// Copyright (C) 2025-2026 {SYNTHETIC_ACCOUNT}", "user identity"),
    ("app.cpp", f"// Copyright 2026, {SYNTHETIC_ACCOUNT}", "user identity"),
    ("app.cpp", f"// Copyright © 2026 {SYNTHETIC_ACCOUNT}", "user identity"),
    ("app.cpp", f"// Copyright (c) 2025 – 2026, {SYNTHETIC_ACCOUNT}", "user identity"),
    ("setup.py", f"author='{SYNTHETIC_ACCOUNT}',", "user identity"),
    ("package.xml", f"<author>{SYNTHETIC_ACCOUNT}</author>", "user identity"),
    ("package.xml", '<author email="user@' + f'example.org">{SYNTHETIC_ACCOUNT}</author>', "user identity"),
    ("package.xml", '<maintainer email="user@' + f'example.org">{SYNTHETIC_ACCOUNT}</maintainer>', "user identity"),
    ("setup.py", f"maintainer='{SYNTHETIC_ACCOUNT}',", "user identity"),
])
def test_rejects_private_example_identity(repository, name, content, category):
    result = scan(repository, content, f"example/{name}")
    assert result.returncode == 1, result.stderr
    assert result.stderr.strip() == f"example/{name}:1: {category}"


def test_accepts_public_example_identity(repository):
    result = scan(repository, "\n".join([
        "# Copyright 2026 ycpss91255",
        "// Copyright © 2025 – 2026, ycpss91255",
        "author='ycpss91255',",
        '<author email="54975526+ycpss91255@users.noreply.github.com">ycpss91255</author>',
        "maintainer='ycpss91255',",
        '<maintainer email="54975526+ycpss91255@users.noreply.github.com">ycpss91255</maintainer>',
        "user@" + "example.org",
    ]), "example/package.xml")
    assert result.returncode == 0, result.stderr
