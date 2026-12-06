#!/usr/bin/env bash
# Sourced by the base entrypoint before it starts the workload.
# shellcheck disable=SC1091
source /opt/ros/jazzy/setup.bash --
export PATH="/opt/ros/jazzy/opt/mujoco_vendor/bin:$PATH"
