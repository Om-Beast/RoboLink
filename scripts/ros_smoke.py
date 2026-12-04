"""Launch all runtime nodes and require genuine ROS state through the engineering API."""

import json
import os
import signal
import subprocess
import time
import urllib.error
import urllib.request


def main():
    process = subprocess.Popen(
        ["ros2", "launch", "robolink_bringup", "warehouse.launch.py"], start_new_session=True
    )
    try:
        end = time.monotonic() + 15
        while time.monotonic() < end:
            if process.poll() is not None:
                raise RuntimeError("ROS bringup exited before state was received")
            try:
                with urllib.request.urlopen(
                    "http://127.0.0.1:8001/engineering/state", timeout=1
                ) as response:
                    state = json.load(response)
                assert state["header"]["frame_id"] == "map"
                assert len(state["ranges"]) == 16
                assert state["mode"] in {"IDLE", "COMMUNICATION_LOST"}
                print("Real bringup state received:", state["mode"])
                return
            except (urllib.error.URLError, TimeoutError):
                time.sleep(0.1)
        raise RuntimeError("No engineering telemetry after 15 seconds")
    finally:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=5)


if __name__ == "__main__":
    main()
