# Verification report

Verified on 5 December 2026 (Asia/Kolkata; execution/CI timestamps are 4 December UTC).

| Check | Observed result |
| --- | --- |
| C++17 build, GCC 14.2, CMake/Ninja | Pass locally and in CI |
| GoogleTest / CTest | 16 / 16 pass |
| Python gateway integration tests | 17 / 17 pass |
| Frontend Vitest | 4 / 4 pass |
| TypeScript production build, mypy and ruff | Pass |
| AddressSanitizer + UBSan | 16 C++ cases pass locally with detect_leaks=0; ordinary CI passes with leak checking enabled |
| npm audit --omit=dev | Zero known vulnerabilities returned at audit time |
| Native timing at 10 / 50 / 100 Hz | 200 real samples per rate after ten warm-up samples |
| Watchdog elapsed observations | Three actual trials in native summary.json |
| Playwright browser regression | 4 / 4 pass in CI |
| ROS 2 Jazzy build | All seven packages compile |
| ROS Python package tests | 7 cases pass: planner 4, bridge 2, simulator conversion 1 |
| Actual DDS/controller integration | 2 cases pass: reliable and best-effort state QoS; navigation, E-stop, rejection and watchdog |
| ROS full bringup smoke | Real controller telemetry received through the rclpy/FastAPI bridge |
| DDS round-trip benchmark | Reliable and best-effort each received 100/100; raw CSVs retained |
| Production Docker image | Builds successfully; readiness, native command acceptance, E-stop and dashboard serving pass smoke checks |
| Public hosted deployment | Not performed; no public live URL claimed |

There are 50 passing case invocations across C++ (16), gateway Python (17), frontend unit tests (4), browser flows (4) and ROS Python/integration tests (9). The ROS colcon summary reports ten results because it also counts the CTest integration container; that is not an additional independent test case. Sanitizer reruns likewise repeat the native cases.

Local browser QA also observed autonomous motion and changing pose, zero velocity under a latched emergency stop, rejection of movement before reset, explicit recovery, mission preview and a completed 100-row performance run. The screenshot is from that real session.

## Evidence

- Initial native/browser/sanitizer workflow: https://github.com/Om-Beast/RoboLink/actions/runs/47418159678 (native and sanitizer jobs passed; the first ROS setup exposed a DDS heartbeat discovery race and empty Python package test suites).
- Fixed ROS verification, package tests, full bringup and raw DDS artifact: https://github.com/Om-Beast/RoboLink/actions/runs/47418700937 .
- Production image with bounded readiness retry: https://github.com/Om-Beast/RoboLink/actions/runs/47419176932 .
- Native raw observations: benchmarks/results/local/.
- Downloaded DDS raw observations and provenance: benchmarks/results/ros-jazzy/.

The local implementation environment is Debian 13 without ROS or Docker. Actual ROS and Docker execution happened on GitHub-hosted Ubuntu runners. Local LeakSanitizer is unsupported under the workspace's ptrace environment; ordinary CI verifies the sanitizer build without disabling leak checking. The project-specific ROS Dockerfile is supplied; CI builds the workspace in the official Jazzy container and tests bringup, rather than building that second Dockerfile itself.

A successful workflow file or source build alone is not treated as a runtime test. The separate ROS engineering API and the public native dashboard remain different interfaces. See limitations.md for incomplete features.
