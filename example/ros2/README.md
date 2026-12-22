# example/ros2 -- app-side ROS 2 templates

These ROS 2 Jazzy nodes subscribe to camera images from a MuJoCo scene and publish velocity commands on `/cmd_vel`.

The MuJoCo IO plugin publishes simulated images and reads velocity commands. The application packages use standard ROS 2 messages.

Two templates are provided so you can pick your language:

| Package | Build type | Language | Nodes |
|---|---|---|---|
| [`src/example_app_py`](src/example_app_py/) | `ament_python` | Python | `camera_subscriber`, `cmd_vel_publisher` |
| [`src/example_app_cpp`](src/example_app_cpp/) | `ament_cmake` | C++ | `camera_subscriber`, `cmd_vel_publisher` |

Both templates are minimal but real: colcon-buildable and `ament_lint`-clean.
Copy one, rename it, and replace the node bodies with your own logic.

<a id="topics"></a>
## Topics

The table lists the node defaults. If your scene uses another camera namespace, set `camera_topic` to its image topic (for example, `/jetbot/camera/color/image_raw` for the Jetbot integration scene).

| Direction | Topic | Type | ROS 2 parameter |
|---|---|---|---|
| MuJoCo -> app (inbound) | `/camera_bot/camera/color/image_raw` | `sensor_msgs/Image` | `camera_topic` |
| app -> MuJoCo (outbound) | `/cmd_vel` | `geometry_msgs/Twist` | `cmd_vel_topic` |

<a id="prerequisites"></a>
## Prerequisites

- Docker (the example is exercised inside the official `ros:jazzy` image;
  you do not need a host ROS 2 install).

<a id="build"></a>
## Build

Run from this directory (`example/ros2/`):

```bash
docker run --rm -v "$PWD":/ws -w /ws ros:jazzy \
  bash -c 'source /opt/ros/jazzy/setup.bash && colcon build'
```

`colcon` discovers both packages under `src/` and builds them. Artifacts
land in `build/`, `install/`, `log/` (all gitignored).

<a id="lint-and-test"></a>
## Lint and test

`ament_lint` runs through `colcon test` (the standard ROS 2 path):

```bash
docker run --rm -v "$PWD":/ws -w /ws ros:jazzy bash -c '
  source /opt/ros/jazzy/setup.bash &&
  colcon build &&
  colcon test &&
  colcon test-result --all'
```

A clean run reports `0 errors, 0 failures` (the C++ `cppcheck` linter is
skipped because the optional tool is not in the base image -- that is a
skip, not a failure).

<a id="run-with-mujoco"></a>
## Run with a MuJoCo scene

The rc1 layer supports driving and joint feedback. Camera images require a sensor-enabled layer planned for rc2. [`MJ_IO_PLUGIN=mujoco_ros_io:setup`](../README.md#warehouse-pushback)

```bash
docker run --rm --name camera-bot --ipc shareable -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc1@sha256:1ada1e56192ba76b30981cc5cef2a8ae53f1c13627960ce9a1e5db3cd8de2d78 \
  mj-up scene /opt/mujoco/example/camera_bot.yaml
```

```bash
docker run --rm --network container:camera-bot --ipc container:camera-bot --user 1000:1000 -e HOME=/tmp -e ROS_DOMAIN_ID=73 -e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST -v "$PWD":/ws -w /ws ros:jazzy bash -c '
  source /opt/ros/jazzy/setup.bash &&
  source install/setup.bash &&
  ros2 run example_app_py camera_subscriber'
```

With the sensor-enabled rc2 image, expect one `[FRAME OK]` log line per received camera frame. In
another container, publish motion:

```bash
docker run --rm --network container:camera-bot --ipc container:camera-bot --user 1000:1000 -e HOME=/tmp -e ROS_DOMAIN_ID=73 -e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST -v "$PWD":/ws -w /ws ros:jazzy bash -c '
  source /opt/ros/jazzy/setup.bash &&
  source install/setup.bash &&
  ros2 run example_app_py cmd_vel_publisher'
```

Each `[CMD_VEL OK]` line reports a Twist published by the node. The C++ package uses the same parameters:
`ros2 run example_app_cpp camera_subscriber` /
`ros2 run example_app_cpp cmd_vel_publisher`.

CI checks these templates with `colcon build` and `ament_lint` in the hosted ROS container.

<a id="make-it-yours"></a>
## Make it yours

1. Copy `src/example_app_py` or `src/example_app_cpp` to your own name.
2. Rename the package: the directory, the `name` in `package.xml`, and
   (Python) `package_name` in `setup.py` / the inner module directory, or
   (C++) `project()` in `CMakeLists.txt`.
3. Set `camera_topic` and `cmd_vel_topic` to the topics used by your scene.
4. Replace the node bodies with your application logic.

<a id="license"></a>
## License

Apache-2.0. See the license headers in each package.

<a id="translations"></a>
## Translations

[English](README.md) · [繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)
