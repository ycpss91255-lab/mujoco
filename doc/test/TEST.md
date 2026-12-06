# Tests

Install the pinned simulation dependencies and pytest, then run
`python3 -m pytest -q test` from the repository root. The tests exercise
manifest inputs, path policy, authentication and timeout, mocap and qpos,
rate limiting, peer queue bounds, reload, motion detection, and CI rollup.

Build the development smoke stage with an available base test-tools image.

```bash
docker build --build-arg TEST_TOOLS_IMAGE=test-tools:v0.43.0-rc9 --target devel-test .
bash script/ci/stream_smoke.sh
```

The first command checks the ROS and Python MuJoCo versions and headless
startup. The second allocates a port and ROS domain, checks a live stream with
the reference client, and subscribes to both ROS topics. Set `STREAM_IMAGE`
to reuse a stream image. Use `python3 script/ci/stream_probe.py BASE_URL` to
check another server. The probe reads `MJ_WS_AUTH_KEY` from its environment.

## PR video checklist

1. Run `bash script/ci/record_demo.sh` locally with FFmpeg. The recorder tries
   `../mujoco_web_viewer` by default when it contains a Dockerfile. For browser
   recording, install Playwright with Chromium and Pillow. Set `VIEWER_SRC`
   or `VIEWER_IMAGE` to choose a different source or image.
2. The recorder uses native EGL when the default viewer is unavailable. Run
   `VIEWER_SRC= VIEWER_IMAGE= bash script/ci/record_demo.sh` to select the
   native renderer directly. Use an EGL-capable Mesa installation, or set
   `MUJOCO_GL=osmesa` when OSMesa is installed.
3. Review `.demo-artifacts/demo.mp4` and confirm the pendulum moves. The
   recorder also writes `.demo-artifacts/demo.gif`.
4. Include `./demo.mp4` in the PR body and attach the MP4 with
   `gh pr create --body-file BODY.md --attach .demo-artifacts/demo.mp4` or
   `gh pr edit PR_NUMBER --body-file BODY.md --attach .demo-artifacts/demo.mp4`.

The browser recorder starts the viewer on its own loopback port and checks
for visible canvas motion before recording ten seconds. Override
`VIEWER_DEMO_URL` for a custom launch URL using the literal placeholders
`{viewer_port}` and `{sim_port}`.
