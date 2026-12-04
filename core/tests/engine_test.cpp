#include "robolink/engine.hpp"
#include <gtest/gtest.h>
#include <limits>
using namespace robolink;
TEST(Kinematics, ForwardAndAccelerationBounded) {
  Engine e;
  e.heartbeat(0);
  ASSERT_TRUE(e.command(1, 0, .5, 1, 0, 0).accepted);
  e.tick(.1, .1);
  auto s = e.snapshot();
  EXPECT_NEAR(s.linear, .12, 1e-9);
  EXPECT_NEAR(s.x, 2.012, 1e-9);
  EXPECT_NEAR(s.y, 2, 1e-9);
}
TEST(Kinematics, Rotation) {
  Engine e;
  e.heartbeat(0);
  e.command(1, 0, .5, 0, 2, 0);
  e.tick(.1, .1);
  EXPECT_NEAR(e.snapshot().yaw, .04, 1e-9);
}
TEST(Commands, InvalidVelocities) {
  Engine e;
  e.heartbeat(0);
  for (double v :
       {2., std::numeric_limits<double>::quiet_NaN(), std::numeric_limits<double>::infinity()})
    EXPECT_FALSE(e.command(1, 0, .5, v, 0, 0).accepted);
}
TEST(Commands, ExpiredAndFuture) {
  Engine e;
  e.heartbeat(1);
  EXPECT_FALSE(e.command(1, 0, .5, 1, 0, 1).accepted);
  EXPECT_FALSE(e.command(1, 2, .5, 1, 0, 1).accepted);
  EXPECT_FALSE(e.command(1, 1, 3, 1, 0, 1).accepted);
}
TEST(Commands, DuplicateAndOutOfOrder) {
  Engine e;
  e.heartbeat(0);
  EXPECT_TRUE(e.command(3, 0, .5, 1, 0, 0).accepted);
  EXPECT_FALSE(e.command(3, 0, .5, 1, 0, 0).accepted);
  EXPECT_FALSE(e.command(2, 0, .5, 1, 0, 0).accepted);
  EXPECT_EQ(e.snapshot().rejected, 2);
}
TEST(Safety, ManualDeadman) {
  Engine e;
  e.heartbeat(0);
  e.command(1, 0, .2, 1, 0, 0);
  e.tick(.1, .1);
  e.tick(.1, .2);
  EXPECT_EQ(e.snapshot().mode, Mode::Idle);
  EXPECT_EQ(e.snapshot().linear, 0);
}
TEST(Safety, LostHeartbeatLatches) {
  Engine e;
  e.heartbeat(0);
  e.navigate("dock_b", 0);
  e.tick(.1, .8);
  EXPECT_EQ(e.snapshot().mode, Mode::CommunicationLost);
  e.heartbeat(.8);
  EXPECT_FALSE(e.navigate("loading", .8).accepted);
  EXPECT_TRUE(e.reset(.8));
  EXPECT_EQ(e.snapshot().mode, Mode::Idle);
  EXPECT_EQ(e.snapshot().mission_status, "idle");
}
TEST(Safety, EstopCannotBeCancelledOrClearedByHeartbeat) {
  Engine e;
  e.heartbeat(0);
  e.emergency_stop();
  e.cancel();
  e.heartbeat(.1);
  e.tick(.1, .1);
  EXPECT_EQ(e.snapshot().mode, Mode::EmergencyStop);
  EXPECT_FALSE(e.command(1, .1, .5, 1, 0, .1).accepted);
  EXPECT_TRUE(e.reset(.1));
}
TEST(Safety, ResetRequiresFreshHeartbeat) {
  Engine e;
  e.emergency_stop();
  EXPECT_FALSE(e.reset(2));
  e.heartbeat(2);
  EXPECT_TRUE(e.reset(2));
}
TEST(Safety, InvalidTickFailsClosed) {
  Engine e;
  e.tick(.5, 0);
  EXPECT_EQ(e.snapshot().mode, Mode::Fault);
}
TEST(Safety, InvalidTickPreservesEstop) {
  Engine e;
  e.emergency_stop();
  e.tick(.5, 0);
  EXPECT_EQ(e.snapshot().mode, Mode::EmergencyStop);
}
TEST(Safety, CollisionPrevention) {
  Engine e;
  for (int i = 0; i < 2000; ++i) {
    double t = i * .02;
    e.heartbeat(t);
    e.command(i + 1, t, .2, 1.2, 0, t);
    e.tick(.02, t);
  }
  EXPECT_LT(e.snapshot().x, 19.72);
  EXPECT_TRUE(e.world().free({e.snapshot().x, e.snapshot().y}));
  EXPECT_EQ(e.snapshot().mode, Mode::Fault);
}
TEST(Planning, InflatedObstaclesAndRestrictedZones) {
  World w;
  EXPECT_FALSE(w.free({5, 3}));
  EXPECT_FALSE(w.free({16.5, 6}));
  EXPECT_FALSE(w.free({-.1, 2}));
  EXPECT_TRUE(w.plan({2, 2}, {6, 4}).empty());
}
TEST(Planning, RouteIsCollisionFree) {
  World w;
  for (const auto &s : w.stations) {
    auto p = w.plan({2, 2}, s.position);
    ASSERT_FALSE(p.empty());
    for (std::size_t i = 1; i < p.size(); ++i)
      EXPECT_TRUE(w.segment_free(p[i - 1], p[i]));
  }
}
TEST(Planning, EveryStationCompletes) {
  for (const auto &target : World().stations) {
    Engine e;
    e.heartbeat(0);
    ASSERT_TRUE(e.navigate(target.id, 0).accepted);
    for (int i = 0; i < 20000 && e.snapshot().mode == Mode::Autonomous; ++i) {
      double t = i * .02;
      e.heartbeat(t);
      e.tick(.02, t);
    }
    auto s = e.snapshot();
    EXPECT_EQ(s.mission_status, "completed") << target.id << " " << s.reason;
    EXPECT_LT(std::hypot(s.x - target.position.x, s.y - target.position.y), .18);
  }
}
TEST(Missions, CancelAndUnknownTarget) {
  Engine e;
  e.heartbeat(0);
  EXPECT_FALSE(e.navigate("unknown", 0).accepted);
  e.navigate("loading", 0);
  e.cancel();
  EXPECT_EQ(e.snapshot().mission_status, "cancelled");
  EXPECT_EQ(e.snapshot().linear, 0);
}
