#include "robolink/engine.hpp"
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
namespace py = pybind11;
using namespace robolink;
using namespace pybind11::literals;
PYBIND11_MODULE(robolink_native, m) {
  py::class_<Point>(m, "Point")
      .def(py::init<double, double>())
      .def_readwrite("x", &Point::x)
      .def_readwrite("y", &Point::y);
  py::class_<World>(m, "World")
      .def(py::init<>())
      .def("free", &World::free)
      .def("plan", &World::plan);
  py::class_<Engine>(m, "Engine")
      .def(py::init<double>(), py::arg("heartbeat_timeout") = 0.75)
      .def("heartbeat", &Engine::heartbeat)
      .def("tick", &Engine::tick)
      .def("cancel", &Engine::cancel)
      .def("emergency_stop", &Engine::emergency_stop)
      .def("reset", &Engine::reset)
      .def("command",
           [](Engine &e, std::uint64_t seq, double issued, double ttl, double v, double w,
              double now) {
             auto a = e.command(seq, issued, ttl, v, w, now);
             return py::dict("accepted"_a = a.accepted, "reason"_a = a.reason,
                             "sequence"_a = a.sequence);
           })
      .def("navigate",
           [](Engine &e, const std::string &target, double now) {
             auto a = e.navigate(target, now);
             return py::dict("accepted"_a = a.accepted, "reason"_a = a.reason);
           })
      .def("snapshot",
           [](const Engine &e) {
             auto s = e.snapshot();
             py::list path;
             for (auto p : s.path)
               path.append(py::make_tuple(p.x, p.y));
             return py::dict("x"_a = s.x, "y"_a = s.y, "yaw"_a = s.yaw, "linear"_a = s.linear,
                             "angular"_a = s.angular, "mode"_a = mode_name(s.mode),
                             "reason"_a = s.reason, "mission_status"_a = s.mission_status,
                             "progress"_a = s.progress, "accepted"_a = s.accepted,
                             "rejected"_a = s.rejected, "last_sequence"_a = s.last_sequence,
                             "path"_a = path, "ranges"_a = s.ranges);
           })
      .def("world", [](const Engine &e) {
        const auto &w = e.world();
        py::list rects, stations;
        for (auto r : w.obstacles)
          rects.append(py::dict("x"_a = r.x, "y"_a = r.y, "w"_a = r.w, "h"_a = r.h,
                                "restricted"_a = r.restricted));
        for (auto s : w.stations)
          stations.append(py::dict("id"_a = s.id, "name"_a = s.name, "x"_a = s.position.x,
                                   "y"_a = s.position.y));
        return py::dict("width"_a = w.width, "height"_a = w.height, "radius"_a = w.radius,
                        "obstacles"_a = rects, "stations"_a = stations);
      });
}
