# Changelog

## Unreleased

## v0.1.0-rc1

- Publish the tagged `stream` image to GHCR after CI verifies the commit is on main. GitHub release notes include the image digest for downstream builds.

- Add scoped local checks and an opt-in pre-push hook.

- Breaking change for ROS users. The `devel`, `gui`, `headless`, and `stream` stages now use `ubuntu:24.04` without ROS. Use the mujoco_ros_io layer with `MJ_IO_PLUGIN=mujoco_ros_io:setup`. The simulator rejects `MJ_ROS=1`.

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
