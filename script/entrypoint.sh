#!/usr/bin/env bash
# Sourced by the base entrypoint before it starts the workload.
set +u
# shellcheck disable=SC1091
source /opt/ros/jazzy/setup.bash --
set -u
export PATH="/opt/ros/jazzy/opt/mujoco_vendor/bin:$PATH"
