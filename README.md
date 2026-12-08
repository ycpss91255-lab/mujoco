# MuJoCo

[English](README.md) · [繁體中文](doc/README.zh-TW.md) · [简体中文](doc/README.zh-CN.md) · [日本語](doc/README.ja.md)

MuJoCo 3.12.0 development container. The stream stage steps physics and publishes model assets and state through one HTTP/WebSocket port. The browser sidecar loads the same MJCF in WASM and draws the received state.

<a id="prerequisites"></a>
## Prerequisites

Install Git, Bash, Python 3, `just`, Docker Engine with the Compose plugin, and `curl` on the host. The stream and checkout smoke tests, browser visual test, and viewer recorder use host `curl`.

For a target of 60 fps, use a browser with hardware-accelerated WebGL. Software WebGL can render the scene at a lower frame rate.

<a id="run"></a>
## Run

Use the repository's base wrappers to configure, build, and start a stage.

```bash
./script/checkout_identity.sh isolate
just docker build -t stream
just docker run -t stream -d
just docker exec -t stream mj-up stream
```

| Stage | Workload |
| --- | --- |
| devel | Interactive MuJoCo development shell |
| test | Bats, lint tools, and pytest |
| gui | Native MuJoCo simulate with X11 |
| headless | Real-time physics loop |
| stream | Physics, HTTP manifest and assets, and WebSocket state |
| stream-ros-legacy | Stream image with the optional Jazzy runtime for the bundled ROS plugin |

Open the viewer at `http://127.0.0.1:5174/`. The detached run starts an idle
MuJoCo container and the viewer. The exec starts the bundled pendulum.
Use `just docker stop` to remove the stack and its viewer. For X11 or
headless physics, replace both instances of `stream` in the run/exec
commands with `gui` or `headless` and build the matching stage.

Use one checkout per instance. The isolation script gives each checkout
its own image and Compose project. For multiple instances from one checkout
using the base `multi_run` pattern, use a distinct Compose `-p` project per
instance. With host networking, assign each instance distinct stream and
viewer ports and set a distinct `ROS_DOMAIN_ID` in its `.env.local` when
using ROS.

The default scene is the bundled pendulum. Set `MJ_MODEL` to an absolute
path inside the container or a relative path resolved against the working
directory, `models/`, then the colon-separated roots in `MODEL_PATH`.
Keep model dependencies inside the entry file's directory. To mount
converted assets, copy `setup.mujoco_sample.toml` to `setup.local.toml`
before isolating the checkout, or merge its settings into your existing
file. The sample mounts `sim_asset/` read-only. The pre-run hook prepares
`ros/log/` as the host user and reports missing bind sources. The local
volume list replaces the repository list when specified. Keep the workspace
and ROS log mounts in your local list. The pre-run hook warns about any
repository mounts that the local list drops.

<a id="scenes-and-drivers"></a>
## Scenes and drivers

```bash
just docker run -t headless -d
just run scene example/models/pendulum/pendulum.xml
# With a detached stream container:
MJ_SCENE_STAGE=stream just run scene example/camera_bot.yaml
```

Build the matching stage before running these commands. `MJ_SCENE_STAGE` defaults to `headless`. The deprecated `MJ_SCENE_TARGET` alias warns when set. Press Ctrl-C in the terminal to stop the scene and return to the prompt. A custom driver supplied with `--driver path.py` defines one `MjDriver` subclass. Its `MODEL` overrides the command-line path. Implement `setup(model, data)`, `main()` and `shutdown()` as needed. A custom streaming loop must yield to the event loop. SIGINT and SIGTERM set `_should_quit`.

Scene YAML resolves absolute paths, relative paths under `MODEL_PATH` or beside the YAML, and `package://pkg/path.xml` under those roots. Poses use meters and roll/pitch/yaw degrees. Objects support `count`, `spacing` and `mobility: static|dynamic`. A `variant` selects a sibling `model.<variant>.xml`. The portable spawn override is `spawn_overrides: {visible: false}` on a robot or object. It hides the spawned geometry and preserves collision properties. Other override keys raise an error. Author sensors in MJCF. The runner puts the assembled MJCF and dependencies in a temporary directory for the lifetime of the workload.

<a id="python-output"></a>
## Python output

The ROS desktop base previously exposed Pillow (`PIL`) 10.2.0, SciPy 1.11.4, OpenCV (`cv2`) 4.6.0, and Matplotlib 3.6.3 through the simulator venv’s system site-packages. The ROS-free stages no longer include these packages. Install any that your driver or plugin imports into the Python environment used to run it.

