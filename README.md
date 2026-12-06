# MuJoCo

[繁體中文](doc/README.zh-TW.md) · [简体中文](doc/README.zh-CN.md) · [日本語](doc/README.ja.md)

MuJoCo 3.12.0 development container on ROS 2 Jazzy. The stream stage steps physics and publishes model assets and state through one HTTP/WebSocket port. The browser sidecar loads the same MJCF in WASM and draws the received state.

## Run

Use the repository's base wrappers to configure, build, and start a stage.

```bash
just docker setup apply
just docker build
just docker run -t stream
```

| Stage | Workload |
| --- | --- |
| devel | Interactive Jazzy development shell |
| gui | Native MuJoCo simulate with X11 |
| headless | Real-time physics loop |
| stream | Physics, HTTP manifest and assets, and WebSocket state |

The default scene is the bundled pendulum. Place converted MJCF models under
`models/`, with their dependencies inside the entry file's directory. Set
`MJ_MODEL` to an absolute path in the container or a relative path from the
working directory or `models/`. Use `mj-up stream`, `mj-up gui`, or
`mj-up headless` directly inside the development container.

## Stream configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `MJ_MODEL` | Bundled pendulum | MJCF entry file |
| `MJ_WS_PORT` | `9010` | HTTP and WebSocket port |
| `MJ_WS_RATE_HZ` | `60` | Maximum per-client frame rate, integer 1–1000 |
| `MJ_WS_AUTH_KEY` | Empty | Optional WebSocket first-message key |
| `MJ_ROS` | `0` | Set to `1` for ROS `/clock` and `/joint_states` |

The wrapper uses host networking. Connect the viewer to
`ws://SIM_HOST:9010/ws`. The model manifest is at `/model/manifest.json`
and readiness is at `/healthz`. Provide environment overrides to the
container through local setup or Docker's environment options.

See the [protocol](doc/PROTOCOL.md), [test guide](doc/test/TEST.md),
[changelog](doc/changelog/CHANGELOG.md), and [organization setup](doc/ORG_SETUP.md).

## PR checklist

Record the result locally with `bash script/ci/record_demo.sh`. Attach the MP4 to the pull request with `gh pr create --attach .demo-artifacts/demo.mp4` when opening it or `gh pr edit --attach .demo-artifacts/demo.mp4` when updating it. Include `./demo.mp4` in the PR body. See the [recording instructions](doc/test/TEST.md).
