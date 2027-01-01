# Python output with optional ROS IO

Accepted. `MJ_OUTPUT_MODE` accepts `python`. Sensor readers and callbacks
run in the simulator, and rendering is deferred until a subscriber requests
a camera frame. `MJ_IO_PLUGIN=module:function` initializes optional IO
after model loading and before the workload starts. The external mujoco_ros_io layer
provides `MJ_IO_PLUGIN=mujoco_ros_io:setup` for ROS 2 Jazzy.
`MJ_ROS=1` fails at startup.

## OutputHub

Register a callback with `hub.register(callback, kinds=None)` and remove it
with `hub.unregister(callback)`. Each source is a `(name, kind, reader)`
tuple, sampled only when subscribed. `hub.emit(stamp, sources, physics_step=...)`
accepts an untimed payload, a `Reading(data, stamp, physics_step, stamp_estimated)`,
or `None` from a reader. Untimed payloads use the supplied simulation time in
seconds and completed physics step, with `stamp_estimated=True`. Subscribers
receive `Frame(name, kind, stamp, data, physics_step, stamp_estimated)`.
The driver uses synchronized native reads after a completed step.

| Kind | Payload |
| --- | --- |
| `rgb` | Contiguous `uint8` RGB array in `(height, width, 3)` order |
| `depth` | Contiguous `float32` image-plane depth in meters, with infinity for background |
| `joint_state` | Lists `names`, `positions`, `velocities`, `efforts` for scalar joints. Hinge units are rad, rad/s and N·m. Slide units are m, m/s and N. |
| `imu` | Lists `lin_acc` (m/s²) and `ang_vel` (rad/s). [`orientation`](../../README.md#python-output) is a list `(w, x, y, z)` or `None` if the site has no `framequat`. |
| `lidar_2d` | Paired `float32` arrays `ranges` in meters and `angles` in radians in the rangefinder body's frame, with `-1` for no hit |
| `lidar_3d` | Contiguous `float32` XYZ hit points in meters in the rangefinder body's frame |

## Plugin interface

`hook(model, data, config)` runs once per model load before stepping.
It receives the live `mujoco.MjModel`, `mujoco.MjData` and resolved
`mjviz.Config` (`entry`, `port`, `rate`, `key`, `ros`, and optional
`chassis`). The hook can return `None` or an object with any of the methods
below. The simulator builds and owns the OutputHub. It registers the
plugin's cleanup before calling `register_output`.

Headless steps the hub after each completed physics step, using the
completed step count and simulation time. Stream samples at the configured
output cadence. On a successful model reload, the simulator closes the old
plugin, then the old hub, and builds their replacements from the new model
and data. Shutdown uses the same cleanup order.

The sensor registration contract is implemented in
[mujoco_ros_io PR #6](https://github.com/ycpss91255-lab/mujoco_ros_io/pull/6).

| Method | When called | Contract |
| --- | --- | --- |
| `register_output(hub)` | After the hook returns, when there is an active hub | Register sensor callbacks with the simulator-owned hub. |
| `get_joint_commands()` | Immediately before each physics step | Return a mapping of compiled joint names to mappings with `position`, `velocity`, and/or `effort` in the joint units above. Return `None` or an empty mapping if there is no update. |
| `get_cmd_vel()` | After joint commands, before each physics step when a chassis is configured | Return `(linear_x, angular_z)` in m/s and rad/s or `None`. A wheel target from this method takes precedence over a joint velocity target for the same wheel drive. |
| `publish_step(model, data)` | After MuJoCo advances and the step counter increments, including each stream catch-up step | Publish the completed state once per physics step in stream and headless modes. Exceptions propagate to the caller. |
| `publish(model, data)` | After sensor callbacks, once per stream frame or per standalone headless step | Publish at the output cadence. If both methods are present, `publish_step` runs first. |
| `close()` | On shutdown or stream reload | Unregister sensor callbacks and release plugin resources. |

The simulator routes the matching command field to each supported
stateless fixed-gain scalar joint actuator and clips limited controls
to their configured ranges. It keeps the previous control for absent
or non-finite targets. Plugins own command freshness and can explicitly
return zero targets.

For differential drive, declare `robot.chassis` in Scene YAML with
`left_actuator` and `right_actuator` using the original MJCF actuator names.
Both must be hinge velocity drives. Set positive `wheel_radius` and
`track_width` (wheel-center separation) in meters. The plugin receives the
compiled actuator names and geometry in `config.chassis`. See
[`example/camera_bot.yaml`](../../example/camera_bot.yaml).
