from setuptools import setup

setup(
    name="robolink_simulator",
    version="1.0.0",
    tests_require=["pytest"],
    packages=["robolink_simulator"],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/robolink_simulator"]),
        ("share/robolink_simulator", ["package.xml"]),
    ],
    entry_points={"console_scripts": ["simulator = robolink_simulator.node:main"]},
)
