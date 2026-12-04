"""Publishes standard visualization messages; physics remains in the shared C++ engine."""

import math

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from robolink_interfaces.msg import RobotState
from sensor_msgs.msg import LaserScan


class Simulator(Node):
    def __init__(self):
        super().__init__("robolink_simulator")
        self.odom = self.create_publisher(Odometry, "odom", 10)
        self.scan = self.create_publisher(LaserScan, "scan", qos_profile_sensor_data)
        self.sub = self.create_subscription(
            RobotState, "state", self.update, qos_profile_sensor_data
        )

    def update(self, state):
        odom = Odometry()
        odom.header = state.header
        odom.child_frame_id = "base_link"
        odom.pose.pose.position.x = state.x
        odom.pose.pose.position.y = state.y
        odom.pose.pose.orientation.z = math.sin(state.yaw / 2)
        odom.pose.pose.orientation.w = math.cos(state.yaw / 2)
        odom.twist.twist.linear.x = state.linear
        odom.twist.twist.angular.z = state.angular
        self.odom.publish(odom)
        scan = LaserScan()
        scan.header = state.header
        scan.header.frame_id = "base_link"
        scan.angle_min = 0.0
        scan.angle_increment = 2 * math.pi / 16
        scan.angle_max = 15 * scan.angle_increment
        scan.range_min = 0.0
        scan.range_max = 4.0
        scan.ranges = list(state.ranges)
        self.scan.publish(scan)


def main():
    rclpy.init()
    node = Simulator()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
