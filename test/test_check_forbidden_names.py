import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script/ci/check_forbidden_names.py"


def scan(root, names, *flags):
    assert SCRIPT.is_file(), f"Missing scanner: {SCRIPT.name}"
    env = os.environ.copy()
    env.pop("FORBIDDEN_NAMES", None)
    if names is not None:
        env["FORBIDDEN_NAMES"] = names
    command = [sys.executable, str(SCRIPT), *flags]
    if root is not None:
        command.append(str(root))
    return subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)


@pytest.fixture
def checkout(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".base").mkdir()
    (tmp_path / ".base/ignored.txt").write_text("fixture-account\n")
    (tmp_path / "tracked notes.txt").write_text("clean text\n")
    (tmp_path / "binary.dat").write_bytes(b"\x00fixture-account\n")
    subprocess.run(["git", "add", "-f", "--", "."], cwd=tmp_path, check=True)
    (tmp_path / "untracked.txt").write_text("fixture-account\n")
    return tmp_path


@pytest.mark.parametrize("flags", [(), ("--allow-unset",)], ids=["strict", "allow-unset"])
def test_hits_report_only_locations_and_pattern_indices(checkout, flags):
    (checkout / "tracked notes.txt").write_text(
        "clean text\nprivate context FIXTURE-ACCOUNT-mujoco\nprivate context Fixture.Owner\n"
    )
    (checkout / "literal.txt").write_text("Fixture-Owner\n")
    subprocess.run(["git", "add", "--", "literal.txt"], cwd=checkout, check=True)

    result = scan(checkout, " fixture.owner , , Fixture-Account , ", *flags)

    assert result.returncode == 1
    assert result.stderr == ""
    assert result.stdout.splitlines() == [
        "tracked notes.txt:2 (pattern 2)",
        "tracked notes.txt:3 (pattern 1)",
    ]


def test_clean_tracked_text_passes_with_base_untracked_and_binary_hits(checkout):
    result = scan(checkout, "fixture-account")
    assert result.returncode == 0
    assert result.stdout == ""


def test_hit_redacts_names_in_filename_and_matched_line(checkout):
    path = checkout / "Fixture-Owner-notes.txt"
    path.write_text("Account recorded as FIXTURE-ACCOUNT\n")
    subprocess.run(["git", "add", "--", path.name], cwd=checkout, check=True)

    result = scan(checkout, "fixture-owner,fixture-account")

    assert result.returncode == 1
    assert result.stderr == ""
    assert result.stdout == "[redacted]-notes.txt:1 (pattern 2)\n"


@pytest.mark.parametrize("names", [None, "", " , , "], ids=["unset", "empty", "empty-items"])
def test_missing_names_require_explicit_skip(checkout, names):
    strict = scan(checkout, names)
    assert strict.returncode == 2
    assert "FORBIDDEN_NAMES" in strict.stderr

    optional = scan(checkout, names, "--allow-unset")
    assert optional.returncode == 0
    assert "SKIPPED: FORBIDDEN_NAMES secret not provided" in optional.stdout
    assert "fork pull request" in optional.stdout
    assert "name scan not run" in optional.stdout


def test_git_error_is_reported(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    result = scan(tmp_path, "fixture-account")
    assert result.returncode == 2
    assert result.stderr == "Could not scan Git working tree\n"


def test_default_root_scans_checkout():
    result = scan(None, "fixture-absent-" + "from-checkout")
    assert result.returncode == 0, result.stdout + result.stderr


def test_unit_job_runs_forbidden_names_scan_before_container_build():
    workflow = (ROOT / ".github/workflows/main.yaml").read_text()
    unit = workflow.split("\n  unit:\n", 1)[1].split("\n  stream-smoke:\n", 1)[0]
    step = "      - name: Forbidden names scan\n"
    assert step in unit, "Missing forbidden names scan in unit job"
    before, guard = unit.split(step, 1)
    assert "uses: actions/checkout@" in before
    scan_step, rest = guard.split("      - name:", 1)
    assert "FORBIDDEN_NAMES: ${{ secrets.FORBIDDEN_NAMES }}" in scan_step
    assert "run: python3 script/ci/check_forbidden_names.py --allow-unset" in scan_step
    assert "./script/build.sh" in rest
