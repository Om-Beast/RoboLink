"""Local-only ROS engineering gateway. ROS executor and ASGI loop share immutable snapshots.

The public session dashboard uses the native adapter. This bridge exposes a separate
single-robot engineering API on loopback; do not publish this port.
"""

import asyncio
import contextlib
import json
import threading
import time
from contextlib import asynccontextmanager

import rclpy
import uvicorn
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ConfigDict, Field
from rclpy.action import ActionClient
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from robolink_interfaces.action import Navigate
from robolink_interfaces.msg import MoveCommand, RobotState
from robolink_interfaces.srv import Safety
from rosidl_runtime_py.convert import message_to_ordereddict
from std_msgs.msg import Empty


class Bridge(Node):
    def __init__(self):
        super().__init__("robolink_bridge")
        self.lock = threading.Lock()
        self.snapshot = None
        self.last_heartbeat = 0.0
        self.goal = None
        self.command_pub = self.create_publisher(MoveCommand, "commands", 10)
        self.heartbeat_pub = self.create_publisher(Empty, "heartbeat", 10)
        self.state_sub = self.create_subscription(
            RobotState,
            "state",
            self.on_state,
            QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT),
        )
        self.safety = self.create_client(Safety, "safety")
        self.navigation = ActionClient(self, Navigate, "navigate")
        self.heartbeat_timer = self.create_timer(0.1, self.publish_heartbeat)

    def on_state(self, message):
        snapshot = dict(message_to_ordereddict(message))
        with self.lock:
            self.snapshot = snapshot

    def publish_heartbeat(self):
        with self.lock:
            fresh = time.monotonic() - self.last_heartbeat < 0.5
        if fresh:
            self.heartbeat_pub.publish(Empty())


async def await_ros(future, timeout=3.0):
    async def wait():
        while not future.done():
            await asyncio.sleep(0.005)
        exception = future.exception()
        if exception:
            raise HTTPException(503, str(exception))
        return future.result()

    try:
        return await asyncio.wait_for(wait(), timeout)
    except TimeoutError as exc:
        raise HTTPException(504, "ROS request timed out") from exc


class Velocity(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    sequence: int = Field(ge=1, le=2**53 - 1)
    linear: float = Field(ge=-1.2, le=1.2)
    angular: float = Field(ge=-2, le=2)
    ttl: float = Field(default=0.3, gt=0, le=0.5)


class Destination(BaseModel):
    model_config = ConfigDict(extra="forbid")
    station: str = Field(pattern="^(loading|dock_b|inspection|charging)$")


def main():
    rclpy.init()
    node = Bridge()
    executor = SingleThreadedExecutor()
    executor.add_node(node)
    thread = threading.Thread(target=executor.spin, daemon=True)
    thread.start()

    @asynccontextmanager
    async def lifespan(_):
        yield
        executor.shutdown()
        thread.join(timeout=3)
        node.destroy_node()
        rclpy.shutdown()

    app = FastAPI(title="RoboLink local ROS engineering bridge", lifespan=lifespan)

    @app.get("/engineering/health")
    async def health():
        with node.lock:
            ready = node.snapshot is not None
        return {"transport": "ros2", "state_received": ready}

    @app.get("/engineering/state")
    async def state():
        with node.lock:
            snapshot = node.snapshot
        if snapshot is None:
            raise HTTPException(503, "No ROS state received")
        return snapshot

    @app.post("/engineering/commands", status_code=202)
    async def command(body: Velocity):
        message = MoveCommand()
        message.stamp = node.get_clock().now().to_msg()
        message.sequence = body.sequence
        message.ttl = body.ttl
        message.linear = body.linear
        message.angular = body.angular
        node.command_pub.publish(message)
        return {
            "published": True,
            "sequence": body.sequence,
            "acknowledgement": "Inspect RobotState.last_sequence, accepted and rejected",
        }

    @app.post("/engineering/safety/{action}")
    async def safety(action: str):
        if action not in {"estop", "reset", "cancel"}:
            raise HTTPException(422, "Unknown safety action")
        if not node.safety.service_is_ready():
            raise HTTPException(503, "ROS safety service unavailable")
        result = await await_ros(node.safety.call_async(Safety.Request(action=action)))
        return {"accepted": result.accepted, "reason": result.reason}

    @app.post("/engineering/missions")
    async def mission(body: Destination):
        if not node.navigation.server_is_ready():
            raise HTTPException(503, "ROS navigation action unavailable")
        goal = await await_ros(node.navigation.send_goal_async(Navigate.Goal(station=body.station)))
        with node.lock:
            node.goal = goal
        return {"accepted": goal.accepted}

    @app.delete("/engineering/missions")
    async def cancel():
        with node.lock:
            goal = node.goal
        if goal is None or not goal.accepted:
            raise HTTPException(409, "No accepted navigation goal")
        result = await await_ros(goal.cancel_goal_async())
        return {"cancellation_requested": bool(result.goals_canceling)}

    @app.websocket("/engineering/telemetry")
    async def telemetry(ws: WebSocket):
        origin = ws.headers.get("origin")
        if origin and origin not in {"http://localhost:8001", "http://127.0.0.1:8001"}:
            await ws.close(code=1008)
            return
        await ws.accept()

        async def receive():
            while True:
                value = await asyncio.wait_for(ws.receive_text(), 2)
                if value != "heartbeat":
                    return
                with node.lock:
                    node.last_heartbeat = time.monotonic()
                await asyncio.sleep(0.05)

        async def send():
            while True:
                with node.lock:
                    snapshot = node.snapshot
                if snapshot:
                    await asyncio.wait_for(ws.send_text(json.dumps(snapshot)), 2)
                await asyncio.sleep(0.1)

        tasks = [asyncio.create_task(receive()), asyncio.create_task(send())]
        try:
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
        except (TimeoutError, WebSocketDisconnect):
            pass
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            with contextlib.suppress(RuntimeError):
                await ws.close()

    uvicorn.run(app, host="127.0.0.1", port=8001, access_log=False, ws_max_size=1024)
