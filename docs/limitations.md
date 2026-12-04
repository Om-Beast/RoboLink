# Verification boundaries and limitations

The initial delivery verifies the lightweight C++ mode. ROS source, integration tests, launch files and a Jazzy CI job are included, but the implementation workspace is Debian 13 without ROS 2 or Docker. Do not call the ROS implementation tested until the ROS CI job or a local Jazzy run succeeds.

- The React dashboard uses the native pybind11 adapter. The ROS loopback engineering API is a separate single-robot interface. Unified ROS dashboard integration is not implemented.
- External LLM integration is optional in the brief and not implemented. All planning uses the clearly labelled deterministic parser.
- No public hosted URL is claimed. Render/Vercel deployment files and exact setup instructions are provided.
- No physical robot, wheel dynamics, slip, uncertainty, obstacle motion, payload mechanics, vision model, SLAM, Nav2 or Gazebo integration.
- Pose integration, proportional pursuit and simulated proximity rays run in the same C++ engine. Scan distances are against the robot-inflated map, not raw optical lidar geometry.
- Public UI has a fixed warehouse map and fixed 50 Hz runtime. ROS frequency/QoS are startup parameters. There is no runtime QoS reconfiguration service or QoS event dashboard.
- No experimentally verified DDS packet-loss comparison, load-stress study, optimization speedup or hard real-time guarantee.
- Local controller benchmark timings exclude planning, telemetry conversion and network transport. Three watchdog observations are not a statistical safety guarantee.
- ASan/UBSan may run with detect_leaks=0 in sandboxed/ptraced hosts because LeakSanitizer cannot operate there. Leak checking must run on an ordinary host or CI.
- Playwright regression files are provided for CI; initial interactive browser QA was performed with the managed preview browser. See verification.md for actually observed results.
- Demo sessions and benchmark histories are in memory, reset on restart, and limited in number. Deploy a single process/instance. Session IDs are capability tokens, not user accounts.
- A malicious visitor can consume the bounded public session quota. Use edge rate limiting/authentication before opening to a large or hostile audience.
- The gateway is a simulator endpoint and must never be used as an unauthenticated physical robot control bridge.
