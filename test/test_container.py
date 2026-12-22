from pathlib import Path
import re
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def test_container_stages_and_gui_mount():
    assert (ROOT / "Dockerfile").is_file(), "MuJoCo Dockerfile is missing"
    docker = (ROOT / "Dockerfile").read_text()
    for stage in ("gui", "headless", "stream"):
        assert re.search(rf'^FROM devel AS {stage}\nHEALTHCHECK NONE\nCMD \["sleep", "infinity"\]$', docker, re.M)
    with (ROOT / "setup.toml").open("rb") as config:
        settings = tomllib.load(config)
    assert settings["gui"]["mode"] == "off"
    assert settings["lifecycle"]["init"] is True
    assert settings["stage:gui"]["gui.mode"] == "force"


def test_entrypoint_runs_without_ros_and_preserves_nounset():
    import subprocess
    result = subprocess.run(
        ["bash", "-euc", '''
source() {
    return 1
}
builtin source script/entrypoint.sh
[[ $- == *u* ]]
'''], capture_output=True, text=True, cwd=ROOT,
    )
    assert result.returncode == 0, result.stderr


def test_stream_smoke_checks_idle_container_then_executes_workload():
    smoke = (ROOT / "script/ci/stream_smoke.sh").read_text()
    assert smoke.index("docker run -d") < smoke.index("pgrep -c -f mjviz")
    assert smoke.index("pgrep -c -f mjviz") < smoke.index("mj-up stream")
    assert smoke.index("mj-up stream") < smoke.index("/healthz")


def test_stream_smoke_exercises_checkout_isolation_and_hook_cleanup():
    smoke = (ROOT / "script/ci/stream_smoke.sh").read_text()
    checkout_smoke = (ROOT / "script/ci/checkout_smoke.sh").read_text()
    assert 'bash script/ci/checkout_smoke.sh "$image"' in smoke
    assert "checkout_identity.sh isolate" in checkout_smoke
    assert "script/run.sh -t stream -d" in checkout_smoke
    assert "script/stop.sh" in checkout_smoke
    assert "/healthz" in checkout_smoke


def test_base_stage_probes_inherited_identity():
    docker = (ROOT / "Dockerfile").read_text()
    probe = re.search(r"^FROM \$\{BASE_IMAGE\} AS base\n(.*?)^FROM ", docker, re.M | re.S)
    assert probe, "expected a base stage that captures the inherited UID and GID"
    assert not re.search(r"^USER ", probe[1], re.M)
    assert "id -u" in probe[1]
    assert "id -g" in probe[1]
    assert re.search(r"^FROM base AS sys\n", docker, re.M)
    assert re.search(r"^FROM sys AS devel-base\n", docker, re.M)
