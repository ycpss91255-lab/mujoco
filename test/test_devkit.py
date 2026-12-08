import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "framework"))


def test_import_without_engine():
    subprocess.run(
        [sys.executable, "-S", "-c", "import mj_devkit, sys; assert 'mujoco' not in sys.modules"],
        env={**os.environ, "PYTHONPATH": str(ROOT / "framework")}, check=True,
    )


def test_custom_driver(tmp_path):
    from mj_devkit.run_scene import build_driver

    path = tmp_path / "driver.py"
    path.write_text("from mj_devkit import MjDriver\nclass Driver(MjDriver):\n MODEL = 'override.xml'\n")
    assert build_driver("cli.xml", path).MODEL == "override.xml"
    path.write_text(path.read_text() + "class Second(MjDriver): pass\n")
    with pytest.raises(ValueError, match="exactly one"):
        build_driver("cli.xml", path)


def test_setup_error_and_signals(capsys):
    from mj_devkit import MjDriver

    class Driver(MjDriver):
        MODEL = ROOT / "example/models/pendulum/pendulum.xml"
        closed = False

        def setup(self, model, data):
            signal.raise_signal(signal.SIGINT)
            assert self._should_quit
            raise RuntimeError("setup failed")

        def shutdown(self):
            self.closed = True

    previous = signal.getsignal(signal.SIGINT)
    driver = Driver()
    assert driver.run() == 1
    assert driver.closed
    assert signal.getsignal(signal.SIGINT) == previous
    assert "Traceback" in capsys.readouterr().err


def test_driver_rejects_frozen_timestep():
    result = subprocess.run(
        [sys.executable, "-c", """
import sys
from mj_devkit import MjDriver

class Frozen(MjDriver):
    def setup(self, model, data):
        model.opt.timestep = 0

sys.exit(Frozen(sys.argv[1]).run())
""", str(ROOT / "example/models/pendulum/pendulum.xml")],
        cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT / "framework")},
        capture_output=True, text=True, timeout=4,
    )
    assert result.returncode == 1
    assert "positive timestep" in result.stderr
