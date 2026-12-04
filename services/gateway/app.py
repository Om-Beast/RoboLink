"""Single-process isolated simulator gateway. All Engine calls share the ASGI event loop."""

import asyncio
import contextlib
import csv
import io
import logging
import os
import random
import secrets
import time
import uuid
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal

import psutil
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from robolink_native import Engine

from .metrics import summarize
from .planner import Mission, Prompt, parse_mission

log = logging.getLogger("robolink")
ROOT = Path(__file__).resolve().parents[2]
ORIGINS = [
    s.strip()
    for s in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://localhost:8000,http://127.0.0.1:8000,http://localhost:4173,http://127.0.0.1:4173",
    ).split(",")
    if s.strip()
]
MAX_SESSIONS = int(os.getenv("MAX_SESSIONS", "8"))
SESSION_TTL = 600
process = psutil.Process()


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Command(StrictModel):
    sequence: int = Field(ge=1, le=2**53 - 1)
    linear: float = Field(ge=-1.2, le=1.2)
    angular: float = Field(ge=-2, le=2)
    ttl: float = Field(default=0.3, gt=0, le=0.5)


class Faults(StrictModel):
    delay_ms: int = Field(default=0, ge=0, le=1200)
    drop_probability: float = Field(default=0.0, ge=0, le=1)
    heartbeat_loss: bool = False
    duplicate: bool = False
    out_of_order: bool = False
    stale: bool = False


class BenchmarkConfig(StrictModel):
    hz: Literal[10, 50, 100] = 100
    samples: int = Field(default=100, ge=20, le=1000)
    warmup: int = Field(default=10, ge=0, le=100)


class Session:
    def __init__(self):
        self.engine = Engine()
        self.engine.heartbeat(time.monotonic())
        self.touched = time.monotonic()
        self.faults = Faults()
        self.random = random.Random(17)
        self.clients: set[asyncio.Queue] = set()
        self.events: deque = deque(maxlen=100)
        self.loop_us: deque = deque(maxlen=1000)
        self.jitter_us: deque = deque(maxlen=1000)
        self.ack_us: deque = deque(maxlen=1000)
        self.rates: deque = deque(maxlen=100)
        self.last_mode = "IDLE"
        self.started = time.monotonic()
        self.sent = self.delivered = self.deadline_misses = self.pending = 0
        self.skipped_frames = 0
        self.benchmarks: deque = deque(maxlen=5)
        self.benchmark_task: asyncio.Task | None = None
        self.last_frame: dict = {}
        self.last_heartbeat = time.monotonic()
        self.fault_started: float | None = None
        self.event("session", "Isolated C++ simulation ready")

    def event(self, kind: str, detail: str):
        self.events.appendleft(
            {
                "time": round(time.monotonic() - self.started, 3),
                "kind": kind,
                "detail": detail,
            }
        )

    def heartbeat(self):
        self.touched = self.last_heartbeat = time.monotonic()
        if not self.faults.heartbeat_loss:
            self.engine.heartbeat(self.last_heartbeat)

    def metrics(self):
        elapsed = max(0.001, time.monotonic() - self.started)
        return {
            "loop_us": summarize(list(self.loop_us)),
            "jitter_us": summarize(list(self.jitter_us)),
            "ack_us": summarize(list(self.ack_us)),
            "deadline_misses": self.deadline_misses,
            "delivery_ratio": self.delivered / self.sent if self.sent else None,
            "throughput_hz": self.delivered / elapsed,
            "sent": self.sent,
            "delivered": self.delivered,
            "skipped_frames": self.skipped_frames,
            "rss_mb": process.memory_info().rss / 1024**2,
            "cpu_percent": cpu_percent,
            "scope": "lightweight adapter / shared gateway process",
        }


sessions: dict[str, Session] = {}
runner: asyncio.Task | None = None
cpu_percent = 0.0
active_benchmarks = 0


