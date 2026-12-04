#include "robolink/engine.hpp"
#include <array>
#include <limits>
#include <queue>
#include <stdexcept>

namespace robolink {
namespace {
double distance(Point a, Point b) { return std::hypot(a.x - b.x, a.y - b.y); }
double wrap(double a) { return std::remainder(a, 2 * pi); }
double approach(double value, double goal, double step) {
  return value + std::clamp(goal - value, -step, step);
}
} // namespace
std::string mode_name(Mode m) {
  switch (m) {
  case Mode::Idle:
    return "IDLE";
  case Mode::Manual:
    return "MANUAL";
  case Mode::Autonomous:
    return "AUTONOMOUS";
  case Mode::CommunicationLost:
    return "COMMUNICATION_LOST";
  case Mode::Fault:
    return "FAULT";
  case Mode::EmergencyStop:
    return "EMERGENCY_STOP";
  }
  return "FAULT";
}
bool World::free(Point p) const {
  if (!std::isfinite(p.x) || !std::isfinite(p.y) || p.x < radius || p.y < radius ||
      p.x > width - radius || p.y > height - radius)
    return false;
  for (const auto &r : obstacles) {
    const double dx = p.x - std::clamp(p.x, r.x, r.x + r.w),
                 dy = p.y - std::clamp(p.y, r.y, r.y + r.h);
    if (dx * dx + dy * dy <= radius * radius)
      return false;
  }
  return true;
}
bool World::segment_free(Point a, Point b) const {
  const int n = std::max(1, static_cast<int>(std::ceil(distance(a, b) / 0.04)));
  for (int i = 0; i <= n; ++i) {
    const double t = static_cast<double>(i) / n;
    if (!free({a.x + t * (b.x - a.x), a.y + t * (b.y - a.y)}))
      return false;
  }
  return true;
}
std::vector<Point> World::plan(Point start, Point goal) const {
  if (!free(start) || !free(goal))
    return {};
  const int nx = static_cast<int>(width / resolution) + 1,
            ny = static_cast<int>(height / resolution) + 1, total = nx * ny;
  const auto index = [&](Point p) {
    return static_cast<int>(std::round(p.y / resolution)) * nx +
           static_cast<int>(std::round(p.x / resolution));
  };
  const auto point = [&](int i) { return Point{(i % nx) * resolution, (i / nx) * resolution}; };
  const int s = index(start), g = index(goal);
  if (!segment_free(start, point(s)) || !segment_free(point(g), goal))
    return {};
  std::vector<double> cost(total, std::numeric_limits<double>::infinity());
  std::vector<int> parent(total, -1);
  using Entry = std::pair<double, int>;
  std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> open;
  cost[s] = 0;
  open.push({distance(point(s), point(g)), s});
  std::vector<bool> closed(total, false);
  while (!open.empty()) {
    const int u = open.top().second;
    open.pop();
    if (closed[u])
      continue;
    closed[u] = true;
    if (u == g)
      break;
    const int x = u % nx, y = u / nx;
    for (auto [dx, dy] : std::array<std::pair<int, int>, 4>{{{1, 0}, {-1, 0}, {0, 1}, {0, -1}}}) {
      const int xx = x + dx, yy = y + dy;
      if (xx < 0 || xx >= nx || yy < 0 || yy >= ny)
        continue;
      const int v = yy * nx + xx;
      if (!segment_free(point(u), point(v)))
        continue;
      const double next = cost[u] + resolution;
      if (next < cost[v]) {
        cost[v] = next;
        parent[v] = u;
        open.push({next + distance(point(v), point(g)), v});
      }
    }
  }
  if (!std::isfinite(cost[g]))
    return {};
  std::vector<Point> reverse;
  for (int u = g; u != s; u = parent[u])
    reverse.push_back(point(u));
  reverse.push_back(point(s));
  std::reverse(reverse.begin(), reverse.end());
  // Visibility simplification remains collision checked against the inflated
  // map.
  std::vector<Point> path{start};
  for (std::size_t i = 0; i < reverse.size();) {
    std::size_t j = reverse.size() - 1;
    while (j > i && !segment_free(path.back(), reverse[j]))
      --j;
    if (distance(path.back(), reverse[j]) > 1e-6)
      path.push_back(reverse[j]);
    i = j + 1;
  }
  if (distance(path.back(), goal) > 1e-6)
    path.push_back(goal);
  return path;
}
std::vector<double> World::ranges(Point p, double yaw) const {
  std::vector<double> result;
  result.reserve(16);
  for (int i = 0; i < 16; ++i) {
    const double a = yaw + i * 2 * pi / 16;
    double d = 0;
    while (d < 4 && free({p.x + d * std::cos(a), p.y + d * std::sin(a)}))
      d += 0.05;
    result.push_back(std::min(4.0, d));
  }
  return result;
}
Engine::Engine(double t) : timeout_(t) {
  if (!std::isfinite(t) || t <= 0)
    throw std::invalid_argument("heartbeat timeout must be positive");
  state_.x = 2;
  state_.y = 2;
}
Snapshot Engine::snapshot() const {
  auto s = state_;
  s.ranges = world_.ranges({s.x, s.y}, s.yaw);
  return s;
}
void Engine::heartbeat(double now) {
  if (std::isfinite(now) && now >= heartbeat_time_)
    heartbeat_time_ = now;
}
void Engine::halt(Mode m, const std::string &why) {
  if (state_.mode == Mode::Autonomous)
    state_.mission_status = "interrupted";
  state_.mode = m;
  state_.reason = why;
  state_.linear = state_.angular = target_v_ = target_w_ = 0;
}
Ack Engine::command(std::uint64_t seq, double issued, double ttl, double v, double w, double now) {
  auto reject = [&](const std::string &why) {
    ++state_.rejected;
    return Ack{false, why, seq};
  };
  if (!std::isfinite(v) || !std::isfinite(w) || std::abs(v) > 1.2 || std::abs(w) > 2.0)
    return reject("invalid_velocity");
  if (!std::isfinite(issued) || !std::isfinite(ttl) || ttl <= 0 || ttl > 0.5 ||
      !std::isfinite(now) || issued > now + 0.01 || now >= issued + ttl)
    return reject("expired_command");
  if (seq <= state_.last_sequence)
    return reject("duplicate_or_out_of_order");
  if (state_.mode == Mode::EmergencyStop || state_.mode == Mode::CommunicationLost ||
      state_.mode == Mode::Fault)
    return reject("reset_required");
  if (now - heartbeat_time_ > timeout_)
    return reject("heartbeat_required");
  if (state_.mode == Mode::Autonomous)
    state_.mission_status = "cancelled";
  state_.path.clear();
  state_.progress = 0;
  state_.last_sequence = seq;
  ++state_.accepted;
  state_.mode = Mode::Manual;
  state_.reason = "command_accepted";
  expires_ = issued + ttl;
  target_v_ = v;
  target_w_ = w;
  return {true, "accepted", seq};
}
Ack Engine::navigate(const std::string &target, double now) {
  if (state_.mode == Mode::EmergencyStop || state_.mode == Mode::CommunicationLost ||
      state_.mode == Mode::Fault)
    return {false, "reset_required", 0};
  if (!std::isfinite(now) || now - heartbeat_time_ > timeout_)
    return {false, "heartbeat_required", 0};
  const auto it = std::find_if(world_.stations.begin(), world_.stations.end(),
                               [&](const auto &s) { return s.id == target; });
  if (it == world_.stations.end())
    return {false, "unknown_station", 0};
  auto path = world_.plan({state_.x, state_.y}, it->position);
  if (path.empty())
    return {false, "blocked_path", 0};
  state_.path = std::move(path);
  waypoint_ = 1;
  state_.progress = 0;
  state_.mission_status = "running";
  state_.mode = Mode::Autonomous;
  state_.reason = "mission_started";
  return {true, "accepted", 0};
}
void Engine::cancel() {
  if (state_.mode == Mode::Autonomous || state_.mode == Mode::Manual) {
    halt(Mode::Idle, "cancelled");
    state_.mission_status = "cancelled";
  }
  state_.path.clear();
}
void Engine::emergency_stop() { halt(Mode::EmergencyStop, "operator_estop"); }
bool Engine::reset(double now) {
  if (!std::isfinite(now) || now - heartbeat_time_ > timeout_ || now < heartbeat_time_ ||
      !world_.free({state_.x, state_.y}))
    return false;
  halt(Mode::Idle, "explicit_reset");
  state_.path.clear();
  state_.mission_status = "idle";
  state_.progress = 0;
  return true;
}
void Engine::tick(double dt, double now) {
  if (!std::isfinite(dt) || dt <= 0 || dt > 0.1 || !std::isfinite(now)) {
    if (state_.mode != Mode::EmergencyStop)
      halt(Mode::Fault, "invalid_tick");
    return;
  }
  if (state_.mode == Mode::EmergencyStop || state_.mode == Mode::Fault ||
      state_.mode == Mode::CommunicationLost)
    return;
  if (now - heartbeat_time_ > timeout_) {
    halt(Mode::CommunicationLost, "heartbeat_timeout");
    return;
  }
  if (state_.mode == Mode::Manual && now >= expires_) {
    halt(Mode::Idle, "command_expired");
    return;
  }
  if (state_.mode == Mode::Autonomous) {
    while (waypoint_ < state_.path.size() &&
           distance({state_.x, state_.y}, state_.path[waypoint_]) < 0.16)
      ++waypoint_;
    if (waypoint_ >= state_.path.size()) {
      halt(Mode::Idle, "mission_complete");
      state_.mission_status = "completed";
      state_.progress = 1;
      return;
    }
    const Point p = state_.path[waypoint_];
    const double d = distance({state_.x, state_.y}, p),
                 error = wrap(std::atan2(p.y - state_.y, p.x - state_.x) - state_.yaw);
    target_w_ = std::clamp(2.8 * error, -2.0, 2.0);
    target_v_ = std::abs(error) > 0.4 ? 0 : std::min(0.9, 1.2 * d);
    state_.progress =
        static_cast<double>(waypoint_ - 1) / std::max<std::size_t>(1, state_.path.size() - 1);
  }
  if (state_.mode == Mode::Idle) {
    state_.linear = state_.angular = 0;
    return;
  }
  state_.linear = approach(state_.linear, target_v_, 1.2 * dt);
  state_.angular = approach(state_.angular, target_w_, 4 * dt);
  const double mid = state_.yaw + state_.angular * dt / 2;
  const Point next{state_.x + state_.linear * std::cos(mid) * dt,
                   state_.y + state_.linear * std::sin(mid) * dt};
  if (!world_.segment_free({state_.x, state_.y}, next)) {
    halt(Mode::Fault, "collision_prevented");
    return;
  }
  state_.x = next.x;
  state_.y = next.y;
  state_.yaw = wrap(state_.yaw + state_.angular * dt);
}
} // namespace robolink
