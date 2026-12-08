"""Optional ROS 2 publication from the simulation state."""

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
        import rclpy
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


def setup_ros(model, data, config):
    return RosPublisher()
