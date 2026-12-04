#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <string>
#include <vector>

namespace robolink {
constexpr double pi = 3.14159265358979323846;
struct Point {
  double x{}, y{};
};
struct Rect {
  double x{}, y{}, w{}, h{};
  bool restricted{};
};
struct Station {
  std::string id, name;
  Point position;
};
enum class Mode { Idle, Manual, Autonomous, CommunicationLost, Fault, EmergencyStop };
std::string mode_name(Mode mode);
struct Snapshot {
  double x{}, y{}, yaw{}, linear{}, angular{}, progress{};
  Mode mode{Mode::Idle};
  std::string reason{"ready"}, mission_status{"idle"};
  std::uint64_t accepted{}, rejected{}, last_sequence{};
  std::vector<Point> path;
  std::vector<double> ranges;
};
struct Ack {
  bool accepted{};
  std::string reason;
  std::uint64_t sequence{};
};
class World {
public:
  double width{20}, height{14}, radius{0.28}, resolution{0.5};
  std::vector<Rect> obstacles{{5, 3, 2, 3, false},
                              {10, 2, 2, 4, false},
                              {5, 9, 3, 2, false},
                              {12, 9, 3, 2, false},
                              {16, 5, 2, 3, true}};
  std::vector<Station> stations{{"loading", "Loading station", {3, 2}},
                                {"dock_b", "Dock B", {18, 11.5}},
                                {"inspection", "Inspection zone", {9, 12}},
                                {"charging", "Charging station", {2, 12}}};
  bool free(Point p) const;
  bool segment_free(Point a, Point b) const;
  std::vector<Point> plan(Point start, Point goal) const;
  std::vector<double> ranges(Point p, double yaw) const;
};
// A deterministic, single-owner engine. Adapters must serialize calls.
class Engine {
public:
  explicit Engine(double heartbeat_timeout = 0.75);
  const World &world() const { return world_; }
  Snapshot snapshot() const;
  void heartbeat(double now);
  Ack command(std::uint64_t seq, double issued, double ttl, double linear, double angular,
              double now);
  Ack navigate(const std::string &target, double now);
  void cancel();
  void emergency_stop();
  bool reset(double now);
  void tick(double dt, double now);

private:
  World world_;
  Snapshot state_;
  double heartbeat_time_{-1e6}, timeout_, expires_{}, target_v_{}, target_w_{};
  std::size_t waypoint_{};
  void halt(Mode mode, const std::string &reason);
};
} // namespace robolink
