# Performance measurement

Raw execution data and environment metadata: benchmarks/results/local/. Run it again:

```bash
PYTHONPATH=build:. python3 benchmarks/scripts/run.py --samples 200 --warmup 10
```

Each frequency has 200 recorded samples after ten warm-up ticks. C++ Engine.tick is measured around its pybind11 call using perf_counter_ns. Planning and snapshot serialization are excluded. Actual scheduling lateness is monotonic_now minus intended wakeup time. The raw CSV includes the controller mode because workload changes as a mission finishes. These rates are experimental scheduling configurations, not proof of deadline guarantees or a comparative optimization result.

Nearest-rank percentile: sort N observations; select ceil(p × N), using one-based indexing. No interpolation. Empty sets produce null metrics.

| Rate | p50 execution (µs) | p95 (µs) | p99 (µs) | Maximum (µs) |
| --- | --- | --- | --- | --- |
| 10 Hz | 6.572 | 10.800 | 52.548 | 255.708 |
| 50 Hz | 5.229 | 8.796 | 36.980 | 199.593 |
| 100 Hz | 4.799 | 8.316 | 44.794 | 78.236 |

Recorded on Linux x86_64, Debian 13/glibc 2.41, GCC 14.2.0, Python 3.12.16; nine visible logical CPUs, unidentified virtualized host CPU model. RelWithDebInfo native build. Hardware was shared, unpinned and under concurrent development load. Full host allocation and power state were unavailable. Do not infer a performance improvement from differences between rows.

Observed watchdog detection after last heartbeat: 751.326, 759.183 and 753.572 ms. Only three trials; these are examples of observed behavior, not a reliability bound. The configured threshold is 750 ms with nominal 20 ms sampling.

## Dashboard boundaries

- Controller execution: native tick plus binding call, excluding lidar snapshot and serialization.
- Period deviation: absolute difference between successive actual loop periods and 20 ms.
- Late-period count: observed loop periods over 25 ms. This is a scheduler observation, not DDS deadline status.
- Gateway acknowledgement: endpoint start through fault delay and native validation; excludes browser networking.
- Browser RTT: latest fetch start until response headers arrive; includes transport/server processing, not response-body parsing.
- Delivery ratio/throughput: delivered adapter commands divided by submitted adapter commands / session age. Rejected delivered commands count as delivered. No commands means null delivery ratio.
- CPU and RSS: whole gateway process, shared across visitors. CPU uses psutil's interval sample; the first sample may be zero.

In-app benchmarks own a separate engine. Cancellation preserves measured partial rows and marks the run cancelled. CSV/JSON are actual samples retained in memory until session expiry/restart.

## Actual ROS QoS experiment

```bash
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/setup.bash
python3 benchmarks/scripts/ros_qos.py --reliability reliable --samples 1000 --output benchmarks/results/ros-reliable.csv
python3 benchmarks/scripts/ros_qos.py --reliability best_effort --samples 1000 --output benchmarks/results/ros-best-effort.csv
```

This is actual DDS loopback over two topics. A returned sequence is correlated with a sender-local perf_counter timestamp to measure round-trip time. The script prints sent, received and delivery ratio. Run under the same RMW, hardware and load. It does not claim meaningful reliable/best-effort packet-loss differences on a clean loopback connection. External tc/netem experiments, baseline-vs-optimization comparisons, remote clock synchronization and stress comparisons are not yet verified. Actual ROS measurements are stored separately in benchmarks/results/ros-jazzy. The recorded CI run sent and received 100 messages per reliability policy at 100 Hz. Reliable RTT: p50 341.225 µs, p95 404.843 µs, p99 496.685 µs; best-effort RTT: p50 328.118 µs, p95 369.565 µs, p99 407.635 µs. Both delivery ratios were 1.0 on clean loopback. The default RMW implementation identifier and ROS runner compiler/CPU model were not explicitly recorded; do not use this initial sample as a controlled cross-host comparison. Source workflow: https://github.com/Om-Beast/RoboLink/actions/runs/47418700937 .
