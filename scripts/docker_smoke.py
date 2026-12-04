"""Validate the built non-root image's actual native API, without extra dependencies."""

import json
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def request(path, body=None):
    encoded = json.dumps(body).encode() if body is not None else None
    call = urllib.request.Request(
        BASE + path, data=encoded, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(call, timeout=5) as response:
        return json.load(response)


def main():
    deadline = time.monotonic() + 20
    while True:
        try:
            if request("/api/ready")["ready"]:
                break
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            pass
        if time.monotonic() >= deadline:
            raise RuntimeError("Docker gateway never became ready")
        time.sleep(0.1)
    session = request("/api/sessions", {})
    root = "/api/sessions/" + session["id"]
    assert session["transport"] == "lightweight-cpp"
    ack = request(root + "/commands", {"sequence": 1, "linear": 0.5, "angular": 0.0})
    assert ack["accepted"]
    assert request(root + "/safety/estop", {})["accepted"]
    state = request(root + "/state")["state"]
    assert state["mode"] == "EMERGENCY_STOP"
    assert state["linear"] == 0
    with urllib.request.urlopen(BASE, timeout=5) as response:
        assert b"RoboLink" in response.read()
    print("Docker API, native command validation, E-stop and dashboard document verified")


if __name__ == "__main__":
    main()
