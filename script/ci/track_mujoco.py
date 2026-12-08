import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


PYPI = "https://pypi.org/pypi/mujoco/json"
RELEASES = "https://api.github.com/repos/google-deepmind/mujoco/releases/tags/"
VERSION = r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}"
PIN = re.compile(rf"^mujoco==({VERSION})$", re.MULTILINE)
PIN_FILES = (
    "mjviz/__init__.py",
    "script/ci/stream_probe.py",
    "test/test_stream.py",
    "test/bats/smoke/shared/mujoco_env.bats",
    "README.md",
    "doc/README.ja.md",
    "doc/README.zh-CN.md",
    "doc/README.zh-TW.md",
    "doc/PROTOCOL.md",
)


def version_key(version):
    if not re.fullmatch(VERSION, version):
        raise ValueError(f"Expected a stable MuJoCo version, got {version!r}")
    return tuple(map(int, version.split(".")))


def fetch_json(url):
    request = Request(url, headers={"User-Agent": "mujoco-version-bot"})
    if url.startswith(RELEASES) and (token := os.environ.get("GH_TOKEN")):
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        if url.startswith(RELEASES) and error.code == 404:
            return None
        raise


def latest_release(current, fetch):
    minimum = version_key(current)
    releases = fetch(PYPI)["releases"]
    candidates = [
        version for version, files in releases.items()
        if re.fullmatch(VERSION, version)
        and version_key(version) > minimum
        and any(file["packagetype"] == "bdist_wheel" and not file["yanked"] for file in files)
    ]
    for version in sorted(candidates, key=version_key, reverse=True):
        for tag in (version, f"v{version}"):
            release = fetch(RELEASES + tag)
            if (release and release["tag_name"] == tag
                    and not release["draft"] and not release["prerelease"]):
                return version
    return None


def read_pin(requirements):
    pins = PIN.findall(requirements)
    if len(pins) != 1:
        raise ValueError("Expected exactly one stable mujoco pin in requirements.txt")
    return pins[0]


def plan_changes(root, latest):
    version_key(latest)
    requirements = root / "requirements.txt"
    content = requirements.read_text()
    current = read_pin(content)
    changes = {requirements: PIN.sub(f"mujoco=={latest}", content)}
    version = re.compile(rf"(?<![0-9])(?<![0-9]\.){re.escape(current)}(?![0-9]|\.[0-9])")
    for name in PIN_FILES:
        path = root / name
        updated, count = version.subn(latest, path.read_text())
        if not count:
            raise ValueError(f"Expected MuJoCo {current} in {name}")
        changes[path] = updated
    return changes


def run(root, override, dry_run, fetch=fetch_json):
    pin = read_pin((root / "requirements.txt").read_text())
    current = override or pin
    latest = latest_release(current if dry_run else max(current, pin, key=version_key), fetch)
    if latest is None:
        print(f"No newer shared release (pin {pin}, comparison {current}).")
        return

    title = f"chore: bump MuJoCo to {latest}"
    body = (
        f"MuJoCo comparison: {current} → {latest} (repository pin: {pin}).\n\n"
        f"- PyPI: https://pypi.org/project/mujoco/{latest}/\n"
        f"- GitHub: https://github.com/google-deepmind/mujoco/releases\n\n"
    )
    if version_key(latest) > version_key(pin):
        changes = plan_changes(root, latest)
        body += "Files to update:\n\n" + "".join(f"- `{path.relative_to(root)}`\n" for path in changes)
        body += (
            "\nBefore merging, verify the version claims in `doc/PROTOCOL.md` against "
            "the installed `ros-jazzy-mujoco-vendor` package (when used) and the "
            "`@mujoco/mujoco` WASM shipped in the pinned viewer image. This PR updates "
            "the PyPI pin and documentation. Any required vendor or viewer upgrades "
            "must be made separately.\n"
        )
    else:
        changes = {}
        body += "The repository pin already meets or exceeds this release.\n"
    if dry_run:
        print(title)
        print(body, end="")
    else:
        publish(root, latest, title, body, changes)


def publish(root, latest, title, body, changes):
    branch = f"bot/mujoco-{latest}"
    ref = f"refs/heads/{branch}"
    base = os.environ["BASE_BRANCH"]

    def query(*args):
        return subprocess.check_output(args, cwd=root, text=True).strip()

    def command(*args):
        subprocess.run(args, cwd=root, check=True)

    def pull_requests(state):
        return json.loads(query("gh", "pr", "list", "--head", branch, "--state", state, "--json", "number"))

    if pull_requests("all") or query("git", "ls-remote", "--heads", "origin", ref):
        print(f"An update already exists for MuJoCo {latest}.")
        return

    with tempfile.TemporaryDirectory() as directory:
        body_file = Path(directory) / "body.md"
        body_file.write_text(body)
        command("git", "switch", "-c", branch)
        for path, content in changes.items():
            path.write_text(content)
        actor = "github-actions[bot]"
        command("git", "-c", f"user.name={actor}",
                "-c", f"user.email=41898282+{actor}@users.noreply.github.com",
                "commit", "-m", title, "--", *(str(path.relative_to(root)) for path in changes))
        commit = query("git", "rev-parse", "HEAD")
        command("git", "push", f"--force-with-lease={ref}:", "origin", f"HEAD:{ref}")
        try:
            command("gh", "pr", "create", "--base", base, "--head", branch,
                    "--title", title, "--body-file", str(body_file))
        except subprocess.CalledProcessError:
            if not pull_requests("open"):
                command("git", "push", f"--force-with-lease={ref}:{commit}", "origin", f":{ref}")
                raise
        command("gh", "workflow", "run", "main.yaml", "--ref", branch)


def main():
    parser = argparse.ArgumentParser(description="Track stable MuJoCo releases shared by PyPI and GitHub.")
    run_parser = parser.add_subparsers(required=True).add_parser("run")
    run_parser.add_argument("--current-version", default="")
    run_parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        run(Path.cwd(), args.current_version, args.dry_run)
    except (OSError, ValueError, LookupError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"MuJoCo release check failed: {error}\n")


if __name__ == "__main__":
    main()
