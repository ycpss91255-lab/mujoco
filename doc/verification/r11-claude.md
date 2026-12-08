# R11 independent verification against the Isaac repos: MuJoCo sim

The reference for this check is the Isaac repos themselves (isaac, omniverse_web_viewer, isaac_physics_test), not the earlier parity spec. This file holds the part of the verdict about this repo plus the cross-repo summary. Evidence is in [`evidence/r11-claude/`](evidence/r11-claude/).

## Cross-repo summary (R11, Claude verifier)

Reference: `ycpss91255-lab/isaac` @ fd987abf, `omniverse_web_viewer` @ 364b39a, `isaac_physics_test` @ 30e8324.
Targets at the time of the check: gazebo @ a06b061, mujoco @ b5acbc6, gazebo_web_viewer @ 81ab61c, mujoco_web_viewer @ 5542927, gazebo_physics_test @ b0af414, mujoco_physics_test @ ec197b7.
Hosts: core.cyc-nuc-001 (Gazebo), core.cyc-nuc-002 (MuJoCo). PRESENT means I ran it on a NUC. CODE means the code exists but I only read it. False PASS is treated as worse than false FAIL.

| Area | gazebo | mujoco | Verdict |
|---|---|---|---|
| README default flow (`just docker run -t stream -d` with no override) | FAIL | FAIL | Both pin `<engine>_web_viewer:0.1.0`, which is not on GHCR. Only `0.1.0-rc1` exists. |
| README flow with `*_VIEWER_IMAGE=…:0.1.0-rc1` (run, up, browser motion, stop) | PARTIAL: run, up and stop pass. The pendulum renders, but its swing is only a few pixels in the default view. With a GPU browser: rAF 60 fps, ffprobe 60/1, mpdecimate 23 distinct fps. Software GL: 8–11 fps | PASS | MuJoCo with a GPU browser: WebSocket ~58 Hz, rAF 58 fps, 38 distinct fps by mpdecimate. Software GL gives 23 distinct fps. |
| Example scenes incl. warehouse_pushback in the browser | PARTIAL: warehouse_pushback loads (DiffDrive on /cmd_vel) but was not captured in the browser. camera_bot NOT RUN | renders, static | The MuJoCo push-back robot has no actuators. |
| Physics laws re-run (A-212, B-218, D1, planar, load) | PASS, bit-identical to the committed results | PASS, bit-identical | Recomputed from the raw series. B-218 brackets are 3.7–6.25 % below √(2μgL) and pass only on the 10 % tolerance. |
| Effect consistency with Isaac | B-218, load, D1 push: yes. A-212, D1 back-off, planar: partial. D1 lag at k=1e4: no | same | The planar item has no `/cmd_vel` input in either repo. |
| 60 fps real-time videos | #52 PASS. #45, #47, D1-viz and `record_demo.sh` FAIL | #51 PASS. #45 (2× slow motion, no label), #47 and `record_demo.sh` FAIL | |
| Process rules (sims #8+, viewers #6+, physics #11+) | 2 PRs with no issue; #11 video 7 distinct fps | 2 PRs with no issue; #11 video 3.6 distinct fps | Viewers: 3 PRs with no issue. gazebo_physics_test #53 is a roll-up from an unmerged preview. No added code comments anywhere. |

Ranked gaps across repos (fix first at the top)
1. **Publish viewer `v0.1.0` or pin `0.1.0-rc1` in both sims' `script/hooks/post/run.sh`.** Add a CI step that runs `docker manifest inspect` on the pinned tag. Also, MuJoCo leaves the stream container running when the viewer pull fails.
2. **Re-record the screen PRs that are not 60 fps** (gazebo #11, mujoco #11, viewer evidence PRs, physics #45 and #47 in both repos). Make `record_demo.sh` in both physics repos produce 60 fps and fail when ffprobe ≠ 60/1.
3. **The planar chassis does not match Isaac's capability.** Add a live ROS 2 `/cmd_vel` lane with a per-step velocity overwrite on a free body in contact with the ground.
4. **Collision approximation and fork insertion are missing in both engines** (`verify_decomp_pocket`, `verify_real_pallet_insertion`, `verify_pallet_entry_map`). This is the largest untested difference for MuJoCo, whose meshes are convex only.
5. **Give the MuJoCo warehouse_pushback robot actuators wired to `/cmd_vel`.** Isaac's OpenBase is holonomic; Gazebo's robot is diff-drive.
6. **The C-221 artic variant is never run.**
7. **Frame has no `physics_step` or `stamp_estimated`.**
8. **The viewer release is not gated on a real-producer picture.** mujoco_web_viewer's e2e uses a mock server.
9. **Isaac CI and hygiene items are missing:**
   - `script/test`, the pre-push hook and scope groups
   - GUI runtime test
   - upstream tracking bot
   - release-tree check
   - UID matrix
   - linters
   - CONTRIBUTING and the PR template
10. **Docs:**
    - "Differences from official image" table
    - "Stopping a driver" section
    - cache table
    - physics ADRs and CONTEXT glossary
    - `curl` as a host prerequisite for the MuJoCo smoke scripts


## MuJoCo README flow as a new user (R11 step 2), host core.cyc-nuc-002

Fresh clone of `ycpss91255-lab/mujoco` at `b5acbc6` (main, merge of #13) in `~/verify-r11-claude/readme-mj`.
I followed the README literally. Browser checks used headed Chromium 1208 (Playwright 1.58.2) on Xvfb
1280x720, recorded with `ffmpeg -f x11grab -framerate 60`. The helper container was labelled
`owner=verify-r11-claude`. "Exact changed frames" counts consecutive decoded frames whose framemd5 differs.
Distinct fps uses ffmpeg `mpdecimate` with default thresholds. Evidence is in
`doc/verification/evidence/r11-claude/` (mujoco: `mj-readme-logs.txt`; viewer: `mj-*.png`, `mj-*.mp4`).

| # | Step | Command | Result | Evidence | Notes |
|---|---|---|---|---|---|
| 1 | Identity isolate | `./script/checkout_identity.sh isolate` | PASS | mj-readme-logs.txt | Wrote `setup.local.toml` with project `mujoco-readme-mj-e36f75e04453` |
| 2 | Build stream | `just docker build -t stream` | PASS | mj-readme-logs.txt | 9 m 19 s, rc 0 |
| 3 | Default flow, viewer pin unset | `just docker run -t stream -d` | **FAIL** | mj-readme-logs.txt | The pinned default `ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0` does not exist on GHCR (`not found`), so `run` exits 1. The README and the run hook both document `0.1.0` as the default. **The stream container is left running after the failed `run`** (observed `Up 1 second` after rc 1). I removed it with `just docker stop`. |
| 4 | Run with published rc1 viewer | `MJ_VIEWER_IMAGE=ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc1 just docker run -t stream -d` | PASS | mj-readme-logs.txt | Started the stream container and viewer `<user>-mujoco-readme-mj-…-mjv-…` from the rc1 image |
| 5 | Up | `just docker exec -t stream mj-up stream` | PASS | mj-readme-logs.txt | `/healthz` returned 200 `ok` on 9010. The viewer at `http://127.0.0.1:5174/` returned 200. |
| 6 | Browser shows motion (pendulum) | Chromium on `http://127.0.0.1:5174/` | PASS (with GPU) / PARTIAL (software GL) | mj-pendulum-gpu-tile.png, mj-pendulum-gpu.mp4, mj-pendulum-swiftshader-tile.png, mj-pendulum.mp4 | Status `scene-ready`, WebSocket `ws://127.0.0.1:9010/ws` at **57.3–58.3 frames/s**. **GPU (AMD, ANGLE-GL):** rAF 58.3 fps; 6 s clip has ffprobe `avg_frame_rate=60/1` with 360 frames; 341/359 frames changed exactly (56.8/s); mpdecimate 38.3 distinct fps. **SwiftShader:** rAF 26–28 fps, mpdecimate 22.8 distinct fps, so a GPU-less browser does not reach 60. Orbit and zoom by mouse work (mj-ui-before.png → mj-ui-after-orbit.png). |
| 7 | Scene: warehouse_pushback in the stream container | `MJ_SCENE_STAGE=stream just run scene example/warehouse_pushback.yaml` | PASS (renders) / no motion | mj-warehouse-a.png, mj-warehouse-start-*.png, mj-warehouse*.mp4 | Robot, push-back fixture and pallets render in the browser. WebSocket ran at 57.6 frames/s. After the pallets settle (under 2 s) the scene is static: 0.1–0.2 distinct fps. There is no driver motion, which matches the Isaac YAML, which also has no driver. SIGINT stopped the workload. |
| 8 | Scene: camera_bot in the stream container | `MJ_SCENE_STAGE=stream just run scene example/camera_bot.yaml` | PASS (renders) / static | mj-camerabot-a.png, mj-camerabot.mp4 | The bot and two markers render. The scene is static without a `cmd_vel` source. |
| 9 | Stop | `just docker stop` | PASS | mj-readme-logs.txt | It removed both the stream container and the viewer. Afterwards no `readme-mj`/`mjv` container or network was left, and 9010 and 5174 were closed. |
| 10 | Stream smoke | `bash script/ci/stream_smoke.sh` | **FAIL as documented** / PASS with a curl shim | mj-readme-logs.txt | It needs `curl` on the host, which the README prerequisites do not list. This NUC (Ubuntu 26.04) has no curl, so it failed with `curl: command not found` (rc 127). With a python `curl` shim on PATH (and `STREAM_IMAGE` set to the built image) it passed: `mjviz.v1 qpos changed over 0.258 sim seconds`, assets, auth, ROS probe, and the two-checkout isolation check. |
| 11 | Headless smoke | `bash script/ci/headless_smoke.sh --check-frozen` | PASS | mj-readme-logs.txt | Ctrl-C stopped `just run scene`. Sim time advanced. The frozen-physics negative control failed as it should. |
| 12 | Test stage | `just docker build -t test` | PARTIAL | mj-readme-logs.txt | rc 0, but base reports that all 6 verification steps were cached ("this build is not evidence that the checks pass"). The cache came from an earlier build on this NUC. |
| 13 | Unit | `just docker run -t test -- bash script/ci/unit.sh` | PASS | mj-readme-logs.txt | 49 passed (baseline file says 39) |

### Findings (ranked)
1. **Blocker for new users:** the default viewer pin `mujoco_web_viewer:0.1.0` is not published, so the documented `just docker run -t stream -d` fails out of the box. Fix: publish the `v0.1.0` release of mujoco_web_viewer, or pin `0.1.0-rc1` until it exists. Add a CI check that resolves the pinned tag with `docker manifest inspect`.
2. **Failure leaves state behind:** when the viewer pull fails, the post-run hook exits 1 but the stream container keeps running. Fix: on hook failure, remove the stream container (or stop the project) before exiting non-zero, or pull the viewer image before `compose up`.
3. **Undocumented host prerequisite:** `script/ci/stream_smoke.sh`, `checkout_smoke.sh`, `record_viewer.sh` and `stream_visual_e2e.sh` call host `curl`. Fix: list `curl` under prerequisites, or use `python3 -c urllib` the way other scripts already do.
4. **60 fps depends on a GPU in the browser:** the stream is about 58 Hz, but a software-GL browser renders 26–28 fps. Fix: state in the README that 60 fps needs hardware WebGL, or reduce per-frame cost.
5. **Viewer fidelity:** the MJCF checker floor texture (`builtin="checker"`) is drawn as a flat light-grey plane, not the dark checker that native MuJoCo shows. Fix: support builtin 2D textures in the WASM/three.js material path, or document the limitation.
6. Minor: every page load logs one `404 (Not Found)` resource error in the console (probably favicon).
7. Minor: the example scenes (warehouse_pushback, camera_bot) show no motion in the browser after the pallets settle. This matches the Isaac scene, which has no driver. The bundled pendulum is the only moving README example.


# Inventory: isaac -> gazebo, mujoco (static read)

Reference: `ycpss91255-lab/isaac` @ fd987abf. Targets: `gazebo` @ a06b061, `mujoco` @ b5acbc6.
I read the code and did not run it. **CODE** means the code exists but I have not demonstrated it.
PRESENT is assigned only by the NUC run sections. Other codes:

- **PARTIAL**: only part of the reference capability exists.
- **MISSING**: no counterpart.
- **N/A-acc / N/A-rej**: the target claims the item is not applicable. I accept or reject that reason.

## 1. Docker structure

| Item | isaac | gazebo | mujoco |
|---|---|---|---|
| Official base image | `nvcr.io/nvidia/isaac-sim` (Isaac Sim 6.2.0, image patch 1) | CODE `osrf/ros:jazzy-desktop-full` (+ digest LABEL) | CODE `osrf/ros:jazzy-desktop-full` |
| Org base layering | `.base` subtree base v0.43.0-rc9; build/release-worker@v0.43.0-rc9 | CODE same pin | CODE same pin |
| Stage tree | `base`(UID probe) -> `sys` -> `devel-base` -> `devel` -> {gui, headless, stream, devel-test}; optional builder/runtime commented | PARTIAL: same tree. There is no `base` UID-probe stage; the base-image account is not probed | PARTIAL: same as gazebo |
| Leaf stages idle (`CMD sleep infinity`) | yes | CODE | CODE |
| Stage marker env | `ISAAC_LIVESTREAM=0/0/2` on gui/headless/stream | MISSING: no stage env marker | CODE `MJ_STREAM=1` on stream only |
| `HEALTHCHECK NONE` | devel | CODE | CODE (per leaf) |
| gui-only X11 (`["stage:gui"] gui.mode=force`) | yes | CODE | CODE |
| devel-test GPU (`["stage:devel-test"] deploy.gpu_mode=force`) | yes | N/A-acc: CPU engine | N/A-acc: CPU engine (`gpu_mode=off` globally) |

## 2. Commands / just recipes

| Recipe | isaac | gazebo | mujoco |
|---|---|---|---|
| `base {completions,help,init,update,upgrade}` | yes | CODE identical | CODE identical |
| `docker {build,exec,help,prune,run,setup,setup-tui,start,stop}` | yes | CODE identical | CODE identical |
| `template new <name>` | yes | CODE | CODE |
| `run scene <usd> [--driver f.py]` | `script/local/run/justfile.run` | CODE `run scene +args` -> `script/exec_scene.sh` (`GZ_SCENE_STAGE`) | CODE `run scene model *args` -> `script/run_scene.sh` |
| `script/test --changed/--all` (local hosted checks, changed-group selection) | `script/test`, `script/ci/changed_groups.py` | **MISSING** | **MISSING** |
| `.githooks/pre-push` (runs `script/test --changed` in temp worktree) | yes | **MISSING** | **MISSING** |
| No-driver stream launcher | `runheadless-host-config.sh` | CODE `gz-up stream` | CODE `mj-up` |
| `checkout_identity.sh isolate/show/guard` | yes | CODE | CODE (`show` not documented) |
| `init_<x>_dirs.sh` | yes | CODE `init_gazebo_dirs.sh` | CODE `init_mujoco_dirs.sh` |
| `install_plugins.py` (TOML -> tagged plugin sources at build) | `script/docker/install_plugins.py` | **MISSING** | **MISSING** |

## 3. Hooks (non-trivial bodies)

| Hook | isaac behaviour | gazebo | mujoco |
|---|---|---|---|
| pre/build, pre/stop | identity guard | CODE | CODE |
| pre/run | guard, setup.local.toml mount-coverage warning, init dirs, bind-source existence check (fails early) | CODE (all four) | CODE (all four; `check_bind_sources.py`) |
| post/run (stream -d) | copy host.yaml, resolve ip/ui/engine/ports, write env file into sim, pull + run pinned viewer, `OWV_IMAGE` override, `ISAAC_SKIP_STREAM_POST_RUN` | PARTIAL: all of these present (`GZ_VIEWER_IMAGE`, `GZ_SKIP_STREAM_POST_RUN`), but the **default pin `gazebo_web_viewer:0.1.0` is not on GHCR; only `0.1.0-rc1` exists**, so the default flow pull fails | PARTIAL: same; pin `mujoco_web_viewer:0.1.0` **not published** |
| post/stop | remove viewer by per-project name | CODE `viewer_lifecycle.sh viewer_remove` | CODE |

## 4. Config keys

| Key | isaac | gazebo | mujoco |
|---|---|---|---|
| `network.public_ip` | yes | CODE | CODE (example commented) |
| `physics_engine` (physx/newton) + `ISAAC_PHYSICS_ENGINE` | yes | CODE `physics_engine` / `GZ_PHYSICS_ENGINE` (dart, bullet-featherstone), boot-time verification | N/A-acc: single engine (solver and integrator are in MJCF) |
| `livestream.ui: scene\|ui` | yes | N/A-rej (partial): isaac `ui` streams the full app UI to the browser; Gazebo has a full GUI (`gui` stage) but cannot stream it. Accept as a documented limitation, not N/A | N/A-rej (same reason) |
| `livestream.ports.{signal,media,serve,api}` | yes | CODE `stream.ports.{ws,serve}` | CODE `stream.ports.{ws,serve}` |
| auth key / rate | n/a in isaac | CODE extra (`auth_key`, `publication_hz`, `GZ_WS_MAX_CONNECTIONS`) | CODE extra (`auth_key`, `rate_hz`) |
| setup.toml `[deploy] gpu_*` | all caps | CODE graphics caps | CODE `gpu_mode=off` |
| `[resources] shm_size` | 16g | CODE "" | CODE "" |
| `setup.<x>_sample.toml` (sim_asset ro mount + MODEL_PATH) | yes | CODE | CODE |
| `[logging]` | base default | CODE extra | CODE extra |
| `ACCEPT_EULA/PRIVACY_CONSENT` | yes | N/A-acc | N/A-acc |

## 5. Framework API (isaac_devkit)

| API | isaac | gazebo (`gz_devkit`) | mujoco (`mj_devkit`) |
|---|---|---|---|
| Driver base class, lifecycle `setup/main/shutdown`, signal handling | `IsaacDriver` | CODE `GzDriver` | CODE `MjDriver` (async main) |
| Default driver | `DefaultSceneDriver` | CODE `DefaultWorldDriver` | CODE `default_driver.py` |
| `run_scene` loads one driver subclass from file | yes | CODE | CODE |
| IO plugin `module:function` before play | `ISAAC_IO_PLUGIN(stage, robot_prim, config)` | CODE `GZ_IO_PLUGIN(world, model, config)` returns cleanup | CODE `MJ_IO_PLUGIN(model, data, config)` |
| Extra engine args | `ISAAC_KIT_EXTRA_ARGS` | CODE `GZ_SIM_EXTRA_ARGS` | N/A-acc (in-process engine; no argv) |
| Scene YAML: robot/objects/environment, count/spacing/mobility, rpy deg, `package://`, MODEL_PATH, reject `sensors` | yes | CODE | CODE |
| Scene `variant` (USD variant sets) | yes | N/A-acc: SDF/MJCF have no variant sets. Replaced by `spawn_overrides.visible` | N/A-acc (same) |
| Python output hub: kinds rgb/depth/joint_state/imu/lidar_3d/lidar_2d, register/unregister/step | yes | CODE (all six kinds) | CODE (all six kinds) |
| Frame metadata `physics_step`, `stamp_estimated`; sensor sample-time lag correction (TEST.md #607) | yes | **PARTIAL**: `Frame(name,kind,stamp,data)` only | **PARTIAL** (same) |
| Output mode ROS or python (ADR-0025) | yes | CODE `GZ_OUTPUT_MODE` | CODE `MJ_OUTPUT_MODE` |
| Sensor auto-discovery (`sensor_dispatch.classify_sensors`) | yes | CODE `sensors.discover` | CODE (MJCF sensors in `output.py`) |
| Physics-engine verify at boot | `verify_active_physics_engine` | CODE (gz-up + driver) | N/A-acc |
| `usd_model` prim summary + `apply_joint_drive` (deg->rad gains) | yes | N/A-acc: SDF carries gains (A-189 covers conversion law in physics repo) | N/A-acc |
| ROS 2 example packages (py + cpp) | moved out to isaac_ros_io | CODE `example/ros2` (extra) | CODE `example/ros2` (extra) |

## 6. Docs

| Doc | isaac | gazebo | mujoco |
|---|---|---|---|
| README + zh-TW/zh-CN/ja | yes | CODE | CODE |
| "Differences from the official image" table | yes | **MISSING** | **MISSING** |
| Quick start / stage table | yes | CODE | CODE |
| Stopping a driver script (pid file, pkill -INT) | yes | **MISSING** | PARTIAL (1 line) |
| One image/project per checkout + cleanup recipe | yes | PARTIAL (one paragraph, no cleanup recipe) | PARTIAL |
| Multi-instance via multi_run | yes | CODE | CODE |
| Cache layout table | yes | **MISSING** (mounts exist in setup.toml; no table) | N/A-acc (no engine caches) |
| Container user / permissions / EULA | yes | CODE permissions; user only in PARITY.md | CODE permissions |
| Smoke tests, scope groups (`pytest -m <group>`, bats file_tags) | yes | **MISSING** scope groups | **MISSING** |
| Python testing toolkit (devel-test) | yes | CODE | CODE "Testing toolkit" |
| Promoting a release candidate (rc tree == final tree) | yes | **MISSING** (no release tag exists; repo untagged) | **MISSING** |
| CONTRIBUTING.md, `.github/pull_request_template.md` (GUI screenshot rule), `dependabot.yml`, `actionlint.yaml` | yes | **MISSING** | **MISSING** |
| `doc/workflow-naming.md` + lint | yes | **MISSING** | **MISSING** |
| Architecture overview | `doc/arch/overview.html` | CODE `doc/ARCHITECTURE.md` | PARTIAL (`PROTOCOL.md` only) |
| ADRs | 21 (src/doc/adr 0005-0026) | 3 | 4 |
| TEST.md per-spec counts | yes | CODE (shorter) | CODE (shorter) |
| CHANGELOG | yes | CODE | CODE |
| example/README (+i18n) | yes | PARTIAL (`example/ros2/README*` only) | CODE |

## 7. CI / gates

| Job/gate | isaac | gazebo | mujoco |
|---|---|---|---|
| build-worker / release-worker @ base v0.43.0-rc9 | yes | CODE | CODE |
| required rollup (`gate`) | yes | CODE `ci-rollup` | CODE `ci-rollup` |
| changed-scope selection (`changes`, `scope_groups.py`) | yes | **MISSING** (all jobs every PR) | **MISSING** |
| headless smoke | yes | CODE | CODE |
| stream smoke | yes | CODE | CODE |
| stream visual e2e (browser sees advancing frames) | yes | CODE | CODE |
| GUI runtime test (Xvfb, menu action creates prim) | `gui-runtime` | **MISSING** (gui stage only statically tested) | **MISSING** |
| Upstream engine test buckets (official startup/python/native tests) | 5 jobs | **MISSING** (gz-sim's own examples or tests are never run) | **MISSING** |
| Upstream version tracking bot | `bot-isaac-sim-version.yaml` + `track_isaac_sim.py` | **MISSING** (no Harmonic or vendor bump monitor) | **MISSING** (mujoco-vendor 3.12.0) |
| base version monitor | yes | CODE | CODE |
| commit attribution check | yes | CODE | CODE |
| forbidden names / stale naming / framework purity / no recursive chown / workflow-name lint | 5 scripts | **MISSING** | **MISSING** |
| UID matrix (build and run under non-1000 UID) | `uid_matrix.sh` | **MISSING** | **MISSING** |
| RC/final tree identity (`check_release_tree.sh`) | yes | **MISSING** | **MISSING** |
| ROS example job | n/a | CODE extra | CODE (in headless) |
| Test depth | ~300 bats + 89 unit modules + 40 integration | thin: 25 bats + ~28 pytest functions | thin: 20 bats + ~52 pytest functions |

## Ranked gaps (sim)

1. **The default viewer pin cannot be pulled.** `script/hooks/post/run.sh` in both sims pins `ghcr.io/ycpss91255-lab/<engine>_web_viewer:0.1.0`, but GHCR has only `0.1.0-rc1`. The viewer repos have only tag `v0.1.0-rc1`. So the README default `just docker run -t stream -d` fails without a `*_VIEWER_IMAGE` override.
   Fix: cut viewer `v0.1.0`, or pin `0.1.0-rc1` until it exists. Add a CI step that runs `docker manifest inspect` on the pinned tag.
2. **Frame timing metadata is missing.** Isaac `Frame` has `physics_step` and `stamp_estimated` (sample-time correctness, isaac#607); neither target has them.
   Fix: add both fields to `gz_devkit` and `mj_devkit` `Frame` and fill them from the sim iteration.
3. **The local test entry points are missing.** Neither target has `script/test --changed/--all`, `.githooks/pre-push` or scope groups.
   Fix: port `script/test` and `changed_groups.py`, mark tests with groups, and add a `changes` job to CI.
4. **No GUI runtime test.** Fix: an Xvfb job that starts `gz-up gui` / `mj-up` with GUI and asserts that a window frame renders.
5. **No upstream tracking or upstream test runs.** Fix: a scheduled bot that compares `osrf/ros:jazzy-desktop-full` digest, gz-harmonic and mujoco-vendor versions. Optionally run upstream examples (e.g. `gz sim shapes.sdf` headless, the mujoco python tests) in CI.
6. **Release discipline is missing.** Fix: no tags, no `check_release_tree`, no RC promotion doc. Port `check_release_tree.sh` and add the README section.
7. **Repo hygiene CI is missing.** Fix: port check_forbidden_names, stale naming, workflow-name lint, recursive-chown check, uid_matrix, `pull_request_template.md`, CONTRIBUTING.md and dependabot.
8. **Docs gaps.** Fix: add a "Differences from official image" table, a "Stopping a driver script" section, a cache layout table (gazebo) and a cleanup recipe for isolated checkouts.
9. **`livestream.ui=ui` has no equivalent.** Fix: document it as a limitation rather than N/A, or offer gz GUI over noVNC in the stream stage.
10. **Docker `base` UID-probe stage is missing.** Fix: add it, or justify it, since osrf/ros has a root default user.


## Process rules on recent PRs (step 4)

Range: sims #8 onward, viewers #6 onward, physics #11 onward (all states). Sources: `gh pr list --json closingIssuesReferences,body`, `gh api pulls/N/commits`, `gh pr diff` filtered for added comment lines in code files (md/json/yaml/sdf/xml/evidence excluded, shebang/SPDX excluded). Videos downloaded from the PR bodies and checked on core.cyc-nuc-001 with `ffprobe` (`avg_frame_rate`) and `ffmpeg -vf mpdecimate` (default thresholds).

| Repo | PR | Linked issue | Commits | Added code comments | Video on PR | 60 fps proof | Tables + charts | Verdict |
|---|---|---|---:|---:|---|---|---|---|
| gazebo | #8 archive verification | none | 1 | 0 | n/a (docs) | n/a | n/a | FAIL: no issue |
| gazebo | #9 verify viewer RC1 | none | 2 | 0 | yes | none | n/a | FAIL: no issue |
| gazebo | #11 warehouse push-back | #10 | 2 | 0 | yes | **no**: measured 25/1, 84 distinct frames in 12.0 s = **7.0 distinct fps** | n/a | FAIL: video not 60 fps |
| gazebo | #13 viewer fps probe | #12 | 6 | 0 | yes | 60/1, 502 distinct / 10 s = 50.2 fps (PR reports the same) | yes | PASS |
| mujoco | #8 archive verification | none | 1 | 0 | n/a (docs) | n/a | n/a | FAIL: no issue |
| mujoco | #9 verify viewer RC1 | none | 2 | 0 | yes | none | n/a | FAIL: no issue |
| mujoco | #11 warehouse push-back | #10 | 4 | 0 | yes | **no**: measured 24/1, 46 distinct frames in 12.75 s = **3.6 distinct fps** | n/a | FAIL: video not 60 fps |
| mujoco | #13 viewer fps probe | #12 | 6 | 0 | yes (2 clips) | 60/1; 46.6 distinct fps default (clip 1), lossless clip 3.1 default / 57.2 zero-threshold (explained in PR) | yes | PASS |
| gazebo_web_viewer | #6 license | none | 1 | 0 | n/a (license) | n/a | n/a | FAIL: no issue |
| gazebo_web_viewer | #7 verification evidence | none | 1 | 0 | yes | **no**: 24/1, 36 distinct / 9.96 s = 3.6 fps | n/a | FAIL: no issue, video not 60 fps |
| mujoco_web_viewer | #6 verification archive | none | 1 | 0 | yes | **no**: 24/1, 61 distinct / 9.96 s = 6.1 fps | n/a | FAIL: no issue, video not 60 fps |
| gazebo_physics_test | #11..#43 (17 per-item doc PRs) | each one | 1-2 | 0 | yes (pre-R10 clips) | none in body | table + charts yes | PARTIAL: clips predate the 60 fps rule, superseded by #52 |
| gazebo_physics_test | #45 load precision | #44 | 4 | 0 | yes | none in body | yes | PARTIAL: no fps proof |
| gazebo_physics_test | #47 planar chassis | #46 | 4 | 0 | yes | none in body | yes | PARTIAL: no fps proof |
| gazebo_physics_test | #49 A-212 live viewer | #48 | 2 | 0 | yes (12 s) | none in body | chart yes | PARTIAL: no fps proof |
| gazebo_physics_test | #52 60 fps law clips | #51 | 7 | 0 | yes | yes | yes | PASS |
| gazebo_physics_test | #53 "sync COMMISON roll-up" | #50 | 1 | 0 | none | none | **no table/chart in body** | FAIL: roll-up rewrite (+1167/-1203) outside a milestone PR, body says the comparison was synced from an unmerged MuJoCo merge preview ("final comparison pending"), typo in title |
| mujoco_physics_test | #11..#43 (17 per-item doc PRs) | each one | 1-2 | 0 | yes (pre-R10 clips) | none in body | yes | PARTIAL: superseded by #51 |
| mujoco_physics_test | #45 load precision | #44 | 5 | 0 | yes | none in body | yes | PARTIAL: no fps proof |
| mujoco_physics_test | #47 planar chassis | #46 | 5 | 0 | yes | none in body | yes | PARTIAL: no fps proof |
| mujoco_physics_test | #49 A-212 stream | #48 | 2 | 0 | yes | none in body | yes | PARTIAL: no fps proof |
| mujoco_physics_test | #51 60 fps law clips | #50 | 5 | 0 | yes | yes | yes | PASS |

Findings
- No PR in range added code comments; commits are small, test-first (`test:` then `feat:`/`fix:`), with TDD logs in the bodies.
- 7 PRs have no linked issue (gazebo #8 #9, mujoco #8 #9, gazebo_web_viewer #6 #7, mujoco_web_viewer #6).
- The screen-related warehouse push-back PRs (gazebo #11, mujoco #11) and the viewer evidence PRs carry 24-25 fps clips with 3.6-7 distinct frames/s. They break the 60 fps real-time rule and should be re-recorded with the #13 probe method.
- gazebo_physics_test #53 is a 1-commit roll-up rewrite of the comparison, copied from an unmerged MuJoCo merge preview, with no table or chart in the body: it violates "only milestone PRs aggregate" and "physics PRs carry tables + charts".


## Evidence

![mj-camerabot-a.png](evidence/r11-claude/mj-camerabot-a.png)

![mj-camerabot-b.png](evidence/r11-claude/mj-camerabot-b.png)

![mj-pendulum-a.png](evidence/r11-claude/mj-pendulum-a.png)

![mj-pendulum-b.png](evidence/r11-claude/mj-pendulum-b.png)

![mj-pendulum-gpu-a.png](evidence/r11-claude/mj-pendulum-gpu-a.png)

![mj-pendulum-gpu-b.png](evidence/r11-claude/mj-pendulum-gpu-b.png)

![mj-pendulum-gpu-tile.png](evidence/r11-claude/mj-pendulum-gpu-tile.png)

![mj-pendulum-swiftshader-tile.png](evidence/r11-claude/mj-pendulum-swiftshader-tile.png)

![mj-ui-after-orbit.png](evidence/r11-claude/mj-ui-after-orbit.png)

![mj-ui-before.png](evidence/r11-claude/mj-ui-before.png)

![mj-warehouse-a.png](evidence/r11-claude/mj-warehouse-a.png)

![mj-warehouse-b.png](evidence/r11-claude/mj-warehouse-b.png)

![mj-warehouse-start-a.png](evidence/r11-claude/mj-warehouse-start-a.png)

![mj-warehouse-start-b.png](evidence/r11-claude/mj-warehouse-start-b.png)

Other files: [`mj-camerabot.log`](evidence/r11-claude/mj-camerabot.log), [`mj-camerabot.mp4`](evidence/r11-claude/mj-camerabot.mp4), [`mj-pendulum-gpu.log`](evidence/r11-claude/mj-pendulum-gpu.log), [`mj-pendulum-gpu.mp4`](evidence/r11-claude/mj-pendulum-gpu.mp4), [`mj-pendulum.log`](evidence/r11-claude/mj-pendulum.log), [`mj-pendulum.mp4`](evidence/r11-claude/mj-pendulum.mp4), [`mj-readme-logs.txt`](evidence/r11-claude/mj-readme-logs.txt), [`mj-warehouse-start.log`](evidence/r11-claude/mj-warehouse-start.log), [`mj-warehouse-start.mp4`](evidence/r11-claude/mj-warehouse-start.mp4), [`mj-warehouse.log`](evidence/r11-claude/mj-warehouse.log), [`mj-warehouse.mp4`](evidence/r11-claude/mj-warehouse.mp4)
