# MuJoCo

[English](README.md) · [繁體中文](doc/README.zh-TW.md) · [简体中文](doc/README.zh-CN.md) · [日本語](doc/README.ja.md)

MuJoCo 3.12.0 development container. The stream stage steps physics and publishes model assets and state through one HTTP/WebSocket port. The browser sidecar loads the same MJCF in WASM and draws the received state.

<a id="prerequisites"></a>
## Prerequisites

Install Git, Bash, Python 3, `just`, Docker Engine with the Compose plugin, and `curl` on the host. The stream and checkout smoke tests, browser visual test, and viewer recorder use host `curl`.

For a target of 60 fps, use a browser with hardware-accelerated WebGL. Software WebGL can render the scene at a lower frame rate.

<a id="release-image"></a>
## Release image

Starting with `v0.1.0-rc1`, release tags publish the `stream` image to `ghcr.io/ycpss91255-lab/mujoco:<tag>`. To pin an exact build, copy the full image reference from the GitHub release notes into your Dockerfile’s `FROM` line or pull it directly. Replace `<digest>` below with the 64 hexadecimal digits after `sha256:`.

```sh
docker pull 'ghcr.io/ycpss91255-lab/mujoco@sha256:<digest>'
```

<a id="run"></a>
## Run

Use the repository's base wrappers to configure, build, and start a stage.

```bash
./script/checkout_identity.sh isolate
just docker build -t stream
just docker run -t stream -d
just docker exec -t stream mj-up stream
```

The stream image records the full Git commit SHA in the OCI label `org.opencontainers.image.revision` and the environment variable `MUJOCO_REVISION`. When building with `docker build --target stream` directly, pass `--build-arg "MUJOCO_REVISION=$(git rev-parse HEAD)"`. The build fails if the revision is missing or malformed. The label and environment variable record the commit at `HEAD` and do not reflect uncommitted changes.

| Stage | Workload |
| --- | --- |
| devel | Interactive MuJoCo development shell |
| test | Bats, lint tools, and pytest |
| gui | Native MuJoCo simulate with X11 |
| headless | Real-time physics loop |
| stream | Physics, HTTP manifest and assets, and WebSocket state |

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

