#!/usr/bin/env bats

@test "sim image has no ROS packages" {
  bash "${BATS_TEST_DIRNAME}/assert_ros_free.sh"
}

@test "Python and simulate load the MuJoCo 4.2.0 wheel library" {
  /opt/mujoco-venv/bin/python - <<'PYTHON'
from pathlib import Path
import mujoco

library = Path(mujoco.__file__).with_name("libmujoco.so.4.2.0")
loaded = {line.split()[-1] for line in Path("/proc/self/maps").read_text().splitlines()
          if "libmujoco.so" in line}
assert loaded == {str(library)}, loaded
assert mujoco.__version__ == mujoco.mj_versionString() == "4.2.0"
PYTHON
  ldd /opt/mujoco-native/bin/simulate | grep -F 'libmujoco.so.4.2.0 => /opt/mujoco-native/'
  test "$(readlink -f /opt/mujoco-native/lib/libmujoco.so.4.2.0)" = \
    /opt/mujoco-venv/lib/python3.12/site-packages/mujoco/libmujoco.so.4.2.0
}

@test "mj-up loads and steps the bundled pendulum" {
  /usr/local/lib/base/entrypoint.sh mj-up headless --steps 20
}
