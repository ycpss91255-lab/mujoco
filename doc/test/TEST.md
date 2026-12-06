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

Run `bash script/ci/record_demo.sh` with FFmpeg and an EGL-capable Mesa
installation to record the native demo. Set `MUJOCO_GL=osmesa` to use
OSMesa when installed. For a browser demo, set `VIEWER_SRC` or
`VIEWER_IMAGE` and install Playwright with Chromium and Pillow. The image
should serve the viewer on container port 8080, configurable via
`VIEWER_CONTAINER_PORT`. Override `VIEWER_DEMO_URL` for a different viewer
launch URL using the literal placeholders `{viewer_port}` and `{sim_port}`.
The recorder checks for visible canvas motion before recording ten seconds.

The recorder writes MP4 and GIF outputs under `.demo-artifacts/`.
