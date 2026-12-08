# MuJoCo parity with Isaac

MuJoCo owns physics and the mjviz.v1 HTTP/WebSocket transport. The browser sidecar renders the streamed state.

| ID | Isaac capability | MuJoCo status and evidence |
| --- | --- | --- |
| 1.1 | Dockerfile stage tree | Present. `Dockerfile`, `test/test_container.py` |
| 1.2 | `devel` CMD | Present. `Dockerfile` devel stage |
| 1.3 | `gui` CMD | Present. `Dockerfile` gui stage and `test/test_container.py` |
| 1.4 | `headless` CMD | Present. `Dockerfile` headless stage and `script/ci/headless_smoke.sh` |
| 1.5 | `stream` CMD | Present. `Dockerfile` stream stage and `script/ci/stream_smoke.sh` |
| 1.6 | `devel-test` CMD and content | Present. `Dockerfile` devel-test stage and `script/ci/unit.sh` |
| 1.7 | run vs exec split ("run = infra, exec = workload") | Present. `doc/adr/0001-run-exec.md` and both runtime smoke jobs |
| 1.8 | Healthcheck | N/A. Idle runtime containers use `HEALTHCHECK NONE`. Stream workload readiness is `/healthz`. |
| 1.9 | Wrapper hooks (base #440), 7×pre/post | Present. `script/hooks/`, hook Bats specs and `script/ci/checkout_smoke.sh` |
| 1.10 | `just run scene <file> [--driver x.py]` | Present. `script/local/run/justfile.run` and `framework/mj_devkit/run_scene.py` |
| 2.1 | `config/host.yaml` (gitignored, per host) | Present. `config/host.yaml.example` |
| 2.2 | `host_yaml.sh` resolver library | Present. `script/host_yaml.sh` and `test/bats/smoke/host_yaml_spec.bats` |
| 2.3 | Host settings handed to the exec'd workload | Present. `script/hooks/post/run.sh` and `test/test_runtime.py` |
| 2.4 | No-driver quick-stream wrapper | Present. `script/mj-up stream` and `script/ci/stream_smoke.sh` |
| 2.5 | Bundled web viewer **[premise≠actual]** | Present. `doc/adr/0002-viewer-image.md` and `test/bats/smoke/post_run_hook_spec.bats` |
| 2.6 | `just docker run -t stream -d` starts sim and viewer; `just docker stop` stops both | Present. `script/ci/checkout_smoke.sh` |
| 2.7 | Stream UI picture (`livestream.ui: scene\|ui`) | N/A. The browser viewer owns its UI. |
| 2.8 | Physics engine selection | N/A. MuJoCo uses one engine and takes solver and integrator choices from MJCF. |
| 2.9 | Stream auth and limits | Present. `doc/PROTOCOL.md` and `test/test_stream.py` |
| 3.1 | Importable framework package on `PYTHONPATH` | Present. `framework/mj_devkit/`, `setup.toml`, and `test/test_devkit.py` |
| 3.2 | Driver base class lifecycle | Present. `framework/mj_devkit/driver.py` and `test/test_devkit.py` |
| 3.3 | Default driver | Present. `framework/mj_devkit/default_driver.py` and `script/ci/headless_smoke.sh` |
| 3.4 | `run_scene` entry point | Present. `framework/mj_devkit/run_scene.py` and `test/test_devkit.py` |
| 3.5 | Scene YAML declarative assembly | Present. `framework/mj_devkit/scene.py`, `test/test_scene.py`, and `doc/adr/0004-scene-staging.md` |
| 3.6 | Per-sensor YAML camera config **[premise≠actual]** | Present. `test/test_scene.py` rejects YAML sensors. `framework/mj_devkit/output.py` discovers MJCF sensors. |
| 3.7 | Output mode and Python output hub **[premise≠actual]** | Present. `framework/mj_devkit/output.py` and `test/test_output.py` |
| 3.8 | ROS output as a plugin | Present. `framework/mj_devkit/io.py`, `mjviz/ros.py` and `script/ci/ros_example.sh` |
| 3.9 | Extra engine args env var | N/A. The engine is loaded in process and has no launcher argv. |
| 3.10 | Livestream mode env | Present. `MJ_STREAM=1` in the stream stage enables the driver transport. See `Dockerfile` and visual smoke. |
| 3.11 | USD model introspection and joint drive | N/A. MJCF assets and the upstream conversion layer own joint physics and gains. |
| 3.12 | Model conversion (SW→URDF→USD, L1 pipeline, URDF/USD ingestion fidelity ADR-0020) | N/A. Asset conversion is maintained in the shared upstream layer. |
| 4.1 | Mounting local models | Present. `setup.mujoco_sample.toml` and `test/test_runtime.py` |
| 4.2 | Pre-run bind-source check (refuses missing sources so docker does not create them root-owned) | Present. `script/hooks/pre/run.sh` and `test/bats/smoke/model_mount_spec.bats` |
| 4.3 | Cache layout and `init_*_dirs.sh` | Present. `script/init_mujoco_dirs.sh` and model-mount Bats tests cover ROS logs. Engine caches are N/A because MuJoCo does not need persistent Kit caches. |
| 4.4 | Container user | Present. `Dockerfile` and `README.md#container-permissions` |
| 4.5 | Container permissions doc | Present. `README.md#container-permissions` and `test/test_docs.py` |
| 4.6 | One instance per checkout | Present. `script/checkout_identity.sh`, `test/bats/smoke/checkout_identity_spec.bats` and `script/ci/checkout_smoke.sh` |
| 4.7 | EULA, privacy, NVIDIA GPU caps, NVENC | N/A. The browser renders its own frames and MuJoCo requires no EULA, privacy opt-in or NVENC. |
| 4.8 | NVIDIA single-client WebRTC limit | N/A. mjviz.v1 supports multiple WebSocket clients with a latest-state queue per client. |
| 5.1 | `example/ros2` app templates | Present. `example/camera_bot.yaml`, `example/ros2/`, and `script/ci/ros_example.sh` |
| 5.2 | Standalone smoke drivers | Present. `script/ci/stream_probe.py` and `script/ci/ros_probe.py` |
| 6.1 | Bats smoke (build-time in devel-test) | Present. `test/bats/smoke/` runs in the devel-test build. |
| 6.2 | pytest toolkit in devel-test | Present. `Dockerfile` and `script/ci/unit.sh` |
| 6.3 | Unit tests of the framework (host, no GPU) | Present. `test/test_devkit.py`, `test/test_scene.py`, `test/test_output.py` and `test/pytest-baseline.txt` |
| 6.4 | Integration tests (engine boots) | Present. `script/ci/stream_smoke.sh`, `script/ci/ros_example.sh` and camera capture in `test/test_output.py` |
| 6.5 | Visual end-to-end | Present. `script/ci/stream_visual_e2e.sh` and the visual job in `.github/workflows/main.yaml` |
| 6.6 | CI jobs | Present. `.github/workflows/main.yaml` and `test/test_ci.py` |
| 6.7 | Headless smoke | Present. `script/ci/headless_smoke.sh` and the headless job in `.github/workflows/main.yaml` |
| 6.8 | Base version monitor | Present. `.github/workflows/base-version-monitor.yaml` |
| 7.1 | i18n READMEs (en, zh-TW, zh-CN, ja) | Present. `README.md`, `doc/README.*.md`, `example/`, `example/ros2/` and `test/test_docs.py` |
| 7.2 | TEST.md, CHANGELOG, arch overview, ADRs | Present. `doc/test/TEST.md`, `doc/changelog/CHANGELOG.md`, `doc/adr/` and `doc/PROTOCOL.md` describe the MuJoCo architecture. The Isaac-specific HTML overview is N/A. |
