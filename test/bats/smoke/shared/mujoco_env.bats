#!/usr/bin/env bats

@test "ROS vendor and Python use MuJoCo 3.12.0" {
  dpkg-query -W ros-jazzy-mujoco-vendor ros-jazzy-mujoco-ros2-control
  test -x /opt/ros/jazzy/opt/mujoco_vendor/bin/simulate
  /opt/mujoco-venv/bin/python - <<'PY'
import ctypes
import mujoco
vendor = ctypes.CDLL("/opt/ros/jazzy/opt/mujoco_vendor/lib/libmujoco.so.3.12.0")
vendor.mj_versionString.restype = ctypes.c_char_p
assert vendor.mj_versionString().decode() == mujoco.__version__ == "3.12.0"
assert mujoco.mj_versionString() == "3.12.0"
PY
}

@test "mj-up loads and steps the bundled pendulum" {
  /usr/local/lib/base/entrypoint.sh mj-up headless --steps 20
}
