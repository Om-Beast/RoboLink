import math
from types import SimpleNamespace

from robolink_interfaces.msg import RobotState
from robolink_simulator.node import Simulator


class Capture:
    def __init__(self):
        self.message = None

    def publish(self, message):
        self.message = message


def test_pose_and_ranges_are_converted_without_new_physics():
    owner = SimpleNamespace(odom=Capture(), scan=Capture())
    state = RobotState(x=3.0, y=4.0, yaw=math.pi / 2, linear=0.5, angular=0.2, ranges=[1.0] * 16)
    Simulator.update(owner, state)
    odom, scan = owner.odom.message, owner.scan.message
    assert odom.pose.pose.position.x == 3
    assert abs(odom.pose.pose.orientation.z - math.sqrt(0.5)) < 1e-8
    assert odom.twist.twist.linear.x == 0.5
    assert list(scan.ranges) == [1.0] * 16
    assert abs(scan.angle_max - 15 * scan.angle_increment) < 1e-6
