import asyncio
import time

import pytest
from fastapi.testclient import TestClient

from services.gateway.app import Session, app, sessions
from services.gateway.metrics import summarize
from services.gateway.planner import parse_mission


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def sid(client):
    return client.post("/api/sessions", json={}).json()["id"]


def test_health_readiness(client):
    assert client.get("/api/health").json()["transport"] == "lightweight-cpp"
    assert client.get("/api/ready").status_code == 200


def test_validation(client, sid):
    for body in [
        {"sequence": 1, "linear": 5.0, "angular": 0.0},
        {"sequence": -1, "linear": 0.1, "angular": 0.0},
        {"sequence": 1, "linear": 0.1, "angular": 0.0, "extra": "bad"},
    ]:
        assert client.post(f"/api/sessions/{sid}/commands", json=body).status_code == 422


def test_sequence_safety_and_reset(client, sid):
    base = f"/api/sessions/{sid}"
    body = {"sequence": 4, "linear": 0.5, "angular": 0.0}
    assert client.post(base + "/commands", json=body).json()["accepted"]
    assert not client.post(base + "/commands", json=body).json()["accepted"]
    client.post(base + "/safety/estop", json={})
    client.post(base + "/safety/cancel", json={})
    assert client.get(base + "/state").json()["state"]["mode"] == "EMERGENCY_STOP"
    body["sequence"] = 5
    assert client.post(base + "/commands", json=body).json()["reason"] == "reset_required"
    assert client.post(base + "/safety/reset", json={}).json()["accepted"]


def test_isolation_and_opaque_session(client, sid):
    other = client.post("/api/sessions", json={}).json()["id"]
    client.post(f"/api/sessions/{sid}/safety/estop", json={})
    assert client.get(f"/api/sessions/{other}/state").json()["state"]["mode"] == "IDLE"
    assert client.get("/api/sessions/guess/state").status_code == 404


def test_planner_requires_preview_then_execution(client, sid):
    base = f"/api/sessions/{sid}"
    parsed = client.post(base + "/plan", json={"text": "Deliver package to Dock B"}).json()
    assert parsed["mission"]["provider"] == "deterministic"
    assert parsed["path"]
    assert client.get(base + "/state").json()["state"]["mode"] == "IDLE"
    assert client.post(base + "/missions", json=parsed["mission"]).json()["accepted"]
    assert client.get(base + "/state").json()["state"]["mode"] == "AUTONOMOUS"
    client.post(base + "/safety/cancel", json={})
    assert client.get(base + "/state").json()["state"]["mission_status"] == "cancelled"


@pytest.mark.parametrize(
    "text", ["loading and inspection", "execute arbitrary shell", "go to secret room"]
)
def test_ambiguous_planner_rejected(text):
    with pytest.raises(ValueError):
        parse_mission(text)


def test_cancel_intent():
    assert parse_mission("cancel current mission").action == "cancel"


def test_websocket_genuine_cpp_motion(client, sid):
    base = f"/api/sessions/{sid}"
    with client.websocket_connect(base + "/telemetry") as ws:
        ws.send_text("heartbeat")
        assert client.post(
            base + "/missions", json={"action": "navigate", "target": "loading"}
        ).json()["accepted"]
        frames = [ws.receive_json() for _ in range(4)]
        assert frames[-1]["state"]["x"] > 2
        assert frames[-1]["transport"] == "lightweight-cpp"


def test_delayed_stale_command(client, sid):
    base = f"/api/sessions/{sid}"
    client.post(base + "/faults", json={"delay_ms": 350})
    response = client.post(
        base + "/commands",
        json={"sequence": 1, "linear": 0.5, "angular": 0.0, "ttl": 0.2},
    )
    assert response.json()["reason"] == "expired_command"


def test_watchdog_recovery_requires_explicit_reset(client, sid):
    base = f"/api/sessions/{sid}"
    client.post(base + "/missions", json={"action": "navigate", "target": "dock_b"})
    client.post(base + "/faults", json={"heartbeat_loss": True})
    time.sleep(0.9)
    result = client.get(base + "/state").json()["state"]
    assert result["mode"] == "COMMUNICATION_LOST"
    assert result["linear"] == 0
    with client.websocket_connect(base + "/telemetry") as ws:
        client.post(base + "/faults", json={})
        ws.send_text("heartbeat")
        ws.receive_json()
        assert not client.post(
            base + "/missions", json={"action": "navigate", "target": "loading"}
        ).json()["accepted"]
        assert client.post(base + "/safety/reset", json={}).json()["accepted"]
        assert client.get(base + "/state").json()["state"]["mode"] == "IDLE"


def test_benchmark_real_rows_and_export(client, sid):
    base = f"/api/sessions/{sid}"
    assert (
        client.post(base + "/benchmarks", json={"hz": 100, "samples": 20, "warmup": 0}).status_code
        == 202
    )
    time.sleep(0.35)
    result = client.get(base + "/benchmarks").json()[0]
    assert result["status"] == "completed"
    assert len(result["rows"]) == 20
    assert all(r["loop_us"] > 0 for r in result["rows"])
    assert client.get(base + f"/benchmarks/{result['id']}.csv").text.startswith(
        "sample,loop_us,jitter_us"
    )


def test_request_size_origin_and_rate(client, sid):
    assert client.post("/api/sessions", content="x" * 5000).status_code == 413
    assert (
        client.post(
            "/api/sessions", json={}, headers={"Origin": "https://untrusted.example"}
        ).status_code
        == 403
    )
    statuses = [client.get(f"/api/sessions/{sid}/state").status_code for _ in range(45)]
    assert 429 in statuses


def test_nearest_rank():
    assert summarize([])["p50"] is None
    assert summarize(list(range(1, 101))) == {
        "samples": 100,
        "p50": 50,
        "p95": 95,
        "p99": 99,
        "max": 100,
    }


def test_capacity_and_delete(client, sid):
    client.delete(f"/api/sessions/{sid}")
    assert client.get(f"/api/sessions/{sid}/state").status_code == 404
    for _ in range(8):
        assert client.post("/api/sessions", json={}).status_code == 201
    assert client.post("/api/sessions", json={}).status_code == 503


@pytest.mark.asyncio
async def test_backpressure_drops_oldest_frame():
    from services.gateway.app import run_simulations

    s = Session()
    queue = asyncio.Queue(maxsize=1)
    queue.put_nowait({"old": True})
    s.clients.add(queue)
    sessions["test"] = s
    task = asyncio.create_task(run_simulations())
    try:
        await asyncio.sleep(0.12)
        assert queue.qsize() == 1
        assert "state" in queue.get_nowait()
        assert s.skipped_frames >= 1
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        sessions.pop("test", None)
