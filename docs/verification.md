# Initial verification report

Date: 5 December 2026 (Asia/Kolkata); implementation host clock 4 December UTC.

| Check | Observed result |
| --- | --- |
| C++17 build, GCC 14.2, CMake/Ninja | Pass |
| GoogleTest / CTest | 16 / 16 pass |
| Python gateway integration tests | 17 / 17 pass |
| Frontend Vitest | 4 / 4 pass |
| TypeScript production build | Pass |
| mypy services | Pass |
| ruff Python checks | Pass |
| AddressSanitizer + UndefinedBehaviorSanitizer | Same 16 C++ tests pass; detect_leaks=0 |
| npm audit --omit=dev | Zero known vulnerabilities returned at audit time |
| 10 / 50 / 100 Hz native timing | 200 real samples per rate, ten warm-up samples |
| Watchdog elapsed observations | Three actual trials stored in summary.json |
| Managed-browser mission movement | Observed AUTONOMOUS motion and changing pose |
| Managed-browser emergency stop | Observed zero velocity and latched EMERGENCY_STOP |
| Managed-browser reset / preview | Observed explicit recovery and validated preview |
| Managed-browser benchmark | Observed completed 100-row run and CSV/JSON controls |
| Playwright regression suite | Definitions included; not run locally |
| ROS Jazzy compile / DDS tests | Not run locally; requires CI/Jazzy runtime |
| Docker execution | Not run locally; Docker unavailable |
| Public Render/Vercel deployment | Not performed |

The 37 automated tests count unique C++/Python/frontend cases. Sanitizer runs repeat the C++ cases and are not counted as additional unique tests. Browser QA is observational, separate from the checked-in Playwright suite. The implementation environment uses ptrace, where LeakSanitizer exits with an unsupported-environment error; leak checking was disabled explicitly for the ASan/UBSan run, and is left enabled in ordinary CI.

CI definitions test native/gateway/dashboard/browser flows, sanitizers and actual ROS Jazzy. A workflow file is not evidence of a successful workflow run. Inspect GitHub Actions for subsequent results; update this report only with observed results.
