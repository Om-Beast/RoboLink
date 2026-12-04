# Safety and reliability

Research/portfolio simulator only. Do not connect it to physical robot actuators. It is not a certified safety controller and makes no hard real-time guarantee.

| Current mode | Trigger | Result |
| --- | --- | --- |
| IDLE / MANUAL / AUTONOMOUS | Valid manual command | MANUAL; existing navigation is cancelled |
| IDLE / MANUAL / AUTONOMOUS | Approved station mission | AUTONOMOUS; bounded route planning |
| MANUAL | Command TTL elapsed | IDLE; zero velocity |
| Active or IDLE | No heartbeat for >750 ms | COMMUNICATION_LOST; zero velocity, mission interrupted |
| Any | Emergency stop | EMERGENCY_STOP, latched |
| Motion | Proposed segment intersects obstacle/boundary | FAULT; zero velocity |
| Any except EMERGENCY_STOP | Invalid tick | FAULT |
| MANUAL / AUTONOMOUS | Cancel | IDLE; motion zeroed, mission cancelled |
| FAULT / COMMUNICATION_LOST / EMERGENCY_STOP | Explicit reset with fresh heartbeat and valid pose | IDLE; route cleared |

Emergency stop survives heartbeat receipt, cancel, invalid ticks and command submission. Reset never resumes a previous mission. Sequence numbers remain monotonic after reset. Browser reconnection refreshes heartbeat only; it does not clear safety latches.

Safety halts zero velocity immediately, whereas ordinary commanded changes respect acceleration constraints. The model has no physical inertia after an emergency stop. Real motors, stopping distances and certified redundant E-stops need separate engineering.

The dead-man mechanism refreshes manual commands every 120 ms while held, with a 300 ms TTL. Release, pointer cancellation, keyboard release, window blur and hidden-document events stop refreshing. A zero-velocity command requests normal braking; expiry is the final guard when the network cannot deliver it.

The browser sends heartbeat every 250 ms. Disconnection stops heartbeat refresh and the C++ watchdog responds on a subsequent tick. If the whole process or event loop stalls, that process cannot enforce a physical stop. A physical robot would need an independent MCU watchdog.

## Fault injector

- Command delay 0..1,200 ms; age is preserved before entering C++.
- Seeded command loss probability 0..1 (seed 17).
- Duplicate delivery attempts the same sequence twice.
- Reordering subtracts two from the sequence. Test after at least one accepted command.
- Stale delivery adds one second of command age.
- Heartbeat suppression drops refreshes even while the socket stays open.
- Telemetry disconnect exercises actual reconnect and missing heartbeat behavior.

Command faults apply to the manual adapter, not DDS packets or autonomous mission traffic. Injection and safety transitions are timestamped in a bounded event timeline. Detection time is observed, never generated as a fake statistic. No automatic recovery benchmark is claimed.

## Restart

All sessions are ephemeral. A gateway/controller restart creates new engines at the documented initial pose with no active mission. Unknown session capabilities receive 404 and the browser creates a new session. The ROS controller starts without a heartbeat and fails closed until an operator provides heartbeat/reset.