`MJ_OUTPUT_MODE=python` selects callbacks. In a driver, register with `self.output.register(callback, ("rgb", "joint_state"))`. The default loop supplies timestamps in sim seconds and reads only subscribed sensor kinds. The kinds are `rgb`, `depth`, `joint_state`, `imu`, `lidar_2d` and `lidar_3d`. Set `MJ_IO_PLUGIN=module:function` in `.env.local` before starting the container. The hook receives `model, data, config` before driver setup and can return an object with [optional IO methods](doc/adr/0003-python-output.md#plugin-interface).

Use `publish_step(model, data)` for updates such as simulation time or joint states after every physics step, including stream catch-up steps. Use `publish(model, data)` for updates after sensor callbacks, once per stream frame at `MJ_WS_RATE_HZ` or once per headless step. A plugin can implement both methods and release resources in `close()`.

Python callbacks expose `frame.physics_step` and `frame.stamp_estimated`. The default loop reports the completed physics step for built-in sensor readings after refreshing the state at that step. Custom readers use the supplied readout time and are marked estimated. For a manual `output.step(stamp)` call the step is unknown unless you pass `physics_step=step`.

Isaac exposes these fields in its [Python output API](https://github.com/ycpss91255-lab/isaac/blob/fd987abfd2e0e0e8052edf4e7de42125ddcb5034/README.md#L303-L313). Its browser viewer's [stream entry point](https://github.com/ycpss91255-lab/omniverse_web_viewer/blob/364b39af9ab3d3aef08a42364c202cf1cfeb9547/apps/stream-only/src/main.ts#L19-L24) connects a WebRTC video element. Isaac's Python callback fields have no counterpart there, so browser wire metadata parity for these fields is N/A.

Depth uses contiguous `float32` images in meters, with `+inf` for background pixels.

A site with both an accelerometer and a gyro provides an IMU source. IMU orientation uses `(w, x, y, z)`. Without a `framequat` on the same site, `orientation` is `None`. A ROS bridge should report unknown orientation by setting `orientation_covariance[0] = -1` per REP-145.

A lidar site casts along local +Z. The 2D scan pairs ranges in meters with azimuths in the parent body's XY plane, measured in radians. Both arrays use `float32` and follow MJCF sensor order. MuJoCo rangefinders report `-1.0` for a miss. The 3D output omits misses and returns an `(N, 3)` `float32` array of XYZ hit positions in the parent body frame, measured in meters from the body origin.

To push the floor pallet, run the warehouse scene in the [mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) layer with `MJ_IO_PLUGIN=mujoco_ros_io:setup`. Send forward velocity on `/cmd_vel` from a second terminal. [`warehouse_pushback.yaml`](example/README.md#warehouse-pushback)

[Warehouse sensor measurements and commands](example/README.md#warehouse-sensors)

```text
ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc3@sha256:b9727111183f4575fea6978397a493c26979695d0686be29efe3d31125422d4e
```

With no plugin, leaving `MJ_ROS` unset or setting it to `0` runs without ROS. `MJ_ROS=1` stops startup.

<a id="stream-configuration"></a>
## Stream configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `MJ_MODEL` | Bundled pendulum | MJCF entry file |
| `MODEL_PATH` | Empty | Colon-separated search roots for MJCF and Scene YAML assets |
| `MJ_STREAM` | `1` in the stream stage, otherwise `0` | Set to `1` to serve state from `just run scene` |
| `MJ_OUTPUT_MODE` | `python` | Python callback output mode. The supported value is `python`. |
| `MJ_WS_BIND` | IPv4 loopback | HTTP and WebSocket listen address. Set an IPv4 address or `all` for all IPv4 interfaces. |
| `MJ_WS_PORT` | `9010` | HTTP and WebSocket port |
| `MJ_WS_RATE_HZ` | `60` | Maximum per-client frame rate, integer 1–1000 |
| `MJ_WS_AUTH_KEY` | Empty | Optional WebSocket first-message key |
| `MJ_IO_PLUGIN` | Empty | Optional Python I/O plugin (`module:function`) |
| `MJ_WS_HOST` | `127.0.0.1` | Browser-reachable simulator host when `network.public_ip` is absent |
| `SERVE_PORT` | `5174` | Viewer HTTP port |
| `MJ_VIEWER_IMAGE` | `ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc3@sha256:7ab6b1b863ecccc97e6f3695c753064ae93136b2c20997b7438e2b4f376e92ea` | Viewer image override for the run hook |
| `MJ_SKIP_STREAM_POST_RUN` | `0` | Set to `1` to skip the detached stream post-run hook |
| `MJ_ALLOW_SHARED_IDENTITY` | `0` | Set to `1` to opt out of the checkout identity guard |

The viewer and simulator share host loopback. A client in a separate Docker
bridge network cannot use that loopback address. For LAN access, setting
`network.public_ip` makes the detached stream hook select `MJ_WS_BIND=all`.
An explicit `MJ_WS_BIND` takes precedence. If you bind to one interface,
point the viewer at that address with `network.public_ip` or `MJ_WS_HOST`.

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

### Stream security

`MJ_WS_AUTH_KEY` protects only the `/ws` WebSocket. Anyone who can reach
the stream port can download `/model/manifest.json` and `/model/{path}`
over HTTP without the key.

Before opening the stream to the LAN with `MJ_WS_BIND=all` or
`network.public_ip`, restrict access with a firewall or bind to a trusted
interface. For a non-loopback `MJ_WS_HOST`, set `MJ_WS_BIND` or
`network.public_ip` too. Otherwise the viewer targets a LAN address while
the stream listens only on loopback.

The viewer container uses host networking, so `SERVE_PORT` (default
`5174`) listens on all interfaces by default. It serves only static viewer
files. Restrict access to this port too, since the viewer JavaScript
includes the configured key.

<a id="upstream-distribution"></a>
## Differences from the official MuJoCo distribution

The official MuJoCo 3.12.0 release provides the engine and native tools, and upstream publishes Python bindings. This checkout installs the pinned upstream Python package in a Ubuntu 24.04 container. It adds the `mj-up` launcher, scene assembly and driver lifecycle, and an HTTP/WebSocket state stream with a separate browser viewer. The GUI stage runs `simulate` from the upstream release. The Python stages use the pip package `mujoco==3.12.0`. [Official release](https://github.com/google-deepmind/mujoco/releases/tag/3.12.0)

Build and package definitions ([Dockerfile](Dockerfile), [requirements.txt](requirements.txt)).

<a id="stopping-a-workload"></a>
## Stopping a workload

For a workload started with `just docker exec -t stream mj-up stream`, press Ctrl-C in that same terminal. The TTY interrupts `mj-up` and leaves the container running. Use the same procedure for the `headless` and `gui` variants.

Press Ctrl-C in the interactive terminal that started `just run scene`. The terminal supervisor forwards SIGTERM to the driver. The default loop exits and runs cleanup, leaving the detached container available for another scene. Custom loops must check `_should_quit` and return. If a workload was started without an interactive terminal or you need to stop the entire checkout, run `just docker stop` from that checkout. It removes the checkout's containers, including its viewer.

<a id="caches"></a>
## Caches

| Cache | Location | How to clear |
| --- | --- | --- |
| Docker build layers | Docker builder storage on the host | Run `just docker prune --builder` to remove unused build cache eligible under the default `until=24h` filter. This applies across the Docker daemon, including cache from other checkouts. Preview with `just docker prune --builder --dry-run`. |
| Python bytecode | `__pycache__/` next to imported modules, including modules in bind mounts | Remove generated `__pycache__/` directories in the checkout after stopping the workload. |
| pytest state | `.pytest_cache/` at the pytest root, typically the checkout | Run pytest with `--cache-clear` or remove that directory. |

The image builds install Python packages with `--no-cache-dir`. Scene YAML staging uses an `mj-scene-*` temporary directory that is removed during normal driver shutdown.

| Persistent mount | Host | Container | Purpose and cleanup |
| --- | --- | --- | --- |
| ROS logs (persistent bind mount) | `${WS_PATH}/ros/log` | `~/.ros/log` | ROS node logs persist on the host after container removal. Clear old log files from the host directory when the workload is stopped. |

<a id="physics"></a>
## Physics

See the [physics context](doc/CONTEXT.md) for terminology and decisions on model options and runtime timing.

See [mujoco_physics_test](https://github.com/ycpss91255-lab/mujoco_physics_test) for physics experiments and the [reproduction guide](https://github.com/ycpss91255-lab/mujoco_physics_test/blob/main/doc/experiments/REPRODUCE.md) for drivers, inputs, and checks.

<a id="related-repositories"></a>
## Related repositories

| Repository | Purpose |
| --- | --- |
| [mujoco_web_viewer](https://github.com/ycpss91255-lab/mujoco_web_viewer) | Browser viewer for MuJoCo state streams. |
| [mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) | ROS 2 interfaces for simulation time, joints, and sensors. |
| [mujoco_physics_test](https://github.com/ycpss91255-lab/mujoco_physics_test) | Reproducible MuJoCo physics experiments. |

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
`script/ci/ros_example.sh` checks ROS topics using `mujoco_ros_io v0.1.0-rc3`. The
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
