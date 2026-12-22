import os
from pathlib import Path
import signal
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]


def stub(directory, name, script):
    path = directory / name
    path.write_text("#!/usr/bin/env bash\nset -eu\n" + script)
    path.chmod(0o755)


@pytest.fixture
def commands(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("STATE", str(tmp_path))
    monkeypatch.delenv("MUJOCO_GUI_TEST_OWNER", raising=False)
    return tmp_path


@pytest.mark.parametrize(("outcome", "status"), [("0", 0), ("42", 42), ("INT", 130), ("TERM", 143)])
def test_runner_cleans_up_only_its_resources(commands, monkeypatch, outcome, status):
    stub(commands, "docker", r"""
case "$1" in
  build)
    while [[ "$1" != --tag ]]; do shift; done
    printf '%s\n' "$2" >> "$STATE/built"
    touch "$STATE/$2"
    ;;
  run)
    while [[ "$1" != --name ]]; do shift; done
    printf '%s\n' "$2" > "$STATE/container"
    touch "$STATE/$2"
    printf '%s\n' "$@" > "$STATE/run-args"
    case "$OUTCOME" in
      INT|TERM) kill -s "$OUTCOME" 0 ;;
      *) exit "$OUTCOME" ;;
    esac
    ;;
  cp)
    read -r container < "$STATE/container"
    [[ "$2" == "$container:/tmp/gui-evidence/." ]]
    touch "$3/copied"
    ;;
  rm)
    [[ "$2" == -f && "$#" == 3 ]]
    rm "$STATE/$3"
    ;;
  image)
    [[ "$2" == rm ]]
    shift 2
    printf '%s\n' "$@" > "$STATE/removed"
    for tag in "$@"; do rm "$STATE/$tag"; done
    ;;
  *) touch "$STATE/unexpected"; exit 2 ;;
esac
""")
    monkeypatch.setenv("OUTCOME", outcome)
    other_resources = [commands / "other-container", commands / "other:test"]
    for resource in other_resources:
        resource.touch()
    output = commands / "evidence"

    result = subprocess.run(
        ["bash", ROOT / "script/ci/gui_runtime.sh", output],
        start_new_session=True, timeout=10, capture_output=True, text=True,
    )

    assert result.returncode == status, result.stderr
    container = (commands / "container").read_text().strip()
    images = (commands / "built").read_text().splitlines()
    assert set(images) == {f"{container}:gui", f"{container}:test"}
    assert set((commands / "removed").read_text().splitlines()) == set(images)
    assert all(not (commands / name).exists() for name in [container, *images])
    assert all(resource.exists() for resource in other_resources)
    assert not (commands / "unexpected").exists()
    assert (output / "copied").exists() == (status == 0)
    args = (commands / "run-args").read_text().splitlines()
    assert args[args.index("--label") + 1].split("=", 1) == ["owner", "mujoco-ci"]


@pytest.mark.parametrize(
    ("display", "glx", "frames", "decimated", "interval", "frozen", "status", "diagnostic"),
    [
        (None, "enabled", 60, 60, 20000, False, 1, "unable to open display"),
        (":wrong", "enabled", 60, 60, 20000, False, 1, "unable to open display"),
        (":test", "disabled", 60, 60, 20000, False, 1, "does not advertise GLX"),
        (":test", "no-context", 60, 60, 20000, False, 1, "OpenGL version string"),
        (":test", "enabled", 1, 1, 20000, True, 1, "Distinct source SHA-256 hashes: 1"),
        (":test", "enabled", 2, 2, 20000, False, 1, "Distinct source SHA-256 hashes: 2"),
        (":test", "enabled", 60, 60, 25000, False, 1, "Source sampling below 45 fps"),
        (":test", "enabled", 30, 30, 20000, False, 1, "Distinct source frames below 10 fps"),
        (":test", "enabled", 60, 30, 20000, False, 1, "Decimated source frames below 10 fps"),
        (":test", "enabled", 60, 60, 20000, False, 0, "Distinct source SHA-256 hashes: 60"),
    ],
    ids=["unset-display", "wrong-display", "no-glx", "no-context", "frozen", "one-redraw",
         "slow-sampling", "slow-motion", "slow-decimated-motion", "moving"],
)
def test_probe_requires_display_gl_and_motion(
    commands, monkeypatch, display, glx, frames, decimated, interval, frozen, status, diagnostic,
):
    if display is None:
        monkeypatch.delenv("DISPLAY", raising=False)
    else:
        monkeypatch.setenv("DISPLAY", display)
    monkeypatch.setenv("GLX", glx)
    monkeypatch.setenv("FRAMES", str(frames))
    monkeypatch.setenv("DECIMATED", str(decimated))
    monkeypatch.setenv("INTERVAL", str(interval))
    monkeypatch.setenv("FROZEN", str(int(frozen)))
    stub(commands, "xdpyinfo", """
if [[ "${DISPLAY:-}" != :test ]]; then
  echo 'unable to open display' >&2
  exit 1
fi
if [[ "$GLX" != disabled ]]; then echo '    GLX'; fi
""")
    stub(commands, "glxinfo", """
if [[ "$GLX" != no-context ]]; then echo 'OpenGL version string: test'; fi
""")
    stub(commands, "mj-up", """
echo "$$" > "$STATE/viewer"
exec /bin/sleep 3600
""")
    stub(commands, "xdotool", """
[[ -s "$STATE/viewer" ]] && echo 123
""")
    stub(commands, "xwininfo", "echo 'Map State: IsViewable'\n")
    stub(commands, "ffmpeg", """
if [[ "$FROZEN" == 1 ]]; then kill -STOP "$(cat "$STATE/viewer")"; fi
for ((i = 0; i < 180; i++)); do
  timestamp=$((i * INTERVAL))
  printf '0, %d, %d, 0, 4, %064x\\n' "$timestamp" "$timestamp" "$((i % FRAMES))"
done > source.sha256
head -n "$DECIMATED" source.sha256 > decimated.sha256
""")
    stub(commands, "ffprobe", """
printf '%s\\n' r_frame_rate=60/1 avg_frame_rate=60/1 nb_read_frames=180
""")

    with subprocess.Popen(
        ["bash", ROOT / "test/gui/probe.sh", commands / "evidence"],
        start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    ) as process:
        try:
            output, _ = process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            output, _ = process.communicate()
            pytest.fail(f"probe did not exit after reporting its result:\n{output}")

    assert process.returncode == status, output
    assert diagnostic in output
    if status == 0:
        assert "Measured source sampling: 50.00 fps" in output
        assert "Measured distinct source frames: 16.67 fps" in output
        assert "Measured decimated source frames: 16.67 fps" in output
    viewer = commands / "viewer"
    if viewer.exists():
        assert not Path(f"/proc/{viewer.read_text().strip()}").exists()
