# Tests

Install `curl` on the host before running the stream and checkout smoke tests,
the browser visual test, or the viewer recorder.

```bash
./script/checkout_identity.sh isolate
just docker build -t test
just docker run -t test -- bash script/ci/unit.sh
bash script/ci/stream_smoke.sh
bash script/ci/headless_smoke.sh --check-frozen
bash script/ci/stream_visual_e2e.sh --check-frozen
bash script/ci/ros_example.sh
```

For local runs, set `MUJOCO_DOCKER_LABELS` to space-separated `key=value`
pairs (for example, `a=1 b=2`) to add labels alongside the owner on direct
`docker build` and `docker run` calls. Keys must be nonempty. These settings
do not apply to Compose, including containers started by headless smoke,
checkout smoke, or the viewer recording's stream launcher. Set `MUJOCO_DOCKER_BUILDER` to a
builder name to use `docker buildx build --builder NAME --load`. With both
variables unset, CI scripts use `docker build` and add only the owner label.

## Local checks and pre-push

Run `./script/test --all` to build the `devel-test` image and run ShellCheck,
Hadolint, Bats, baseline-checked pytest, headless and stream smoke, the pinned
viewer manifest and browser motion checks, and the ROS example. The runtime
checks use host Python and `curl`. The browser check also needs Chromium,
Playwright 1.55.0, NumPy, and Pillow as in Main CI. Set `MJ_PYTHON` to
the Python environment holding the browser dependencies.

Run `./script/test --changed` to check whitespace and select checks from
changes since the merge base with `origin/main`. It includes staged, unstaged,
and untracked files. Documentation and repository metadata paths run README
parity in a `python:3.12` container that installs pytest. Changes to tests and
stage-specific CI scripts select their corresponding suites. Runtime CI scripts
also select the unit suite, which tests those scripts. Shared files and
other paths select the full suite. Set `MUJOCO_TEST_BASE` to override the base.

The unit scope uses the existing checkout isolation helper. It may add image
and Compose project overrides to `setup.local.toml` in the checkout running
the tests.

Install the hook with `git config --local core.hooksPath .githooks`.
It runs `script/test --changed` on each outgoing branch tip in a
temporary worktree. The hook removes the worktree’s isolated test image
after the unit check, including when the check fails. Direct runs keep their test
image for reuse. Existing branches compare with their remote tip.
New branches compare with the remote-tracking main branch. Use
`git push --no-verify` to skip the hook for one push.

The build runs ShellCheck, Hadolint and Bats. The unit command uses the
container's MuJoCo Python environment and enforces the collection floor in
`test/pytest-baseline.txt`. The stream smoke checks the idle process list,
executes the launcher, and probes motion, assets, and authentication on an
isolated port. Set `STREAM_IMAGE` to reuse a
stream image. To probe a running server, use
`python3 script/ci/stream_probe.py BASE_URL` with its `MJ_WS_AUTH_KEY`.

The headless smoke drives `just run scene` through a PTY. It requires increasing
simulation time, exit status zero after Ctrl-C and an idle container afterward.
The visual job checks health, the manifest and advancing WebSocket state, then
uses Chromium to verify changing canvas pixels. With `--check-frozen`, both
jobs repeat their checks against a driver that steps no physics. Headless must
reject the missing time progress, and Chromium must reject a ready canvas
whose pixels remain static. Native frame fixtures check depth orientation and
background, IMU channel and quaternion order, and lidar hit and miss values.
`script/ci/ros_example.sh` uses the digest-pinned mujoco_ros_io rc4 layer
to check domain isolation, clock progress, joint feedback and motion under
`/cmd_vel`. Set `ROS_STREAM_IMAGE` to reuse a local copy. Both application
packages build and test in `ros:jazzy`. The live checks require 640×480 RGB
and depth images, a three-range laser scan and an IMU with unknown orientation.
The README test checks heading anchors and language
links across the root and both example README sets.

## Run-hook smoke tests

The test image build runs the wrapper hook specs. With Bats and Python 3.11+
installed on the host, you can also run the relevant specs directly.

```bash
bats test/bats/smoke/model_mount_spec.bats test/bats/smoke/post_run_hook_spec.bats
```

The specs use a Docker stub to exercise operator volume warnings, missing
bind-source errors, detached viewer selection, and viewer pull diagnostics.

## Measure browser frame and stream rates

Start the bundled pendulum with the [README stream flow](../../README.md#run)
with the default viewer image. Use a dedicated 640×480 X11 display with Playwright Chromium
and FFmpeg with the `x11grab` input device installed.

```sh
DISPLAY=:81 python3 script/ci/measure_viewer_fps.py \
  http://127.0.0.1:5174/ .demo-artifacts/viewer.mp4
ffprobe -v error -select_streams v:0 -show_entries stream=avg_frame_rate,nb_frames \
  .demo-artifacts/viewer.mp4
ffmpeg -i .demo-artifacts/viewer.mp4 -vf mpdecimate,showinfo -an -f null -
```

Start the measurement while the pendulum is swinging. The probe reports viewer
animation callbacks and incoming WebSocket messages on the same ten-second
browser clock. It writes the Chromium GPU report next to the clip. Use
`--gpu` to select the ANGLE EGL backend. When running Chromium in a container,
pass through `/dev/dri` and grant the browser user access to the video and
render groups. Check WebGL and the renderer in the GPU report.

## PR video checklist

Build the viewer runtime from the viewer repository and tag it locally.
Pick two free ports for `stream.ports.ws` and `stream.ports.serve` in
`config/host.yaml`. Set `MJ_VIEWER_IMAGE` to the local tag when you run the
stream stage.

```bash
MJ_VIEWER_IMAGE=mujoco-viewer:local just docker run -t stream -d
MJ_SCENE_STAGE=stream just run scene example/camera_bot.yaml
```

For ROS commands, see the [Jazzy example](../../example/ros2/README.md#run-with-mujoco). Run the recorder with the viewer URL, substituting
your selected serve port.

```bash
RUNNING_VIEWER_URL=http://127.0.0.1:5174/ bash script/ci/record_demo.sh
just docker stop
```

Browser recording requires Playwright with Chromium, Pillow, and FFmpeg.
The recorder verifies canvas motion and saves ten seconds of video.
It can also launch its own development viewer using `VIEWER_IMAGE` or
`VIEWER_SRC`. With neither set, it tries the sibling viewer repository
and falls back to native rendering with EGL. Set `MUJOCO_GL=osmesa` to use
an existing OSMesa installation.

Review `.demo-artifacts/demo.mp4` and confirm the camera bot drives. The
recorder also writes `.demo-artifacts/demo.gif`. Include `./demo.mp4` in
the PR body and attach the MP4 using
`gh pr create --body-file BODY.md --attach .demo-artifacts/demo.mp4`.
