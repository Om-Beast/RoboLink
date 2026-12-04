"""Run real shared-engine timing experiments. No ROS or network claims."""

import argparse
import asyncio
import csv
import json
import os
import platform
import subprocess
import time
from pathlib import Path

from robolink_native import Engine

from services.gateway.metrics import summarize


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=200)
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--output", default="benchmarks/results/local")
    args = parser.parse_args()
    if not 20 <= args.samples <= 10000 or not 0 <= args.warmup <= 1000:
        parser.error("samples 20..10000 and warmup 0..1000 required")
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    summary = {
        "metadata": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "compiler": (
                await asyncio.to_thread(subprocess.check_output, ["g++", "--version"], text=True)
            ).splitlines()[0],
            "cpu_count": os.cpu_count(),
            "cpu": platform.processor(),
            "clock": "perf_counter_ns / monotonic",
            "ros": "NOT RUN",
            "boundary": "Engine.tick through pybind11 on the local Python process; no network or DDS",
            "percentile": "nearest rank",
            "optimization_comparison": "NOT RUN",
        },
        "runs": [],
    }
    for hz in [10, 50, 100]:
        engine = Engine()
        rows = []
        due = time.monotonic()
        for index in range(args.samples + args.warmup):
            await asyncio.sleep(max(0, due - time.monotonic()))
            now = time.monotonic()
            engine.heartbeat(now)
            if index == 0:
                engine.navigate("dock_b", now)
            before = time.perf_counter_ns()
            engine.tick(1 / hz, now)
            duration = (time.perf_counter_ns() - before) / 1000
            if index >= args.warmup:
                rows.append(
                    {
                        "sample": index - args.warmup,
                        "execution_us": duration,
                        "scheduling_lateness_us": max(0, now - due) * 1e6,
                        "mode": engine.snapshot()["mode"],
                    }
                )
            due += 1 / hz
        with (output / f"controller-{hz}hz.csv").open("w") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        run = {
            "hz": hz,
            "samples": args.samples,
            "warmup": args.warmup,
            "execution_us": summarize([r["execution_us"] for r in rows]),
            "scheduling_lateness_us": summarize([r["scheduling_lateness_us"] for r in rows]),
        }
        summary["runs"].append(run)
        print(json.dumps(run), flush=True)
    detections = []
    for _ in range(3):
        engine = Engine()
        start = time.monotonic()
        engine.heartbeat(start)
        engine.navigate("dock_b", start)
        while engine.snapshot()["mode"] != "COMMUNICATION_LOST":
            await asyncio.sleep(0.02)
            engine.tick(0.02, time.monotonic())
        detections.append((time.monotonic() - start) * 1000)
    summary["watchdog_detection_ms"] = {
        "raw": detections,
        "summary": summarize(detections),
        "boundary": "elapsed since last heartbeat to first observed COMMUNICATION_LOST at ~50Hz",
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    asyncio.run(main())