async def run_simulations():
    global cpu_percent
    previous = time.monotonic()
    next_tick = previous
    tick = 0
    while True:
        now = time.monotonic()
        elapsed = now - previous
        previous = now
        for sid, session in list(sessions.items()):
            if now - session.touched > SESSION_TTL:
                if session.benchmark_task:
                    session.benchmark_task.cancel()
                sessions.pop(sid, None)
                continue
            start = time.perf_counter_ns()
            session.engine.tick(min(0.1, max(0.000001, elapsed)), now)
            session.loop_us.append((time.perf_counter_ns() - start) / 1000)
            session.jitter_us.append(abs(elapsed - 0.02) * 1e6)
            if elapsed > 0.025:
                session.deadline_misses += 1
            if tick % 5 == 0:
                state = session.engine.snapshot()
                if state["mode"] != session.last_mode:
                    detection = (
                        f" ({(now - session.fault_started) * 1000:.1f} ms since injection)"
                        if session.fault_started and state["mode"] == "COMMUNICATION_LOST"
                        else ""
                    )
                    session.event(
                        "safety",
                        f"{session.last_mode} → {state['mode']}: {state['reason']}{detection}",
                    )
                    session.last_mode = state["mode"]
                frame = {
                    "type": "telemetry",
                    "state": state,
                    "metrics": session.metrics(),
                    "events": list(session.events),
                    "transport": "lightweight-cpp",
                    "hz": 50,
                    "uptime": now - session.started,
                }
                session.last_frame = frame
                for queue in session.clients:
                    if queue.full():
                        queue.get_nowait()
                        session.skipped_frames += 1
                    queue.put_nowait(frame)
        if tick % 50 == 0:
            cpu_percent = process.cpu_percent()
        tick += 1
        next_tick += 0.02
        if next_tick < now:
            next_tick = now + 0.02
        await asyncio.sleep(max(0, next_tick - time.monotonic()))


@asynccontextmanager
async def lifespan(_app):
    global runner
    runner = asyncio.create_task(run_simulations())
    yield
    runner.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await runner
    tasks = []
    for session in sessions.values():
        session.engine.emergency_stop()
        if session.benchmark_task:
            session.benchmark_task.cancel()
            tasks.append(session.benchmark_task)
    await asyncio.gather(*tasks, return_exceptions=True)
    sessions.clear()


