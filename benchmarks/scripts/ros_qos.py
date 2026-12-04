"""Real ROS DDS round-trip and delivery benchmark; run in the Jazzy container."""

import argparse
import csv
import time
from pathlib import Path

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from std_msgs.msg import String


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reliability", choices=["reliable", "best_effort"], default="reliable")
    parser.add_argument("--hz", type=int, choices=[10, 50, 100], default=100)
    parser.add_argument("--samples", type=int, default=1000)
    parser.add_argument("--output", default="benchmarks/results/ros-qos.csv")
    args = parser.parse_args()
    if not 20 <= args.samples <= 100000:
        parser.error("samples must be 20..100000")
    rclpy.init()
    node = Node("robolink_qos_benchmark")
    qos = QoSProfile(
        depth=10,
        reliability=ReliabilityPolicy.RELIABLE
        if args.reliability == "reliable"
        else ReliabilityPolicy.BEST_EFFORT,
    )
    ping = node.create_publisher(String, "bench/ping", qos)
    pong = node.create_publisher(String, "bench/pong", qos)
    subscriptions = [
        node.create_subscription(String, "bench/ping", lambda msg: pong.publish(msg), qos)
    ]
    rows = []
    pending = {}

    def received(msg):
        sequence = int(msg.data)
        start = pending.pop(sequence, None)
        if start is not None:
            rows.append(
                {
                    "sequence": sequence,
                    "round_trip_us": (time.perf_counter_ns() - start) / 1000,
                    "reliability": args.reliability,
                }
            )

    subscriptions.append(node.create_subscription(String, "bench/pong", received, qos))
    try:
        discovery_end = time.monotonic() + 2
        while time.monotonic() < discovery_end:
            rclpy.spin_once(node, timeout_sec=0.01)
        due = time.monotonic()
        for index in range(args.samples):
            while time.monotonic() < due:
                rclpy.spin_once(node, timeout_sec=0.001)
            pending[index] = time.perf_counter_ns()
            ping.publish(String(data=str(index)))
            rclpy.spin_once(node, timeout_sec=0)
            due += 1 / args.hz
        finish = time.monotonic() + 2
        while time.monotonic() < finish and pending:
            rclpy.spin_once(node, timeout_sec=0.01)
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w") as handle:
            writer = csv.DictWriter(handle, fieldnames=["sequence", "round_trip_us", "reliability"])
            writer.writeheader()
            writer.writerows(rows)
        print(
            {
                "sent": args.samples,
                "received": len(rows),
                "delivery_ratio": len(rows) / args.samples,
                "measurement": "same-host DDS loopback RTT with two topic hops; no synchronized remote clocks",
            }
        )
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
