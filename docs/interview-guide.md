# RoboLink: resume, interview and learning guide

Only use claims supported by docs/verification.md. ROS runtime testing has now passed in Jazzy CI; public cloud deployment remains unverified.

## Three resume bullets

- Built a C++17 differential-drive simulator with A* warehouse navigation, velocity/acceleration limits, collision checks and a latched safety state machine; tested kinematics, command expiry, replay rejection and watchdog recovery.
- Connected the shared C++ engine to a FastAPI and React/TypeScript control center with isolated visitor sessions, live WebSocket telemetry, bounded queues, manual dead-man controls and human-approved station missions.
- Validated the platform with 50 C++/Python/frontend/browser/ROS test cases, reproducible 10/50/100 Hz native timing, actual DDS RTT measurements and sanitizer checks; retained raw CSV/JSON evidence.

## Project description

RoboLink is a robotics software project focused on the interface between high-level mission instructions and safe robot control. It combines a native C++ controller, a headless warehouse simulator, Python mission validation and an interactive control center. The project also includes a ROS 2 Jazzy adapter and engineering workspace verified in a Jazzy CI environment.

Verified stack: C++17, pybind11, Python 3.12, FastAPI, asyncio, React, TypeScript, Vite, Tailwind, SVG, Recharts, GoogleTest, pytest, Vitest, CMake/Ninja. ROS adapters use rclcpp/rclpy and custom topics/services/actions, and have passed runtime checks in the Jazzy CI job.

GitHub: https://github.com/Om-Beast/RoboLink . Public deployment: not yet verified.

## 60-second explanation

“I built RoboLink to understand how a high-level instruction becomes safe robot movement. The robot runs in a warehouse simulation, and its motion comes from my C++ controller. Python only accepts named destinations; it cannot bypass the controller or send arbitrary AI-generated motor commands. The controller plans a route with A*, tracks waypoints and checks each movement against obstacles. I added command expiry, sequence validation, a heartbeat watchdog and an emergency stop that needs an explicit reset. The React dashboard shows actual pose and timing data, and lets me inject failures. I verified the core and gateway locally, then ran browser and ROS tests in CI, for 50 passing cases, and recorded timing measurements at three frequencies. I also verified the ROS Jazzy adapter with real DDS, navigation and safety tests in CI.”

## Three-minute demonstration

- 0:00–0:25: Start the app. Point out native C++ mode, initial pose, isolated session and real telemetry.
- 0:25–0:55: Choose Loading station, start navigation and show pose/velocity changing. Explain that the route and motion come from the native engine.
- 0:55–1:20: Hold a manual direction, release and explain the 300 ms TTL. Activate emergency stop, try a new mission, then explicitly reset.
- 1:20–1:45: Open the mission console, preview “Deliver the package to Dock B”, inspect the strict schema and approve execution.
- 1:45–2:15: Start a mission, suppress heartbeats and observe COMMUNICATION_LOST with zero velocity. Clear the fault and reset; explain that reconnection alone cannot resume the mission.
- 2:15–2:45: Run a 100 Hz benchmark, show real rows and download CSV. Explain the exact measurement boundary.
- 2:45–3:00: Show source layout, test evidence and the ROS verification boundary.

## Twenty project questions, with simple answers

