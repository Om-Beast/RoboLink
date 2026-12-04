from setuptools import setup

setup(
    name="robolink_bridge",
    version="1.0.0",
    tests_require=["pytest"],
    packages=["robolink_bridge"],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/robolink_bridge"]),
        ("share/robolink_bridge", ["package.xml"]),
    ],
    entry_points={"console_scripts": ["bridge = robolink_bridge.node:main"]},
)
