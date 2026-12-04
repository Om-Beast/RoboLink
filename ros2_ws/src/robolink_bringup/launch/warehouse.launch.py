from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument("reliable", default_value="true"),
            DeclareLaunchArgument("control_hz", default_value="50"),
            Node(
                package="robolink_controller",
                executable="controller",
                parameters=[
                    {
                        "reliable": ParameterValue(
                            LaunchConfiguration("reliable"), value_type=bool
                        ),
                        "control_hz": ParameterValue(
                            LaunchConfiguration("control_hz"), value_type=int
                        ),
                    }
                ],
            ),
            Node(package="robolink_simulator", executable="simulator"),
            Node(package="robolink_bridge", executable="bridge"),
        ]
    )
