# Contributing

Use a focused branch, reproduce a defect with a failing test, and describe the behavior the test protects. Run C++/Python tests and frontend build checks relevant to the change. Safety changes require invalid-input and recovery coverage. Keep the native controller independent from ROS, web and AI dependencies.

Format C++ with the checked-in .clang-format, Python with ruff format, and TypeScript/CSS with Prettier. Never commit keys, local environments, generated binaries or invented performance results. Include raw observations, hardware/configuration and measurement boundaries for timing claims. See docs/setup.md for commands.
