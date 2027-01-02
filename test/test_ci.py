from pathlib import Path
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def test_workflow_requires_simulation_smoke_gui_and_browser():
    workflow = (ROOT / ".github/workflows/main.yaml").read_text()
    assert "\n  demo-video:" not in workflow
    assert "DEMO_VIDEO_TOKEN" not in workflow
    rollup, release = workflow.split("\n  ci-rollup:\n", 1)[1].split("\n  call-release:\n", 1)
    assert "needs: [tag-format, commit-attribution, privacy-scrub, call-docker-build, unit, stream-smoke, headless-smoke, stream-visual-e2e, no-ros, uid-matrix, release-tree, gui-runtime]" in rollup
    assert "needs.demo-video" not in rollup
    assert "NO_ROS: ${{ needs.no-ros.result }}" in rollup
    assert " -m pytest -q test/integration/no_ros" in workflow
    assert "TAG_FORMAT: ${{ needs.tag-format.result }}" in rollup
    assert "UNIT: ${{ needs.unit.result }}" in rollup
    assert "HEADLESS: ${{ needs.headless-smoke.result }}" in rollup
    assert "PRIVACY: ${{ needs.privacy-scrub.result }}" in rollup
    assert "GUI: ${{ needs.gui-runtime.result }}" in rollup
    gui = workflow.split("\n  gui-runtime:\n", 1)[1].split("\n  ci-rollup:\n", 1)[0]
    assert "run: bash script/ci/gui_runtime.sh" in gui
    assert "VISUAL: ${{ needs.stream-visual-e2e.result }}" in rollup
    assert "UID_MATRIX: ${{ needs.uid-matrix.result }}" in rollup
    assert "run: bash script/ci/headless_smoke.sh" in workflow
    assert "run: bash script/ci/stream_visual_e2e.sh" in workflow
    assert "run: bash script/ci/ros_example.sh" in workflow
    assert "RELEASE_TREE: ${{ needs.release-tree.result }}" in rollup
    assert "needs: [ci-rollup, verify-tag-on-main]" in release


def test_uid_matrix_trusts_only_mounted_checkout():
    script = (ROOT / "script/ci/uid_matrix.sh").read_text()
    workload = script.split("workload_case() {", 1)[1]
    options = workload.split("docker run ", 1)[1].split('"$image"', 1)[0]
    assert "--env GIT_CONFIG_COUNT=1" in options
    assert "--env GIT_CONFIG_KEY_0=safe.directory" in options
    assert "--env GIT_CONFIG_VALUE_0=/checkout" in options


