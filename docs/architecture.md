# Architecture

RoboLink separates a deterministic C++17 motion/safety core from its transport adapters.

```mermaid
flowchart TD
  Web[React control center] -->|REST intents| API[FastAPI isolated sessions]
  API -->|pybind11| Core[C++ Engine]
  Core --> Sim[Warehouse kinematics and collision guard]
  Core -->|state| API
  API -->|WebSocket telemetry| Web
  Parser[Python allowlist parser] --> API
  ROS[rclcpp ROS adapter] --> Core
  Bridge[rclpy engineering bridge] -->|topics, services, actions| ROS
```

## Ownership and timing

The lightweight gateway owns every engine on a single asyncio event loop. It calls tick at a nominal 50 Hz, with a bounded integration interval of 0.1 s. There is no parallel access to a native engine and no network access inside Engine.tick. All gateway endpoints are async. Each ROS controller owns one engine behind a mutex. ROS runs its own timer; the Python bridge uses a dedicated executor thread and passes immutable snapshots under a lock.

Planning runs outside the control tick. The warehouse has 41 × 29 grid vertices at 0.5 m spacing. A* uses four-connected neighbors and a Euclidean admissible heuristic. Each edge and visibility shortcut is checked against circular-robot collision geometry. The map is deliberately small and fixed, so planning work is bounded. Robot radius is 0.28 m. Rectangles include physical shelves and a restricted zone. Segment checks use at most 0.04 m spacing. This is a geometric simulator, not a general continuous collision proof.

## Control law

Waypoint pursuit uses proportional heading feedback, w = clamp(2.8 × heading_error, ±2 rad/s), and distance feedback, v = min(0.9 m/s, 1.2 × distance). Heading errors above 0.4 rad pause forward motion. Acceleration is limited to 1.2 m/s² and 4 rad/s². Pose integration uses midpoint differential-drive kinematics. Waypoints are reached within 0.16 m. This implementation deliberately uses proportional feedback, without unsupported PID claims or artificial integral/derivative terms.

## Public sessions

Each random, 256-bit session capability owns its own Engine, fault configuration, events, metrics and benchmark history. Eight concurrent sessions by default; ten-minute idle expiry; maximum two telemetry sockets per session. The websocket sender uses a queue of length one: a slow consumer loses old telemetry frames rather than slowing motion. A two-second send deadline closes stalled consumers. Commands have eight pending slots per session. The REST rate limit is 40 requests/s per session. Only two benchmarks can run globally; each session retains five, with at most 1,000 rows per benchmark.

## ROS contract

| Name | Primitive | Type | Role |
| --- | --- | --- | --- |
| commands | topic | MoveCommand | Stamped velocities, monotonic sequence, TTL |
| heartbeat | topic | std_msgs/Empty | Receipt-time watchdog refresh |
| state | topic | RobotState | Pose, mode, counters, route, ranges, tick execution |
| safety | service | Safety | estop, reset, cancel |
| navigate | action | Navigate | Allowlisted station, progress, cancellation, result |
| odom | topic | nav_msgs/Odometry | Standard simulation pose visualization |
| scan | topic | sensor_msgs/LaserScan | Sixteen inflated-map proximity rays |

State QoS reliability and history depth are startup parameters. Deadline is twice the nominal control period, with automatic liveliness and a one-second lease. Commands remain reliable, depth ten. The visualization subscriber uses best effort so it can match either offered state policy. State header and command stamp use ROS time; cross-host command age requires synchronized ROS clocks. Watchdog/TTL execution uses local steady time after age conversion. ROS benchmark RTT uses one local monotonic clock and does not infer one-way remote latency.

The simulator ROS package converts C++ state into standard messages. It does not maintain a second physics implementation. The engineering bridge is loopback-only and intentionally distinct from the isolated public dashboard API. The current React dashboard connects to the lightweight transport. A unified ROS-backed dashboard is not implemented.

## Layout

- core/: transport-independent C++ and native binding.
- services/gateway/: public API, strict parser, runtime and metrics.
- apps/dashboard/: React control center, unit tests and browser test definitions.
- ros2_ws/src/: seven ROS packages, including integration tests.
- benchmarks/: raw local runs and actual DDS RTT scripts.
- deploy/: ROS Dockerfile; root Dockerfile is the lightweight all-in-one demo.