`MJ_OUTPUT_MODE=python` selects callbacks. In a driver, register with `self.output.register(callback, ("rgb", "joint_state"))`. The default loop supplies timestamps in sim seconds and reads only subscribed sensor kinds. The kinds are `rgb`, `depth`, `joint_state`, `imu`, `lidar_2d` and `lidar_3d`. Set `MJ_IO_PLUGIN=module:function` in `.env.local` before starting the container. The hook receives `model, data, config` before driver setup and can return an object with `publish(model, data)` and `close()`. The bundled `mjviz.ros:setup_ros` publishes clock and joints and supports the [camera bot Jazzy examples](example/ros2/README.md). `MJ_ROS=1` remains a deprecated alias. Build and run `stream-ros-legacy` for either setting until [#43](https://github.com/ycpss91255-lab/mujoco/issues/43) moves ROS I/O out of the simulator.

Python callbacks expose `frame.physics_step` and `frame.stamp_estimated`. The default loop reports the completed physics step for built-in sensor readings after refreshing the state at that step. Custom readers use the supplied readout time and are marked estimated. For a manual `output.step(stamp)` call the step is unknown unless you pass `physics_step=step`.

Isaac exposes these fields in its [Python output API](https://github.com/ycpss91255-lab/isaac/blob/fd987abfd2e0e0e8052edf4e7de42125ddcb5034/README.md#L303-L313). Its browser viewer's [stream entry point](https://github.com/ycpss91255-lab/omniverse_web_viewer/blob/364b39af9ab3d3aef08a42364c202cf1cfeb9547/apps/stream-only/src/main.ts#L19-L24) connects a WebRTC video element. Isaac's Python callback fields have no counterpart there, so browser wire metadata parity for these fields is N/A.

Depth uses contiguous `float32` images in meters, with `+inf` for background pixels. IMU orientation uses `(w, x, y, z)`. A lidar site casts along local +Z. The 2D scan returns paired `float32` ranges in meters and world XY azimuths in radians, in MJCF sensor order. MuJoCo rangefinders report `-1.0` for a miss. The 3D output omits misses and returns an `(N, 3)` `float32` array of world XYZ hit positions in meters.

<a id="stream-configuration"></a>
## Stream configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `MJ_MODEL` | Bundled pendulum | MJCF entry file |
| `MODEL_PATH` | Empty | Colon-separated search roots for MJCF and Scene YAML assets |
| `MJ_STREAM` | `1` in the stream stage, otherwise `0` | Set to `1` to serve state from `just run scene` |
| `MJ_OUTPUT_MODE` | `python` | Python callback output mode. The supported value is `python`. |
| `MJ_WS_PORT` | `9010` | HTTP and WebSocket port |
| `MJ_WS_RATE_HZ` | `60` | Maximum per-client frame rate, integer 1–1000 |
| `MJ_WS_AUTH_KEY` | Empty | Optional WebSocket first-message key |
| `MJ_IO_PLUGIN` | Empty | Optional Python IO plugin. `mjviz.ros:setup_ros` requires `stream-ros-legacy`. |
| `MJ_ROS` | `0` | Deprecated alias for the bundled ROS IO plugin, available in `stream-ros-legacy` |
| `MJ_WS_HOST` | `127.0.0.1` | Browser-reachable simulator host when `network.public_ip` is absent |
| `SERVE_PORT` | `5174` | Viewer HTTP port |
| `MJ_VIEWER_IMAGE` | `ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc2` | Viewer image override for the run hook |
| `MJ_SKIP_STREAM_POST_RUN` | `0` | Set to `1` to skip the detached stream post-run hook |
| `MJ_ALLOW_SHARED_IDENTITY` | `0` | Set to `1` to opt out of the checkout identity guard |

Copy `config/host.yaml.example` to `config/host.yaml` to configure the
browser-reachable `network.public_ip`, `stream.ports.ws`,
`stream.ports.serve`, `stream.rate_hz`, and `stream.auth_key`.
Set workload environment overrides in `.env.local`. Use
`just docker exec -t stream mj-up --print-config` to see resolved simulator
settings with the key redacted. Check `/healthz` on the stream port after
starting `mj-up stream`. MuJoCo uses the solver and integrator configured
in MJCF. The browser viewer owns its UI.

See the [protocol](doc/PROTOCOL.md), [changelog](doc/changelog/CHANGELOG.md),
[organization setup](doc/ORG_SETUP.md), and [parity matrix](doc/PARITY.md).

<a id="container-permissions"></a>
## Container permissions

The container runs as a non-root user with the host UID. Privileged mode is disabled by default. Add only the device mappings and capabilities your workload requires in `setup.local.toml`. If the workload explicitly requires privileged mode, the setting is `privileged = true` under `[security]`.

```toml
[[devices.bindings]]
path = "/dev/video0:/dev/video0"

[[security.cap_add]]
cap = "NET_ADMIN"
```

<a id="smoke-tests"></a>
## Smoke tests

The stream smoke test checks WebSocket motion, model assets, and authentication.
`script/ci/ros_example.sh` checks ROS topics using `stream-ros-legacy`. The
headless smoke test checks that simulation time advances and Ctrl-C stops the
workload.

```bash
bash script/ci/stream_smoke.sh
bash script/ci/headless_smoke.sh --check-frozen
```

<a id="testing-toolkit"></a>
## Testing toolkit

The test image runs ShellCheck, Hadolint, and Bats during the build. Run the
pytest suite in the image to use its MuJoCo and Python dependencies.

```bash
./script/checkout_identity.sh isolate
just docker build -t test
just docker run -t test -- bash script/ci/unit.sh
```

The test guide covers the Chromium motion check, native sensor fixtures, and
ROS example tests. [Test guide](doc/test/TEST.md)

<a id="pr-checklist"></a>
## PR checklist

Record the result locally with `bash script/ci/record_demo.sh`. Attach the MP4 to the pull request with `gh pr create --attach .demo-artifacts/demo.mp4` when opening it or `gh pr edit --attach .demo-artifacts/demo.mp4` when updating it. Include `./demo.mp4` in the PR body. See the [recording instructions](doc/test/TEST.md).