def test_rollup_requires_every_check_to_succeed_without_video():
    rollup = ROOT / "script/ci/rollup.sh"
    checks = {"TAG_FORMAT": "success", "ATTRIBUTION": "success", "DOCKER_BUILD": "success", "STREAM": "success", "UNIT": "success",
              "HEADLESS": "success", "VISUAL": "success", "NO_ROS": "success", "PRIVACY": "success", "UID_MATRIX": "success",
              "RELEASE_TREE": "success", "GUI": "success"}
    result = subprocess.run(["bash", rollup], env=checks, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    for check in checks:
        for status in ("failure", "skipped", "cancelled"):
            result = subprocess.run(
                ["bash", rollup], env=checks | {check: status}, capture_output=True, text=True,
            )
            assert result.returncode != 0, (check, status)


def test_demo_motion_validation():
    import numpy as np
    import pytest
    from script.ci.record_native import require_visible_motion
    first = np.zeros((16, 16, 3), dtype=np.uint8)
    with pytest.raises(ValueError, match="visible motion"):
        require_visible_motion(first, first)
    last = first.copy()
    last[:8] = 150
    require_visible_motion(first, last)


def test_importing_demo_tools_keeps_graphics_environment_unchanged():
    import sys
    environment = dict(os.environ)
    environment.pop("MUJOCO_GL", None)
    subprocess.run(
        [sys.executable, "-c",
         "import os; import script.ci.record_native; assert 'MUJOCO_GL' not in os.environ"],
        check=True, cwd=ROOT, env=environment,
    )


def test_viewer_container_receives_simulator_address(tmp_path):
    import re

    (tmp_path / "script").mkdir()
    launcher = tmp_path / "script/mj-up"
    launcher.write_text('#!/bin/bash\nprintf "%s" "$MJ_WS_PORT" > sim-port\n')
    launcher.chmod(0o755)
    for name, content in [
        ("docker", '#!/bin/bash\n[[ "$1" != run ]] || printf "%s\\n" "$@" > docker-run\n'),
        ("curl", "#!/bin/bash\ntest -s sim-port\n"),
        ("browser", '#!/bin/bash\nprintf "%s" "$2" > browser-url\n'),
    ]:
        path = tmp_path / name
        path.write_text(content)
        path.chmod(0o755)
    environment = os.environ | {
        "PATH": str(tmp_path) + os.pathsep + os.environ["PATH"],
        "VIEWER_IMAGE": "mujoco-viewer:test",
        "MJ_PYTHON": "browser",
        "FFMPEG": "true",
    }
    subprocess.run(["bash", ROOT / "script/ci/record_viewer.sh", "demo.mp4"],
                   check=True, cwd=tmp_path, env=environment)
    args = (tmp_path / "docker-run").read_text().splitlines()
    assert "MJ_WS_HOST=127.0.0.1" in args
    assert f'MJ_WS_PORT={(tmp_path / "sim-port").read_text()}' in args
    listen = next(argument for argument in args if argument.startswith("SERVE_PORT="))
    assert re.fullmatch(r"SERVE_PORT=tcp://127\.0\.0\.1:\d+", listen)
    view_port = listen.rsplit(":", 1)[1]
    assert view_port != (tmp_path / "sim-port").read_text()
    assert (tmp_path / "browser-url").read_text() == f"http://127.0.0.1:{view_port}/"


def test_workflows_pin_third_party_actions_to_commits():
    import re

    for workflow in (ROOT / ".github/workflows").glob("*.yaml"):
        actions = re.findall(r"uses:\s+(actions/[^@\s]+)@([^\s]+)", workflow.read_text())
        for action, revision in actions:
            assert re.fullmatch("[0-9a-f]{40}", revision), f"{workflow.name}: {action}@{revision}"


def test_rollup_checks_out_its_script():
    workflow = (ROOT / ".github/workflows/main.yaml").read_text()
    rollup = workflow.split("\n  ci-rollup:\n", 1)[1].split("\n  call-release:\n", 1)[0]
    assert "contents: read" in rollup, "ci-rollup needs read access to check out its script"
    assert rollup.index("uses: actions/checkout@") < rollup.index("run: bash script/ci/rollup.sh")

def test_recorder_prefers_sibling_viewer_and_falls_back_to_native(tmp_path):
    import shutil

    repo = tmp_path / "mujoco"
    scripts = repo / "script/ci"
    scripts.mkdir(parents=True)
    shutil.copy(ROOT / "script/ci/record_demo.sh", scripts)
    (scripts / "record_viewer.sh").write_text(
        'test "$(realpath "$VIEWER_SRC")" = "$EXPECTED_VIEWER" && printf browser > "$1"\n'
    )
    viewer = tmp_path / "mujoco_web_viewer"
    viewer.mkdir()
    (viewer / "Dockerfile").touch()
    native = tmp_path / "native"
    native.write_text('#!/bin/bash\nprintf native > "$2"\n')
    native.chmod(0o755)
    ffmpeg = tmp_path / "ffmpeg"
    ffmpeg.write_text('#!/bin/bash\nprintf gif > "${@: -1}"\n')
    ffmpeg.chmod(0o755)
    environment = {
        "PATH": os.environ["PATH"], "MJ_PYTHON": str(native), "FFMPEG": str(ffmpeg),
        "EXPECTED_VIEWER": str(viewer),
    }
    command = ["bash", scripts / "record_demo.sh"]
    mode = repo / ".demo-artifacts/mode"
    subprocess.run(command, check=True, env=environment)
    assert mode.read_text() == "browser\n"
    (viewer / "Dockerfile").unlink()
    subprocess.run(command, check=True, env=environment)
    assert mode.read_text() == "native\n"


def test_unit_job_uses_devel_test_and_runs_all_tests():
    docker = (ROOT / "Dockerfile").read_text().split("FROM devel AS devel-test", 1)[1]
    assert "/opt/mujoco-venv/bin/pip install --no-cache-dir pytest pytest-cov pyyaml" in docker
    assert 'CMD ["sleep", "infinity"]' in docker
    assert "bats /smoke_test/ /opt/mujoco-test/test/bats/smoke/" in docker
    workflow = (ROOT / ".github/workflows/main.yaml").read_text()
    unit = workflow.split("\n  unit:\n", 1)[1].split("\n  stream-smoke:\n", 1)[0]
    assert "build.sh --no-prune -t test" in unit
    assert "run.sh -t test --" in unit
    assert "script/ci/unit.sh" in unit


def test_unit_rejects_collection_below_baseline(tmp_path):
    python = tmp_path / "python"
    python.write_text('#!/bin/bash\necho "test/test_fake.py::test_only"\n')
    python.chmod(0o755)
    result = subprocess.run(["bash", ROOT / "script/ci/unit.sh", python],
                            capture_output=True, text=True, cwd=ROOT)
    assert result.returncode == 1
    assert "below baseline" in result.stderr


def test_recorder_can_capture_an_already_running_viewer(tmp_path):
    import shutil

    scripts = tmp_path / "script/ci"
    scripts.mkdir(parents=True)
    for name in ("record_demo.sh", "record_viewer.sh"):
        shutil.copy(ROOT / "script/ci" / name, scripts)
    browser = tmp_path / "browser"
    browser.write_text('#!/bin/bash\nprintf "%s" "$2" > viewer-url\ntouch "$3/demo.webm"\n')
    browser.chmod(0o755)
    ffmpeg = tmp_path / "ffmpeg"
    ffmpeg.write_text('#!/bin/bash\nprintf video > "${@: -1}"\n')
    ffmpeg.chmod(0o755)
    url = "http://127.0.0.1:15174/"
    environment = os.environ | {
        "RUNNING_VIEWER_URL": url, "MJ_PYTHON": str(browser), "FFMPEG": str(ffmpeg),
    }
    subprocess.run(["bash", scripts / "record_demo.sh"], env=environment, check=True)
    assert (tmp_path / "viewer-url").read_text() == url
    assert (tmp_path / ".demo-artifacts/mode").read_text() == "browser\n"


def test_headless_progress_requires_advancing_time(tmp_path):
    log = tmp_path / "headless.log"
    command = ["python3", ROOT / "script/ci/headless_progress.py", log]
    log.write_text("MuJoCo stepping: time=0.002000\n")
    assert subprocess.run(command).returncode != 0
    log.write_text("MuJoCo stepping: time=0.002000\nMuJoCo stepping: time=0.102000\n")
    assert subprocess.run(command).returncode == 0


def test_visual_probe_accepts_hidden_scene_ready_status():
    script = (ROOT / "script/ci/record_viewer.py").read_text()
    assert """page.locator('[data-status="scene-ready"]').wait_for(state="attached",""" in script
    assert 'canvas.wait_for(state="visible")' in script


def test_visual_job_uses_ubuntu_supported_by_playwright():
    workflow = (ROOT / ".github/workflows/main.yaml").read_text()
    visual = workflow.split("\n  stream-visual-e2e:\n", 1)[1].split("\n  uid-matrix:\n", 1)[0]
    assert "runs-on: ubuntu-24.04" in visual


def test_scene_stage_and_deprecated_alias(tmp_path):
    import shutil

    script = tmp_path / "script"
    script.mkdir()
    launcher = shutil.copy(ROOT / "script/run_scene.sh", script)
    stub = script / "exec.sh"
    stub.write_text('#!/bin/bash\nprintf "%s\\n" "$@"\n')
    stub.chmod(0o755)
    for overrides, stage, warning in [
        ({}, "headless", False),
        ({"MJ_SCENE_TARGET": "stream"}, "stream", True),
        ({"MJ_SCENE_STAGE": "stream"}, "stream", False),
        ({"MJ_SCENE_STAGE": "headless", "MJ_SCENE_TARGET": "stream"}, "headless", True),
    ]:
        result = subprocess.run([launcher, "scene with spaces.xml", "--driver", "driver.py"],
                                env={"PATH": os.environ["PATH"], **overrides},
                                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True)
        assert result.stdout.splitlines() == [
            "-T", "-t", stage, "mj-up", "scene", "scene with spaces.xml", "--driver", "driver.py",
        ]
        assert ("MJ_SCENE_TARGET is deprecated; use MJ_SCENE_STAGE" in result.stderr) == warning


def test_ci_exercises_real_scene_recipe_and_frozen_gates():
    workflow = (ROOT / ".github/workflows/main.yaml").read_text()
    headless = workflow.split("\n  headless-smoke:\n", 1)[1].split("\n  stream-visual-e2e:\n", 1)[0]
    visual = workflow.split("\n  stream-visual-e2e:\n", 1)[1].split("\n  uid-matrix:\n", 1)[0]
    assert "script/ci/headless_smoke.sh --check-frozen" in headless
    assert "script/ci/stream_visual_e2e.sh --check-frozen" in visual
    assert "scene_terminal.py" in (ROOT / "script/ci/headless_smoke.sh").read_text()


def test_uid_matrix_lists_exact_expected_pairs():
    import yaml

    workflow = yaml.safe_load((ROOT / ".github/workflows/main.yaml").read_text())
    cells = workflow["jobs"]["uid-matrix"]["strategy"]["matrix"]["include"]
    assert sorted((cell["uid"], cell["gid"]) for cell in cells) == [
        (1000, 1000),
        (1234, 1234),
        (50000, 1000),
        (50000, 1234),
        (50000, 50000),
    ]


def test_dependabot_config_parses_and_directories_exist():
    import yaml

    path = ROOT / ".github/dependabot.yml"
    assert path.is_file(), "Missing .github/dependabot.yml"
    config = yaml.safe_load(path.read_text())
    assert config["version"] == 2
    updates = config["updates"]
    assert {update["package-ecosystem"] for update in updates} == {
        "github-actions", "pip", "docker",
    }
    for update in updates:
        directory = update["directory"]
        assert directory.startswith("/"), directory
        target = (ROOT / directory.lstrip("/")).resolve()
        assert target.is_relative_to(ROOT) and target.is_dir(), directory


def test_dependabot_pip_ignores_all_mujoco_updates():
    import yaml

    config = yaml.safe_load((ROOT / ".github/dependabot.yml").read_text())
    pip, = (update for update in config["updates"] if update["package-ecosystem"] == "pip")
    assert pip.get("ignore") == [{"dependency-name": "mujoco"}]
    assert "mujoco==3.12.0" in (ROOT / "requirements.txt").read_text().splitlines()


def test_tag_publication():
    import yaml

    jobs = yaml.safe_load((ROOT / ".github/workflows/main.yaml").read_text())["jobs"]
    assert "verify-tag-on-main" in jobs.keys()
    tag = "startsWith(github.ref, 'refs/tags/')"
    verify = jobs["verify-tag-on-main"]
    assert verify["if"] == tag
    checkout, check = verify["steps"]
    assert checkout["with"]["fetch-depth"] == 0
    assert 'git merge-base --is-ancestor "$GITHUB_SHA" origin/main' in check["run"]
    assert jobs["call-release"]["needs"] == ["ci-rollup", "verify-tag-on-main"]
    assert jobs["call-release"]["if"] == tag
    publish = jobs["publish-image"]
    assert publish["if"] == tag
    assert set(publish["needs"]) == {"ci-rollup", "verify-tag-on-main", "call-release"}
    assert publish["permissions"] == {"contents": "write", "packages": "write"}
    checkout, push, notes = publish["steps"]
    assert checkout["with"]["ref"] == "${{ github.sha }}"
    for option in ("docker login ghcr.io", "--target stream", '--build-arg "MUJOCO_REVISION=$GITHUB_SHA"',
                   '--label "org.opencontainers.image.source=$GITHUB_SERVER_URL/$GITHUB_REPOSITORY"',
                   '--label "org.opencontainers.image.version=$GITHUB_REF_NAME"',
                   '--build-arg "TEST_TOOLS_IMAGE=$tools"', "--push", "--metadata-file", "containerimage.digest"):
        assert option in push["run"]
    assert notes["env"]["DIGEST"] == "${{ steps.push.outputs.digest }}"
    assert publish["outputs"]["pin"] == "${{ steps.notes.outputs.pin }}"
    gate = jobs["release-gate"]
    assert [job.get("timeout-minutes") for job in (verify, publish, gate)] == [5, 40, 5]
    assert gate["if"] == "always() && " + tag
    assert gate["needs"] == "publish-image"
    step, = gate["steps"]
    assert step["env"]["RESULT"] == "${{ needs.publish-image.result }}"
    assert step["env"]["PIN"] == "${{ needs.publish-image.outputs.pin }}"
    pin = "ghcr.io/ycpss91255-lab/mujoco:v0.1.0-rc1@sha256:" + "a" * 64
    for result, value, ok in [("success", pin, True), ("success", "", False),
                              ("skipped", pin, False), ("failure", pin, False)]:
        run = subprocess.run(["bash", "-euc", step["run"]], env={
            "RESULT": result, "PIN": value, "GITHUB_REF_NAME": "v0.1.0-rc1",
        })
        assert (run.returncode == 0) == ok


def test_release_notes_require_digest_and_preserve_body(tmp_path):
    import yaml

    jobs = yaml.safe_load((ROOT / ".github/workflows/main.yaml").read_text())["jobs"]
    step = jobs["publish-image"]["steps"][-1]
    command = ["bash", "-eo", "pipefail", "-c", """
gh() {
    case "$2" in
        view) cat release ;;
        edit) cp "$5" release ;;
        *) return 1 ;;
    esac
}
""" + step["run"]]
    image = "ghcr.io/ycpss91255-lab/mujoco:v0.1.0-rc1"
    release = tmp_path / "release"
    release.write_text("Original notes\n")
    output = tmp_path / "output"
    env = dict(os.environ, IMAGE=image, RUNNER_TEMP=str(tmp_path),
               GITHUB_REF_NAME="v0.1.0-rc1", GITHUB_OUTPUT=str(output))
    for digest in ("", "sha256:123"):
        assert subprocess.run(command, cwd=tmp_path, env=env | {"DIGEST": digest}).returncode
    assert not output.exists()
    for digit in ("a", "b"):
        digest = "sha256:" + digit * 64
        subprocess.run(command, cwd=tmp_path, env=env | {"DIGEST": digest}, check=True)
        assert release.read_text() == f"Original notes\n\nStream image: `{image}@{digest}`\n"
        assert output.read_text().splitlines()[-1] == f"pin={image}@{digest}"


def test_ros_example_requires_sensor_messages():
    script = (ROOT / "script/ci/ros_example.sh").read_text()
    assert "Deferred" not in script
    assert "ros2 run example_app_py camera_subscriber" in script
    assert "640x480 encoding=rgb8 frame_id=robot_camera_color" in script
    assert "/robot_camera_depth/image_raw" in script
    assert "/robot_chassis/scan" in script
    assert "m.encoding" in script
    assert "len(m.ranges) == 3" in script
    assert "/robot_imu/data" in script
    assert "m.orientation_covariance[0] == -1" in script
    assert "--ipc" not in script
    assert "range=LOCALHOST domain=0" in script
    assert "/etc/mujoco_ros_io/fastdds-localhost.xml" in script
