#!/usr/bin/env bash
set -euo pipefail

packages="$(dpkg-query -W -f='${Package} ${Status}\n' | awk '$NF == "installed" && $1 ~ /^(ros-|ros2-|python3-(ros|rclpy|rcl-|ament-|colcon-))/ {print $1}')"
if [[ -n "$packages" ]]; then
  printf 'ROS packages installed:\n%s\n' "$packages" >&2
  exit 1
fi
test ! -e /opt/ros
/opt/mujoco-venv/bin/python -c 'from importlib.util import find_spec; assert find_spec("rclpy") is None, "rclpy is importable"'
