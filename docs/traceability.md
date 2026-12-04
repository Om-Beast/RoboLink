# Responsibility-to-implementation traceability

| Target responsibility | Implementation | Evidence / boundary |
| --- | --- | --- |
| Develop C++ robot control | core/include/robolink/engine.hpp, core/src/engine.cpp | 16 GoogleTest cases; real native dashboard motion |
| Design AI-to-robot communication | services/gateway/planner.py, app.py, ROS MoveCommand and Navigate interfaces | Strict allowlisted schema; preview/execution integration test; deterministic planner, no LLM claim |
| Measure timing | benchmarks/scripts/run.py, services/gateway/metrics.py | Raw CSV and environment-tagged JSON; nearest-rank percentile tests |
| Prototype robot networking | FastAPI REST/WebSocket gateway; ROS rclcpp/rclpy bridge | Gateway tests verified; ROS runtime still needs validation |
| Demonstrate Physical AI | apps/dashboard/src/main.tsx, C++ warehouse World | Genuine C++ driven 2D simulation with human-approved intent |
| Produce technical documentation | docs/architecture.md, safety.md, setup.md, benchmarks.md | Algorithms, ownership, clocks, QoS contracts and limitations |
| Fault tolerance | Engine state machine; gateway Faults and bounded queues | Timeout, reset, stale, duplicate, isolation and slow-consumer tests |
| Software quality | .github/workflows/ci.yml; CMakeLists.txt; Python/TS tests | Local results in verification.md; CI not assumed to pass |
