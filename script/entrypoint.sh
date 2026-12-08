#!/usr/bin/env bash
# Sourced by the base entrypoint before it starts the workload.
if [[ -r /opt/ros/jazzy/setup.bash ]]; then
  case $- in
    *u*) set +u; source /opt/ros/jazzy/setup.bash --; set -u ;;
    *) source /opt/ros/jazzy/setup.bash -- ;;
  esac
fi
