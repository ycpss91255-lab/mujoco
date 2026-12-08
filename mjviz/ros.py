"""Optional ROS 2 publication from the simulation state."""

import math

import mujoco


def joint_state(model, data, *, efforts=False):
    names, positions, velocities, forces = [], [], [], []
    for index, kind in enumerate(model.jnt_type):
        if kind in (int(mujoco.mjtJoint.mjJNT_HINGE), int(mujoco.mjtJoint.mjJNT_SLIDE)):
            names.append(model.joint(index).name or f"joint_{index}")
            positions.append(float(data.qpos[model.jnt_qposadr[index]]))
            velocities.append(float(data.qvel[model.jnt_dofadr[index]]))
            forces.append(float(data.qfrc_actuator[model.jnt_dofadr[index]]))
    if efforts:
        return names, positions, velocities, forces
    return names, positions, velocities


class RosPublisher:
    def __init__(self):
        try:
            import rclpy
        except ImportError as exc:
            raise ImportError(
                "The bundled MuJoCo ROS I/O plugin needs rclpy. "
                "Build and run the stream-ros-legacy stage until #43 moves ROS I/O out of the simulator."
            ) from exc
        from rosgraph_msgs.msg import Clock
        from sensor_msgs.msg import JointState

        self.rclpy = rclpy
        self.clock_type = Clock
        self.joints_type = JointState
        self.context = rclpy.Context()
        rclpy.init(args=[], context=self.context)
        self.node = rclpy.create_node("mujoco_stream", context=self.context)
        self.clock = self.node.create_publisher(Clock, "/clock", 10)
        self.joints = self.node.create_publisher(JointState, "/joint_states", 10)

    def publish(self, model, data):
        clock = self.clock_type()
        clock.clock.sec, clock.clock.nanosec = divmod(round(data.time * 1e9), 10**9)
        self.clock.publish(clock)
        joints = self.joints_type()
        joints.header.stamp = clock.clock
        joints.name, joints.position, joints.velocity = joint_state(model, data)
        self.joints.publish(joints)

    def close(self):
        self.node.destroy_node()
        self.rclpy.try_shutdown(context=self.context)


def wheel_targets(linear, angular, half_track=.12):
    return ((linear - half_track * angular) / .08, (linear + half_track * angular) / .08)


class CameraBotPublisher(RosPublisher):
    def __init__(self):
        from geometry_msgs.msg import Twist
        from rclpy.executors import SingleThreadedExecutor
        from sensor_msgs.msg import Image

        super().__init__()
        self.image_type = Image
        self.camera = self.node.create_publisher(Image, "/camera_bot/camera/color/image_raw", 10)
        self.node.create_subscription(Twist, "/cmd_vel", self._receive, 10)
        self.executor = SingleThreadedExecutor(context=self.context)
        self.executor.add_node(self.node)
        self.readers = None
        self.command = (0., 0.)
        self.stamp = -math.inf
        self.now = 0.
        self.next_image = 0.
        self.half_track = .12

    def _receive(self, message):
        linear, angular = message.linear.x, message.angular.z
        if math.isfinite(linear) and math.isfinite(angular):
            self.command = wheel_targets(linear, angular, self.half_track)
            self.stamp = self.now

    def publish(self, model, data):
        from mj_devkit.output import SensorReaders

        super().publish(model, data)
        names = camera_bot_names(model)
        if names is None:
            return
        left, right, camera = names
        if self.readers is None or self.readers.model is not model:
            if self.readers is not None:
                self.readers.close()
            self.readers = SensorReaders(model, data)
            self.next_image = 0.
            self.stamp = -math.inf
            try:
                self.half_track = abs(float(model.body(left.removesuffix("_drive")).pos[1]))
            except KeyError:
                self.half_track = .12
        self.now = data.time
        self.executor.spin_once(timeout_sec=0)
        targets = self.command if self.now - self.stamp < .5 else (0., 0.)
        for name, speed in zip((left, right), targets):
            actuator = model.actuator(name)
            low, high = actuator.ctrlrange
            data.ctrl[actuator.id] = min(high, max(low, speed))
        if self.now < self.next_image or not self.camera.get_subscription_count():
            return
        self.next_image = self.now + .1
        pixels = self.readers.camera(camera, "rgb")
        message = self.image_type()
        message.header.frame_id = "camera"
        message.header.stamp.sec, message.header.stamp.nanosec = divmod(round(self.now * 1e9), 10**9)
        message.height, message.width = pixels.shape[:2]
        message.encoding = "rgb8"
        message.step = message.width * 3
        message.data = pixels.tobytes()
        self.camera.publish(message)

    def close(self):
        if self.readers is not None:
            self.readers.close()
        self.executor.shutdown()
        super().close()


def camera_bot_names(model):
    for prefix in ("robot_", ""):
        left, right, camera = (prefix + name for name in
                               ("left_wheel_drive", "right_wheel_drive", "camera"))
        try:
            model.actuator(left)
            model.actuator(right)
            model.camera(camera)
        except KeyError:
            continue
        return left, right, camera
    return None


def setup_ros(model, data, config):
    if camera_bot_names(model) is not None:
        return CameraBotPublisher()
    return RosPublisher()
