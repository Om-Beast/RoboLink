# Getting started

## Lightweight local mode (verified)

Requirements: Python 3.12, Node 22+, GCC with C++17, CMake 3.20+, make or Ninja. On WSL Ubuntu:

```bash
sudo apt update
sudo apt install -y build-essential cmake ninja-build python3-venv git
 git clone https://github.com/Om-Beast/RoboLink.git
cd RoboLink
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2
cd apps/dashboard
npm ci
npm run build
cd ../..
PYTHONPATH=build:. python3 -m uvicorn services.gateway.app:app --host 127.0.0.1 --port 8000 --workers 1 --ws-max-size 1024 --no-access-log
```

Open http://localhost:8000. The gateway serves the production dashboard. For development, run the gateway and `npm run dev` inside apps/dashboard in a second terminal; Vite proxies /api including WebSockets.

PowerShell on the Windows host:

```powershell
wsl --status
wsl -d Ubuntu
```

Run the WSL commands above from the Linux prompt. Keep source under ~/RoboLink, rather than /mnt/c, for faster builds. No GPU, Gazebo or paid AI key is required. Build parallelism is limited to two for a roughly 3 GB WSL memory budget.

## Docker

```powershell
docker compose up --build demo
```

Open http://localhost:8000. The image builds the same C++ source and React app, then runs as a non-root user. Docker is validated through the image-build/smoke job described in verification.md; it is not installed in the local implementation workspace.

## ROS 2 Jazzy, Ubuntu 24.04

Use the official Jazzy installation instructions: https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html . Do not install Ubuntu binary packages on Debian 13.

```bash
docker compose --profile ros build ros
docker compose --profile ros up ros
# From a second terminal, get a shell inside that container:
docker compose exec ros bash
source /opt/ros/jazzy/setup.bash
source /app/ros2_ws/install/setup.bash
export PYTHONPATH=/app:${PYTHONPATH:-}
ros2 topic list
ros2 topic echo /state
```

Build from a Jazzy-equipped local checkout:

```bash
source /opt/ros/jazzy/setup.bash
# Install current gateway dependencies alongside the ROS system packages.
python3 -m venv --system-site-packages /tmp/robolink-ros-venv
/tmp/robolink-ros-venv/bin/pip install --ignore-installed -r requirements.txt
export PYTHONPATH="$PWD:/tmp/robolink-ros-venv/lib/python3.12/site-packages:${PYTHONPATH:-}"
cd ros2_ws
colcon build --parallel-workers 2 --cmake-args -DCMAKE_BUILD_TYPE=Release
source install/setup.bash
ros2 launch robolink_bringup warehouse.launch.py reliable:=true control_hz:=50
```

The engineering API is loopback-only on port 8001 **inside the ROS container**. Keep a WebSocket connection to /engineering/telemetry sending `heartbeat` at 4 Hz, then POST /engineering/safety/reset and POST /engineering/missions with `{"station":"loading"}`. ROS CLI can supply heartbeat instead:

```bash
ros2 topic pub -r 4 /heartbeat std_msgs/msg/Empty '{}'
# Another terminal:
ros2 service call /safety robolink_interfaces/srv/Safety '{action: reset}'
ros2 action send_goal --feedback /navigate robolink_interfaces/action/Navigate '{station: loading}'
```

The ROS CLI planner also needs this external heartbeat. It does not generate a heartbeat that could silently defeat an operator watchdog.

## Tests and checks

```bash
make test
ruff check services tests/integration scripts benchmarks/scripts ros2_ws/src
mypy services
make sanitize
cd apps/dashboard
npm run build
npm test
npx playwright install --with-deps chromium
npm run e2e
```

In the ROS environment, from ros2_ws:

```bash
colcon test --event-handlers console_direct+
colcon test-result --verbose
```

## Cloud deployment

Preferred small deployment: one Docker web service serves both UI and API. Import the repository into Render, choose Docker/free, set health path /api/ready, and set ALLOWED_ORIGINS to the exact HTTPS origin Render assigns. Keep one worker/instance because session engines are process-local. render.yaml is supplied. The host supplies PORT. HTTPS page connections become WSS automatically.

Optional separate Vercel dashboard: choose apps/dashboard as project root, set VITE_API_URL to the HTTPS gateway origin, and add the exact Vercel origin to the gateway ALLOWED_ORIGINS. The backend remains a Docker service; a static frontend host cannot execute the native controller.

Free Render services can cold-start after inactivity and have ephemeral storage. WebSockets can disconnect during deployments; the client reconnects with backoff and requires explicit safety recovery. Hosting references: https://render.com/docs/free and https://render.com/docs/websocket . No public deployment URL has been verified in this initial delivery.
