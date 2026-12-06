"""Assert that the MuJoCo ROS clock and pendulum joint state both advance."""

import time

import rclpy
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import JointState

rclpy.init()
try:
    node = rclpy.create_node("mujoco_smoke")
    try:
        ticks, positions = [], []

        def clock(message):
            ticks.append(message.clock.sec * 10**9 + message.clock.nanosec)

        def joints(message):
            if "swing" in message.name:
                positions.append(message.position[message.name.index("swing")])

        node.create_subscription(Clock, "/clock", clock, 10)
        node.create_subscription(JointState, "/joint_states", joints, 10)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.25)
            if (len(ticks) >= 2 and ticks[-1] > ticks[0] and positions
                    and max(positions) - min(positions) > .001):
                print("/clock advanced and /joint_states reported a moving swing joint")
                break
        else:
            raise AssertionError("expected advancing /clock and moving /joint_states")
    finally:
        node.destroy_node()
finally:
    rclpy.shutdown()
