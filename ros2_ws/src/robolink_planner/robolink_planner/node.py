"""High-level station mission CLI. Shared strict parser, real ROS action client."""

import sys

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.utilities import remove_ros_args
from robolink_interfaces.action import Navigate

from services.gateway.planner import parse_mission


class Planner(Node):
    def __init__(self):
        super().__init__("robolink_planner")
        self.client = ActionClient(self, Navigate, "navigate")


def main():
    rclpy.init()
    node = Planner()
    try:
        mission = parse_mission(" ".join(remove_ros_args(sys.argv)[1:]))
        if mission.action != "navigate":
            raise ValueError("Use the safety cancel service for cancellation")
        if not node.client.wait_for_server(timeout_sec=5):
            raise RuntimeError("Navigation action unavailable")
        future = node.client.send_goal_async(Navigate.Goal(station=mission.target))
        rclpy.spin_until_future_complete(node, future, timeout_sec=5)
        handle = future.result()
        if not handle or not handle.accepted:
            raise RuntimeError("Mission rejected; check heartbeat and safety latch")
        result = handle.get_result_async()
        rclpy.spin_until_future_complete(node, result, timeout_sec=120)
        if not result.done():
            handle.cancel_goal_async()
            raise TimeoutError("Mission exceeded 120 seconds")
        node.get_logger().info(str(result.result().result))
    finally:
        node.destroy_node()
        rclpy.shutdown()
