# RoboLink

**A C++ robotics controller you can operate, interrupt and measure.**

RoboLink turns allowlisted station instructions into robot movement in a headless warehouse. A shared C++17 engine owns navigation, differential-drive motion, collision checks and safety. The React control center renders genuine telemetry and lets you exercise failures instead of watching a scripted animation.

![RoboLink running an autonomous mission](docs/images/dashboard.jpg)

**Verified mode:** native C++ + Python gateway + React dashboard. **ROS 2:** all seven packages compile and the DDS/navigation/safety tests plus full bringup passed in Jazzy CI. **Public demo:** not deployed in this initial delivery.

## What you can do

- Navigate to Loading, Dock B, Inspection or Charging using collision-checked A* routes.
- Drive manually with pointer/keyboard dead-man controls and expiring commands.
- Preview a parsed mission and explicitly approve execution.
- Observe live pose, heading, speeds, proximity rays, controller mode and events.
- Inject command delay, drops, duplicates, stale/reordered messages and lost heartbeats.
- Trigger a latched E-stop; recover only with a fresh heartbeat and explicit reset.
- Record real controller measurements at 10/50/100 Hz and download CSV/JSON.
- Inspect the implementation, ROS contracts and documented limitations.

The mission console currently uses a labelled deterministic parser. No paid API is needed. The dashboard always identifies the lightweight C++ transport; it does not present simulated DDS metrics as ROS measurements.

## Run it

Python 3.12, Node 22+, C++17 compiler, CMake and Ninja/make:

```bash
git clone https://github.com/Om-Beast/RoboLink.git
cd RoboLink
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
make build
make dashboard
make run
```

Open **http://localhost:8000**. For Windows/WSL, ROS and Docker commands, see [setup](docs/setup.md).

```bash
make test
make bench
make sanitize
```

The first CMake test build downloads GoogleTest v1.17.0. Native build concurrency is limited to two. The core needs no ROS, database, GPU or heavy 3D simulator.

## Architecture

```mermaid
flowchart TD
  Browser[React control center] -->|REST| Gateway[FastAPI session gateway]
  Gateway -->|pybind11| Core[C++ controller and warehouse simulation]
  Core -->|actual state| Gateway
  Gateway -->|WebSocket| Browser
  Planner[Python mission parser] --> Gateway
  ROS[rclcpp adapter] --> Core
  Engineering[rclpy bridge and CLI] -->|ROS topics / services / actions| ROS
```

The public demo isolates each visitor in a separate native engine. Telemetry queues, session counts, command concurrency, events and benchmark history are bounded. There is one gateway process and no network I/O inside a native control tick.

ROS packages provide custom movement/state messages, a safety service, navigation actions, an rclcpp controller, standard odometry/scan output, a Python planner, a loopback engineering bridge, bringup and integration tests. The current dashboard uses the native transport; the ROS engineering interface is separate.

## Evidence

Local verification passed **16 C++ tests, 17 Python integration tests and 4 frontend tests**. GitHub CI additionally passed **four Playwright browser cases and nine ROS Python cases** (colcon reports ten results including the integration test container). Actual DDS, navigation, safety, standard-message conversion and full bringup were exercised. The same 16 C++ cases passed ASan/UBSan with leak detection disabled because of the sandbox's ptrace environment. TypeScript production build, mypy and ruff passed. Browser QA observed native motion, the E-stop latch, explicit recovery, mission preview and actual benchmark collection.

| Native tick experiment | p50 | p95 | p99 |
| --- | --- | --- | --- |
| 10 Hz, 200 samples | 6.572 µs | 10.800 µs | 52.548 µs |
| 50 Hz, 200 samples | 5.229 µs | 8.796 µs | 36.980 µs |
| 100 Hz, 200 samples | 4.799 µs | 8.316 µs | 44.794 µs |

Actual Jazzy loopback RTT measurements (100 messages each): reliable p95 **404.843 µs**, best-effort p95 **369.565 µs**; both received 100/100. [Raw DDS observations](benchmarks/results/ros-jazzy). This clean-loopback run does not establish behavior under network packet loss.

These are local C++ tick + binding measurements on shared virtualized Linux hardware, with ten warm-up samples per rate. They exclude planning, serialization, browser networking and DDS. No speedup or hard real-time claim is implied. [Raw CSV/JSON](benchmarks/results/local), [methodology](docs/benchmarks.md), [verification report](docs/verification.md).

## Engineering docs

- [Architecture, algorithms, ownership and ROS contracts](docs/architecture.md)
- [Safety state machine and fault behavior](docs/safety.md)
- [Local, WSL, ROS, Docker and Render/Vercel setup](docs/setup.md)
- [Benchmark boundaries and actual DDS RTT script](docs/benchmarks.md)
- [Requirement-to-code traceability](docs/traceability.md)
- [Resume bullets, 60-second explanation, demo script and 20 interview questions](docs/interview-guide.md)
- [Verification boundaries and known limitations](docs/limitations.md)

## Deploy

The root multi-stage Dockerfile builds native C++ and React, then serves both through one non-root FastAPI container. `render.yaml` provides a free-plan starting point; configure the exact HTTPS origin and retain one instance/worker. A separate Vercel frontend is optional. The ROS Dockerfile is for a local engineering environment and keeps its control bridge on loopback.

ROS runtime validation was performed in a Jazzy GitHub Actions container because the local host has no ROS installation. Deployment-image verification is tracked in [the verification report](docs/verification.md). No public cloud URL, external LLM integration or physical robot certification is claimed.

## Repository

| Path | Purpose |
| --- | --- |
| core/ | C++ engine, warehouse geometry, native bindings, GoogleTest |
| services/gateway/ | FastAPI, strict mission schema, session runtime, metrics |
| apps/dashboard/ | React/TypeScript UI, Vitest and Playwright tests |
| ros2_ws/src/ | Seven ROS 2 packages including integration tests |
| benchmarks/ | Timing scripts and real raw observations |
| docs/ | Technical design, evidence, screenshot and learning guide |
| deploy/ | ROS Docker environment |
| .github/workflows/ | Native, sanitizer, browser and Jazzy checks |

MIT licensed. Research simulator only; do not connect the public gateway to a physical robot. See [SECURITY.md](SECURITY.md) and [CONTRIBUTING.md](CONTRIBUTING.md).
