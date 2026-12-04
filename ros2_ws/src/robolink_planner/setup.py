from setuptools import setup

setup(
    name="robolink_planner",
    version="1.0.0",
    tests_require=["pytest"],
    packages=["robolink_planner"],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/robolink_planner"]),
        ("share/robolink_planner", ["package.xml"]),
    ],
    entry_points={"console_scripts": ["planner = robolink_planner.node:main"]},
)