app = FastAPI(title="RoboLink Gateway", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGINS,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def guard(request: Request, call_next):
    request_id = secrets.token_hex(8)
    origin = request.headers.get("origin")
    if origin and origin not in ORIGINS:
        return Response(
            '{"detail":"origin not allowed"}',
            status_code=403,
            media_type="application/json",
        )
    length = request.headers.get("content-length", "0")
    if not length.isdigit() or int(length) > 4096:
        return Response(
            '{"detail":"request too large"}',
            status_code=413,
            media_type="application/json",
        )
    # Also bound streamed/chunked bodies rather than trusting Content-Length.
    if request.method in {"POST", "PUT", "PATCH"}:
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > 4096:
                return Response(
                    '{"detail":"request too large"}',
                    status_code=413,
                    media_type="application/json",
                )
        request._body = bytes(body)
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    log.info(
        "request",
        extra={
            "request_id": request_id,
            "method": request.method,
            "status": response.status_code,
        },
    )
    return response


def get_session(sid: str) -> Session:
    session = sessions.get(sid)
    if not session:
        raise HTTPException(404, "Session expired; reconnect to create a new simulation")
    session.touched = time.monotonic()
    now = time.monotonic()
    while session.rates and now - session.rates[0] > 1:
        session.rates.popleft()
    if len(session.rates) >= 40:
        raise HTTPException(429, "Session request rate exceeded")
    session.rates.append(now)
    return session


@app.get("/api/health")
async def health():
    return {"status": "ok", "transport": "lightweight-cpp", "sessions": len(sessions)}


@app.get("/api/ready")
async def ready():
    if runner is None or runner.done():
        raise HTTPException(503, "Simulation loop unavailable")
    return {"ready": True}


@app.post("/api/sessions", status_code=201)
async def create_session():
    if len(sessions) >= MAX_SESSIONS:
        raise HTTPException(503, "Simulator capacity reached; try again later")
    sid = secrets.token_urlsafe(32)
    session = Session()
    sessions[sid] = session
    return {"id": sid, "world": session.engine.world(), "transport": "lightweight-cpp"}


@app.delete("/api/sessions/{sid}")
async def delete_session(sid: str):
    session = get_session(sid)
    session.engine.emergency_stop()
    if session.benchmark_task:
        session.benchmark_task.cancel()
    for queue in session.clients:
        if queue.full():
            queue.get_nowait()
        queue.put_nowait({"type": "session_closed"})
    sessions.pop(sid, None)
    return {"closed": True}


@app.get("/api/sessions/{sid}/state")
async def state(sid: str):
    session = get_session(sid)
    return {
        "state": session.engine.snapshot(),
        "metrics": session.metrics(),
        "events": list(session.events),
    }


@app.post("/api/sessions/{sid}/commands")
async def command(sid: str, command: Command):
    session = get_session(sid)
    if session.pending >= 8:
        raise HTTPException(429, "Pending command queue full")
    session.pending += 1
    started = time.perf_counter_ns()
    issued = time.monotonic()
    fault = session.faults.model_copy()
    session.sent += 1
    try:
        if fault.delay_ms:
            await asyncio.sleep(fault.delay_ms / 1000)
        # A session may have been deleted while an injected delay was active.
        if sessions.get(sid) is not session:
            raise HTTPException(404, "Session closed")
        if session.random.random() < fault.drop_probability:
            session.event("transport", "Command dropped by seeded fault injector")
            return {
                "accepted": False,
                "reason": "injected_drop",
                "sequence": command.sequence,
            }
        now = time.monotonic()
        seq = max(0, command.sequence - 2) if fault.out_of_order else command.sequence
        ack = session.engine.command(
            seq,
            issued - 1 if fault.stale else issued,
            command.ttl,
            command.linear,
            command.angular,
            now,
        )
        session.delivered += 1
        if fault.duplicate:
            duplicate_ack = session.engine.command(
                seq, issued, command.ttl, command.linear, command.angular, now
            )
            session.event("transport", f"Duplicate response: {duplicate_ack['reason']}")
        session.ack_us.append((time.perf_counter_ns() - started) / 1000)
        if not ack["accepted"]:
            session.event("command", ack["reason"])
        return ack
    finally:
        session.pending -= 1


@app.post("/api/sessions/{sid}/plan")
async def plan(sid: str, prompt: Prompt):
    session = get_session(sid)
    try:
        mission = parse_mission(prompt.text)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    route = []
    if mission.target:
        from robolink_native import Point, World

        world = session.engine.world()
        target = next(s for s in world["stations"] if s["id"] == mission.target)
        state = session.engine.snapshot()
        route = [
            [p.x, p.y]
            for p in World().plan(Point(state["x"], state["y"]), Point(target["x"], target["y"]))
        ]
        if not route:
            raise HTTPException(409, "No safe route")
    return {"mission": mission.model_dump(), "path": route}


@app.post("/api/sessions/{sid}/missions")
async def mission(sid: str, mission: Mission):
    session = get_session(sid)
    if mission.action == "cancel":
        session.engine.cancel()
        session.event("mission", "Mission cancelled by operator")
        return {"accepted": True, "reason": "cancelled"}
    if not mission.target:
        raise HTTPException(422, "Navigation target required")
    ack = session.engine.navigate(mission.target, time.monotonic())
    session.event("mission", f"{mission.target}: {ack['reason']}")
    return ack


@app.post("/api/sessions/{sid}/safety/{action}")
async def safety(sid: str, action: Literal["estop", "reset", "cancel"]):
    session = get_session(sid)
    if action == "estop":
        session.engine.emergency_stop()
        accepted = True
    elif action == "cancel":
        session.engine.cancel()
        accepted = True
    else:
        accepted = session.engine.reset(time.monotonic())
    session.event("safety", f"{action}: {'accepted' if accepted else 'fresh heartbeat required'}")
    return {
        "accepted": accepted,
        "reason": action if accepted else "fresh_heartbeat_required",
    }


@app.post("/api/sessions/{sid}/faults")
async def faults(sid: str, faults: Faults):
    session = get_session(sid)
    session.faults = faults
    session.fault_started = time.monotonic()
    session.event("fault", str(faults.model_dump()))
    return faults.model_dump()


async def benchmark_job(session: Session, config: BenchmarkConfig):
    result: dict[str, Any] = {
        "id": uuid.uuid4().hex,
        "status": "running",
        "config": config.model_dump(),
        "boundary": "C++ Engine.tick via pybind11; isolated engine, scheduled by asyncio; no DDS",
        "rows": [],
    }
    session.benchmarks.appendleft(result)
    engine = Engine()
    start = time.monotonic()
    scheduled = start
    try:
        for i in range(config.samples + config.warmup):
            await asyncio.sleep(max(0, scheduled - time.monotonic()))
            now = time.monotonic()
            engine.heartbeat(now)
            if i % config.hz == 0:
                engine.navigate("dock_b", now)
            begin = time.perf_counter_ns()
            engine.tick(1 / config.hz, now)
            execution = (time.perf_counter_ns() - begin) / 1000
            if i >= config.warmup:
                result["rows"].append(
                    {
                        "sample": i - config.warmup,
                        "loop_us": execution,
                        "jitter_us": max(0, now - scheduled) * 1e6,
                    }
                )
            scheduled += 1 / config.hz
        result["status"] = "completed"
    except asyncio.CancelledError:
        result["status"] = "cancelled"
        raise
    finally:
        result["duration_s"] = time.monotonic() - start
        result["execution_us"] = summarize([r["loop_us"] for r in result["rows"]])
        result["scheduling_lateness_us"] = summarize([r["jitter_us"] for r in result["rows"]])
        session.event("benchmark", f"{result['status']}: {len(result['rows'])} measured samples")


def release_benchmark(_task):
    global active_benchmarks
    active_benchmarks -= 1


@app.post("/api/sessions/{sid}/benchmarks", status_code=202)
async def benchmark(sid: str, config: BenchmarkConfig):
    global active_benchmarks
    session = get_session(sid)
    if (session.benchmark_task and not session.benchmark_task.done()) or active_benchmarks >= 2:
        raise HTTPException(409, "Benchmark already active or global limit reached")
    active_benchmarks += 1
    session.benchmark_task = asyncio.create_task(benchmark_job(session, config))
    session.benchmark_task.add_done_callback(release_benchmark)
    return {"status": "started"}


@app.get("/api/sessions/{sid}/benchmarks")
async def benchmark_history(sid: str):
    return list(get_session(sid).benchmarks)


@app.delete("/api/sessions/{sid}/benchmarks")
async def cancel_benchmark(sid: str):
    session = get_session(sid)
    if session.benchmark_task:
        session.benchmark_task.cancel()
    return {"status": "cancellation_requested"}


@app.get("/api/sessions/{sid}/benchmarks/{bid}.csv")
async def export_csv(sid: str, bid: str):
    results = [b for b in get_session(sid).benchmarks if b["id"] == bid]
    if not results:
        raise HTTPException(404, "Benchmark not found")
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=["sample", "loop_us", "jitter_us"])
    writer.writeheader()
    writer.writerows(results[0]["rows"])
    return Response(
        stream.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=robolink-benchmark.csv"},
    )


