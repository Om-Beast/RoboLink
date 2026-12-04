import os
import signal
import subprocess
import time

import pytest
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from robolink_interfaces.action import Navigate
from robolink_interfaces.msg import MoveCommand, RobotState
from robolink_interfaces.srv import Safety
from std_msgs.msg import Empty


@pytest.mark.parametrize("reliable", ["true", "false"])
def test_actual_dds_control_and_navigation(reliable):
    process = subprocess.Popen(
        [
            "ros2",
            "run",
            "robolink_controller",
            "controller",
            "--ros-args",
            "-p",
            f"reliable:={reliable}",
        ],
        start_new_session=True,
    )
    rclpy.init()
    node = Node("robolink_integration")
    states = []
    subscription = node.create_subscription(
        RobotState, "state", states.append, qos_profile_sensor_data
    )
    heartbeat = node.create_publisher(Empty, "heartbeat", 10)
    commands = node.create_publisher(MoveCommand, "commands", 10)
    safety = node.create_client(Safety, "safety")
    navigation = ActionClient(node, Navigate, "navigate")

    def until(predicate, timeout=8, beats=True):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if beats:
                heartbeat.publish(Empty())
            rclpy.spin_once(node, timeout_sec=0.05)
            if predicate():
                return
        raise AssertionError("ROS condition timed out")

    try:
        until(lambda: bool(states))
        until(lambda: safety.service_is_ready() and navigation.server_is_ready())
        # Startup correctly fails closed if a heartbeat has not yet arrived.
        # DDS discovery and different topics have no cross-topic ordering guarantee.
        until(lambda: heartbeat.get_subscription_count() > 0)
        end = time.monotonic() + 5
        while True:
            reset = safety.call_async(Safety.Request(action="reset"))
            until(reset.done)
            if reset.result().accepted:
                break
            assert time.monotonic() < end, "Fresh heartbeat never reached the controller"
        goal = navigation.send_goal_async(Navigate.Goal(station="loading"))
        until(goal.done)
        assert goal.result().accepted
        result = goal.result().get_result_async()
        until(result.done, timeout=15)
        assert result.result().result.success
        assert abs(states[-1].x - 3) < 0.2
        stop = safety.call_async(Safety.Request(action="estop"))
        until(stop.done)
        until(lambda: states[-1].mode == "EMERGENCY_STOP")
        command = MoveCommand(sequence=1, ttl=0.3, linear=0.5, angular=0.0)
        command.stamp = node.get_clock().now().to_msg()
        commands.publish(command)
        until(lambda: states[-1].rejected > 0)
        assert states[-1].linear == 0
        reset = safety.call_async(Safety.Request(action="reset"))
        until(reset.done)
        assert reset.result().accepted
        until(lambda: states[-1].mode == "COMMUNICATION_LOST", timeout=3, beats=False)
        assert states[-1].linear == 0
    finally:
        del subscription
        node.destroy_node()
        rclpy.shutdown()
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=5)
