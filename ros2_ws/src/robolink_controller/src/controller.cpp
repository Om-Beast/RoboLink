#include "robolink/engine.hpp"
#include <chrono>
#include <mutex>
#include <rclcpp/rclcpp.hpp>
#include <rclcpp_action/rclcpp_action.hpp>
#include <robolink_interfaces/action/navigate.hpp>
#include <robolink_interfaces/msg/move_command.hpp>
#include <robolink_interfaces/msg/robot_state.hpp>
#include <robolink_interfaces/srv/safety.hpp>
#include <std_msgs/msg/empty.hpp>

class Controller : public rclcpp::Node {
  using Nav = robolink_interfaces::action::Navigate;
  using Goal = rclcpp_action::ServerGoalHandle<Nav>;
  using State = robolink_interfaces::msg::RobotState;
  robolink::Engine engine_;
  std::mutex mutex_;
  std::shared_ptr<Goal> goal_;
  rclcpp::Publisher<State>::SharedPtr state_;
  rclcpp::Subscription<robolink_interfaces::msg::MoveCommand>::SharedPtr commands_;
  rclcpp::Subscription<std_msgs::msg::Empty>::SharedPtr heartbeat_;
  rclcpp::Service<robolink_interfaces::srv::Safety>::SharedPtr safety_;
  rclcpp_action::Server<Nav>::SharedPtr navigation_;
  rclcpp::TimerBase::SharedPtr timer_;
  double last_{};
  static double steady() {
    return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch())
        .count();
  }

public:
  Controller() : Node("robolink_controller") {
    const auto hz = declare_parameter<int>("control_hz", 50);
    if (hz < 10 || hz > 100)
      throw std::invalid_argument("control_hz must be 10..100");
    const auto reliable = declare_parameter<bool>("reliable", true);
    const auto depth = declare_parameter<int>("history_depth", 10);
    if (depth < 1 || depth > 100)
      throw std::invalid_argument("history_depth must be 1..100");
    auto qos = rclcpp::QoS(rclcpp::KeepLast(depth));
    if (reliable)
      qos.reliable();
    else
      qos.best_effort();
    // Offered deadline matches the timer's nominal state publication period
    // with margin.
    qos.deadline(rclcpp::Duration::from_seconds(2.0 / hz));
    qos.liveliness(RMW_QOS_POLICY_LIVELINESS_AUTOMATIC);
    qos.liveliness_lease_duration(rclcpp::Duration::from_seconds(1.0));
    state_ = create_publisher<State>("state", qos);
    commands_ = create_subscription<robolink_interfaces::msg::MoveCommand>(
        "commands", rclcpp::QoS(10).reliable(),
        [this](robolink_interfaces::msg::MoveCommand::ConstSharedPtr msg) {
          std::lock_guard<std::mutex> guard(mutex_);
          const double age = (now() - rclcpp::Time(msg->stamp)).seconds(), t = steady();
          auto ack =
              engine_.command(msg->sequence, t - age, msg->ttl, msg->linear, msg->angular, t);
          if (!ack.accepted)
            RCLCPP_WARN(get_logger(), "command rejected: %s", ack.reason.c_str());
        });
    heartbeat_ = create_subscription<std_msgs::msg::Empty>(
        "heartbeat", 10, [this](std_msgs::msg::Empty::ConstSharedPtr) {
          std::lock_guard<std::mutex> guard(mutex_);
          engine_.heartbeat(steady());
        });
    safety_ = create_service<robolink_interfaces::srv::Safety>(
        "safety", [this](const std::shared_ptr<robolink_interfaces::srv::Safety::Request> request,
                         std::shared_ptr<robolink_interfaces::srv::Safety::Response> response) {
          std::lock_guard<std::mutex> guard(mutex_);
          response->accepted = true;
          if (request->action == "estop")
            engine_.emergency_stop();
          else if (request->action == "cancel")
            engine_.cancel();
          else if (request->action == "reset")
            response->accepted = engine_.reset(steady());
          else
            response->accepted = false;
          response->reason = response->accepted ? request->action : "invalid_action_or_heartbeat";
        });
    navigation_ = rclcpp_action::create_server<Nav>(
        this, "navigate",
        [this](const rclcpp_action::GoalUUID &, std::shared_ptr<const Nav::Goal> request) {
          std::lock_guard<std::mutex> guard(mutex_);
          bool known = false;
          for (const auto &station : engine_.world().stations)
            known |= station.id == request->station;
          return !goal_ && known ? rclcpp_action::GoalResponse::ACCEPT_AND_EXECUTE
                                 : rclcpp_action::GoalResponse::REJECT;
        },
        [](std::shared_ptr<Goal>) { return rclcpp_action::CancelResponse::ACCEPT; },
        [this](std::shared_ptr<Goal> handle) {
          std::lock_guard<std::mutex> guard(mutex_);
          auto ack = engine_.navigate(handle->get_goal()->station, steady());
          if (!ack.accepted) {
            auto result = std::make_shared<Nav::Result>();
            result->success = false;
            result->reason = ack.reason;
            handle->abort(result);
          } else
            goal_ = handle;
        });
    last_ = steady();
    timer_ =
        create_wall_timer(std::chrono::nanoseconds(static_cast<long long>(1e9 / hz)), [this]() {
          State msg;
          {
            std::lock_guard<std::mutex> guard(mutex_);
            const double t = steady(), dt = std::min(.1, std::max(.000001, t - last_));
            last_ = t;
            const auto start = std::chrono::steady_clock::now();
            engine_.tick(dt, t);
            msg.execution_us =
                std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - start)
                    .count();
            auto s = engine_.snapshot();
            msg.header.stamp = now();
            msg.header.frame_id = "map";
            msg.x = s.x;
            msg.y = s.y;
            msg.yaw = s.yaw;
            msg.linear = s.linear;
            msg.angular = s.angular;
            msg.mode = robolink::mode_name(s.mode);
            msg.reason = s.reason;
            msg.mission_status = s.mission_status;
            msg.progress = s.progress;
            msg.last_sequence = s.last_sequence;
            msg.accepted = s.accepted;
            msg.rejected = s.rejected;
            msg.ranges = s.ranges;
            for (const auto &p : s.path) {
              geometry_msgs::msg::Point point;
              point.x = p.x;
              point.y = p.y;
              msg.path.push_back(point);
            }
            if (goal_) {
              auto result = std::make_shared<Nav::Result>();
              result->success = s.mission_status == "completed";
              result->reason = s.reason;
              if (goal_->is_canceling()) {
                engine_.cancel();
                result->success = false;
                result->reason = "cancelled";
                goal_->canceled(result);
                goal_.reset();
              } else if (s.mission_status == "completed") {
                goal_->succeed(result);
                goal_.reset();
              } else if (s.mode != robolink::Mode::Autonomous) {
                goal_->abort(result);
                goal_.reset();
              } else {
                auto feedback = std::make_shared<Nav::Feedback>();
                feedback->progress = s.progress;
                feedback->x = s.x;
                feedback->y = s.y;
                feedback->mode = msg.mode;
                goal_->publish_feedback(feedback);
              }
            }
          }
          state_->publish(msg);
        });
  }
};
int main(int argc, char **argv) {
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<Controller>());
  rclcpp::shutdown();
}