1. **Why C++?** Motion and safety belong in a small native engine with clear limits. The same engine can be embedded in both Python and ROS.
2. **Does the frontend simulate movement?** No. It renders pose received from C++. No JavaScript physics drives the robot.
3. **What is differential drive?** The robot has forward speed and turning speed. I integrate position using the midpoint heading and integrate angular speed into yaw.
4. **Why A*?** It gives a clear, testable route on this small occupancy grid. Its heuristic guides the search while preserving shortest-path behavior on the grid.
5. **How do you account for robot size?** Collision tests use a 0.28 m robot radius around obstacles and boundaries. Planning and motion share the same geometry.
6. **Why proportional control rather than PID?** This simplified kinematic simulator does not need an integral term to remove a modeled motor bias. Proportional distance and heading feedback is enough for the tested station routes.
7. **What happens if a command arrives late?** The original issue time is preserved. If its TTL has passed, C++ rejects it.
8. **How do you handle duplicates?** An accepted sequence must be greater than the last accepted sequence. Duplicate and older commands are rejected.
9. **What does the watchdog monitor?** Time since the last accepted heartbeat using a monotonic clock. After 750 ms it latches communication loss.
10. **Why does reconnect require reset?** The previous command or mission may no longer be safe. A new connection should not silently resume movement.
11. **What happens on emergency stop?** The simulator sets velocity to zero and latches EMERGENCY_STOP. Cancel and heartbeat cannot clear it. Reset needs a fresh heartbeat.
12. **How do you handle slow WebSocket clients?** Each socket has a one-frame queue. A new frame replaces old queued telemetry; a stalled send is timed out.
13. **How do you prevent races?** The native demo engine has one owner on the event loop. The ROS controller uses a mutex. The ROS bridge copies immutable snapshots between its executor thread and ASGI loop.
14. **Can one visitor stop another visitor’s robot?** Each visitor has a separate engine and random session capability. The integration test stops one session and checks the other stays idle.
15. **Is the mission planner an LLM?** The current implementation is a deterministic parser. It is labelled that way and works without a paid key. External LLM integration is not claimed.
16. **Why topics, services and actions in ROS?** State and velocity are streams, safety reset is a bounded request, and navigation needs progress, cancellation and a final result.
17. **How do you measure latency?** I separate native tick time, server acknowledgement time and browser round-trip time. DDS has its own real ROS RTT script.
18. **What does p99 mean?** After sorting observations, it is the nearest-rank value below which about 99 percent of the samples lie. It is not a guaranteed worst case.
19. **Is this hard real-time or certified safe?** No. Linux/Python scheduling and a kinematic simulator do not provide those guarantees. A physical robot needs independent hardware safety mechanisms.
20. **What remains to improve?** Connect a unified ROS dashboard, run controlled DDS network-loss experiments, and then consider perception or real robot interfaces with proper hardware safety.

## Hardest engineering challenge

The main challenge is preserving safety across the browser, async gateway and native controller. A connection can appear healthy while a command is delayed, duplicated or expired. The design keeps final authority in C++ and makes every recovery explicit. Tests cover both rejection and recovery so that reconnect cannot accidentally reactivate a mission.

## Trade-offs

| Choice | Benefit | Cost |
| --- | --- | --- |
| Headless 2D world | Runs within a small WSL budget | No realistic wheel/contact dynamics |
| Shared native engine | One set of safety rules across adapters | Requires a native build |
| Single gateway process | Simple ownership and bounded memory | Cannot horizontally scale sessions without routing/shared ownership |
| Station allowlist | Easy to validate and defend | Limited language/task flexibility |
| In-memory sessions | No database burden | Restart loses missions and benchmark history |
| Proportional pursuit | Understandable and testable | Not a full dynamic robot controller |

## Learning path: defend the project yourself

1. Read Engine's public interface, then trace one command from useRobot.command through the FastAPI endpoint to Engine.command. Explain where sequence, speed and TTL are checked.
2. Work through x += v cos(theta_mid) dt, y += v sin(theta_mid) dt, theta += w dt on paper. Run the forward/rotation tests and change one expected value to confirm the test fails.
3. Trace World.free and segment_free. Draw the nearest point on a rectangle and explain why circular clearance matters.
4. Run A* on a tiny hand-drawn grid. Explain the open queue, cost array, parent chain, heuristic and collision-checked visibility simplification.
5. Follow one navigation tick: choose waypoint, wrap heading error, choose v/w, apply acceleration limits, integrate, collision-check and publish state.
6. Read every state-machine test. Predict the state after E-stop → cancel → heartbeat → new command → explicit reset.
7. Trace the async runtime and one-frame queue. Explain which operations can wait and why a slow socket cannot grow telemetry memory indefinitely.
8. Inject delay greater than TTL, then a duplicate and heartbeat loss. Compare observed events with the expected safety rule.
9. Open the benchmark CSV. Recalculate p50/p95/p99 by nearest rank. Explain why scheduling lateness is much larger than C++ execution time.
10. In a Jazzy environment, inspect generated ROS types, topic QoS, the navigation action and cancellation flow. Run actual ROS tests before making runtime claims.
11. Record the three-minute demo in your own words. Be ready to discuss one bug or limitation without exaggerating the project.