@app.websocket("/api/sessions/{sid}/telemetry")
async def telemetry(websocket: WebSocket, sid: str):
    if websocket.headers.get("origin") and websocket.headers["origin"] not in ORIGINS:
        await websocket.close(code=1008)
        return
    session = sessions.get(sid)
    if not session or len(session.clients) >= 2:
        await websocket.close(code=1008)
        return
    await websocket.accept()
    queue: asyncio.Queue = asyncio.Queue(maxsize=1)
    session.clients.add(queue)
    session.heartbeat()

    async def send():
        while True:
            frame = await queue.get()
            await asyncio.wait_for(websocket.send_json(frame), timeout=2)
            if frame.get("type") == "session_closed":
                return

    async def receive():
        last = 0.0
        while True:
            data = await asyncio.wait_for(websocket.receive_text(), timeout=3)
            if len(data) > 128:
                return
            now = time.monotonic()
            if now - last < 0.05:
                await websocket.close(code=1008)
                return
            last = now
            if data == "heartbeat":
                session.heartbeat()

    tasks = [asyncio.create_task(send()), asyncio.create_task(receive())]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    except (TimeoutError, WebSocketDisconnect, RuntimeError):
        pass
    finally:
        session.clients.discard(queue)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if not session.clients:
            session.event(
                "transport",
                "Gateway client disconnected; heartbeat watchdog will stop motion",
            )
        with contextlib.suppress(RuntimeError, WebSocketDisconnect):
            await websocket.close()


@app.get("/api/documentation")
async def documentation():
    names = [
        "architecture.md",
        "safety.md",
        "benchmarks.md",
        "setup.md",
        "limitations.md",
    ]
    return [
        {"name": name, "text": (ROOT / "docs" / name).read_text()}
        for name in names
        if (ROOT / "docs" / name).exists()
    ]


static = ROOT / "apps" / "dashboard" / "dist"
if static.exists():
    app.mount("/", StaticFiles(directory=static, html=True), name="dashboard")
