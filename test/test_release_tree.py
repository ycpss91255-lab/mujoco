import os
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "script/ci/check_release_tree.sh"
FINAL = "v1.2.0"
RC = "v1.2.0-rc10"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


@pytest.fixture
def candidate(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.name", "Fixture")
    git(repo, "config", "user.email", "54975526+ycpss91255@users.noreply.github.com")
    (repo / "payload").write_text("validated\n")
    git(repo, "add", "payload")
    git(repo, "commit", "-qm", "candidate")
    git(repo, "tag", "-a", RC, "-m", "candidate")

    gh = tmp_path / "gh"
    gh.write_text(
        '#!/bin/sh\nprintf "%s\\n" "$@" > "$GH_ARGS"\n'
        'printf "%s\\n" "$GH_CONCLUSION"\nexit "${GH_STATUS:-0}"\n'
    )
    gh.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    monkeypatch.setenv("GH_ARGS", str(tmp_path / "gh-args"))
    monkeypatch.setenv("GH_CONCLUSION", "success")
    return repo


def check(repo, tag=FINAL):
    assert CHECK.is_file(), "release tree check is missing"
    return subprocess.run(["bash", CHECK, tag], cwd=repo, capture_output=True, text=True)


def test_matching_tree_with_distinct_commit_passes(candidate):
    git(candidate, "commit", "--allow-empty", "-qm", "promote")
    git(candidate, "tag", FINAL)
    rc_commit = git(candidate, "rev-parse", f"{RC}^{{commit}}")
    assert git(candidate, "rev-parse", FINAL) != rc_commit
    result = check(candidate)
    assert result.returncode == 0, result.stderr
    assert f"matches validated {RC}" in result.stdout
    args = (candidate.parent / "gh-args").read_text().splitlines()
    for flag, value in [
        ("--workflow", "main.yaml"), ("--event", "push"), ("--branch", RC),
        ("--commit", rc_commit), ("--limit", "1"),
    ]:
        assert args[args.index(flag) + 1] == value


@pytest.mark.parametrize(("other", "highest"), [("rc9", "rc10"), ("rc011", "rc011")])
@pytest.mark.parametrize("promote_highest", [True, False])
def test_only_highest_numeric_rc_passes(candidate, other, highest, promote_highest):
    (candidate / "payload").write_text("changed\n")
    git(candidate, "commit", "-qam", "change payload")
    other_tag = f"{FINAL}-{other}"
    highest_tag = f"{FINAL}-{highest}"
    git(candidate, "tag", other_tag)
    lower_tag = RC if highest_tag == other_tag else other_tag
    git(candidate, "tag", FINAL, highest_tag if promote_highest else lower_tag)
    result = check(candidate)
    gh_args = candidate.parent / "gh-args"
    if promote_highest:
        assert result.returncode == 0, result.stderr
        args = gh_args.read_text().splitlines()
        assert args[args.index("--branch") + 1] == highest_tag
        assert args[args.index("--commit") + 1] == git(candidate, "rev-parse", f"{highest_tag}^{{commit}}")
    else:
        assert result.returncode == 1
        assert f"differs from {highest_tag} tree" in result.stderr
        assert not gh_args.exists()


@pytest.mark.parametrize(("conclusion", "status"), [("", "0"), ("failure", "0"), ("success", "1")])
def test_unvalidated_rc_fails(candidate, monkeypatch, conclusion, status):
    git(candidate, "tag", FINAL)
    monkeypatch.setenv("GH_CONCLUSION", conclusion)
    monkeypatch.setenv("GH_STATUS", status)
    assert check(candidate).returncode != 0


def test_missing_rc_fails(candidate):
    git(candidate, "tag", "-d", RC)
    git(candidate, "tag", f"{FINAL}-rc12extra")
    git(candidate, "tag", FINAL)
    result = check(candidate)
    assert result.returncode == 1
    assert f"No RC tag found for {FINAL}" in result.stderr
    assert not (candidate.parent / "gh-args").exists()


@pytest.mark.parametrize("tag", [RC, "v1.2.1"])
def test_rc_and_patch_tags_take_regular_ci_path(candidate, tag):
    result = check(candidate, tag)
    assert result.returncode == 0, result.stderr
    assert "regular CI" in result.stdout
    assert not (candidate.parent / "gh-args").exists()


def test_unsupported_tag_fails(candidate):
    result = check(candidate, "v1.2")
    assert result.returncode == 2
    assert "unsupported release tag" in result.stderr
