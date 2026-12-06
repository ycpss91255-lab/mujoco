from pathlib import Path
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def test_rollup_requires_pr_video_and_all_other_checks():
    rollup = ROOT / "script/ci/rollup.sh"
    base = {"ATTRIBUTION": "success", "DOCKER_BUILD": "success", "STREAM": "success"}
    for event, video, stream, expected in [
        ("pull_request", "success", "success", 0),
        ("pull_request", "skipped", "success", 1),
        ("merge_group", "skipped", "success", 0),
        ("push", "skipped", "cancelled", 1),
        ("merge_group", "failure", "success", 1),
    ]:
        result = subprocess.run(["bash", rollup], env=os.environ | base | {
            "EVENT_NAME": event, "DEMO": video, "STREAM": stream,
        })
        assert result.returncode == expected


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
