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
