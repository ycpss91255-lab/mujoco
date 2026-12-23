# Changelog

## Unreleased

## v0.1.0-rc2

- Pin the browser viewer to `ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc3@sha256:7ab6b1b863ecccc97e6f3695c753064ae93136b2c20997b7438e2b4f376e92ea` (#95, #97).

- Configure Dependabot to ignore all `mujoco` version changes (#92, #93). MuJoCo stays pinned to 3.12.0 (see #83).

- Run the forbidden names scan in strict mode on `push`, `merge_group`, and ordinary pull requests. Skip it only for Dependabot `pull_request` runs, which cannot read the organization secret (#94, #96). Track this temporary exception in ycpss91255-lab/.github#119.

- Breaking change for ROS users. ROS startup and examples moved to `mujoco_ros_io`. Use `MJ_IO_PLUGIN=mujoco_ros_io:setup`. The simulator rejects `MJ_ROS=1` (#89).

- Document the `mujoco_ros_io` rc2 warehouse example with measured camera, depth, and scan topic rates and a 60 fps simulation-time recording (#90, #91).

## v0.1.0-rc1

- Publish the tagged `stream` image to GHCR after CI verifies the commit is on main. GitHub release notes include the image digest for downstream builds.

- Add scoped local checks and an opt-in pre-push hook.

- Breaking change for ROS users. The `devel`, `gui`, `headless`, and `stream` stages now use `ubuntu:24.04` without ROS. Use `stream-ros-legacy` for `MJ_ROS=1` or `MJ_IO_PLUGIN=mjviz.ros:setup_ros`.

- Breaking change for Python drivers that relied on system site-packages. The ROS-free stages omit Pillow (`PIL`), SciPy, OpenCV (`cv2`), and Matplotlib. Install the packages your driver imports.

- Document MuJoCo distribution differences, workload shutdown, cache cleanup, physics decisions, and related repositories in all four README languages.

- Document host tool dependencies and hardware-accelerated WebGL for the 60 fps browser target.

- Accept `--target=stream` in the run wrapper and include the pinned viewer image in pull failures.
- Add the Apache-2.0 license and document all environment variables in the translated READMEs.
- Report viewer pull failures with the image reference and `MJ_VIEWER_IMAGE` override.
- Warn when `setup.local.toml` drops repository mounts.
- Document the smoke tests, test image, and scene environment variables.

- Stop the scene workload when Ctrl-C interrupts `just run scene`.
- Use `MJ_SCENE_STAGE` with a warning for the deprecated `MJ_SCENE_TARGET` alias.
- Discover native IMU channels and honor the portable `visible` spawn override.
- Scope viewer cleanup to its owning project and report Docker failures.
- Check native sensor frames and reject frozen physics in both CI gates.

- Add MuJoCo Python drivers, Scene YAML, callback output, and optional IO plugins.
- Add the camera bot with Python and C++ ROS 2 Jazzy applications.
- Require headless progress and browser canvas motion in CI.
- Document the runtime architecture, container permissions, and Isaac parity.

- Start runtime containers idle and launch MuJoCo with an explicit exec.
- Run the browser viewer as a project-scoped sidecar with per-host stream settings.
- Add checkout isolation, read-only asset mounts, ROS log persistence, and containerized unit tests.

- Add ROS 2 Jazzy MuJoCo 3.12.0 development, GUI, headless, and stream stages.
- Serve the mjviz.v1 model snapshot and live simulation state.
- Publish optional ROS clock and scalar joint state.
- Add a pendulum with a mesh, smoke probes, and PR demo recording.
