import React, { useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowDown,
  ArrowLeft,
  ArrowRight,
  ArrowUp,
  BookOpen,
  Boxes,
  CheckCircle2,
  ChevronRight,
  CircleDot,
  CircuitBoard,
  Code2,
  Command,
  FlaskConical,
  Focus,
  GitBranch,
  Layers3,
  Link2,
  MapPin,
  Pause,
  Play,
  Radio,
  RotateCcw,
  ScanLine,
  ShieldAlert,
  Square,
  Terminal,
  Unplug,
  Wifi,
  Zap,
} from "lucide-react";
import {
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useRobot } from "./useRobot";
import { cleanFaults, fmt } from "./types";
import type { Faults, Frame, Mission, Point, World } from "./types";
import "./style.css";
type RobotHook = ReturnType<typeof useRobot>;
const pages = [
  ["Mission control", Focus],
  ["Robot controls", Command],
  ["Physical AI console", Terminal],
  ["Performance lab", Activity],
  ["Fault injection", FlaskConical],
  ["System architecture", GitBranch],
  ["Documentation", BookOpen],
] as const;
function Badge({
  children,
  tone = "cyan",
}: {
  children: React.ReactNode;
  tone?: string;
}) {
  return <span className={`badge ${tone}`}>{children}</span>;
}
function Panel({
  title,
  icon: Icon,
  children,
  extra,
}: {
  title: string;
  icon: typeof Activity;
  children: React.ReactNode;
  extra?: React.ReactNode;
}) {
  return (
    <section className="panel">
      <header className="panel-head">
        <span>
          <Icon size={16} />
          {title}
        </span>
        <div>{extra}</div>
      </header>
      {children}
    </section>
  );
}
function Metric({
  label,
  value,
  unit,
  caption,
}: {
  label: string;
  value: string;
  unit?: string;
  caption: string;
}) {
  return (
    <div className="metric">
      <span className="eyebrow">{label}</span>
      <div className="metric-value">
        {value}
        <span>{unit}</span>
      </div>
      <span className="muted small">{caption}</span>
    </div>
  );
}
function Warehouse({
  world,
  frame,
  preview = [],
}: {
  world: World;
  frame?: Frame;
  preview?: Point[];
}) {
  const s = frame?.state,
    path = preview.length ? preview : s?.path || [];
  return (
    <div className="warehouse">
      <div className="map-overline">
        <Badge>WAREHOUSE / W-01</Badge>
        <span className="mono muted">20 × 14 m · grid 0.5 m</span>
      </div>
      <svg
        role="img"
        aria-label="Live warehouse robot simulation"
        viewBox="0 0 1000 700"
      >
        <defs>
          <pattern
            id="grid"
            width="25"
            height="25"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M 25 0 L 0 0 0 25"
              fill="none"
              stroke="#2b3a4c"
              strokeWidth=".65"
            />
          </pattern>
          <pattern
            id="restricted"
            width="12"
            height="12"
            patternUnits="userSpaceOnUse"
            patternTransform="rotate(45)"
          >
            <line y2="12" stroke="#c98b34" strokeWidth="3" opacity=".35" />
          </pattern>
          <radialGradient id="glow">
            <stop stopColor="#40c6ef" stopOpacity=".25" />
            <stop offset="1" stopColor="#40c6ef" stopOpacity="0" />
          </radialGradient>
        </defs>
        <rect
          x="1"
          y="1"
          width="998"
          height="698"
          rx="8"
          fill="#101b27"
          stroke="#344353"
        />
        <rect width="1000" height="700" fill="url(#grid)" />
        <text x="22" y="34" className="map-label">
          WAREHOUSE DIGITAL TWIN
        </text>
        <text x="775" y="675" className="map-label">
          SIMULATION ONLY
        </text>
        {world.obstacles.map((r, i) => (
          <g key={i}>
            <rect
              x={r.x * 50}
              y={r.y * 50}
              width={r.w * 50}
              height={r.h * 50}
              rx="3"
              fill={r.restricted ? "url(#restricted)" : "#233345"}
              stroke={r.restricted ? "#a27c38" : "#485b6d"}
              strokeDasharray={r.restricted ? "5 4" : undefined}
            />
            {!r.restricted &&
              Array.from({ length: Math.floor(r.h) }).map((_, j) => (
                <line
                  key={j}
                  x1={r.x * 50 + 8}
                  x2={(r.x + r.w) * 50 - 8}
                  y1={r.y * 50 + j * 50 + 25}
                  y2={r.y * 50 + j * 50 + 25}
                  stroke="#475869"
                />
              ))}
            <text
              textAnchor="middle"
              x={(r.x + r.w / 2) * 50}
              y={(r.y + r.h / 2) * 50 + 5}
              className="shelf-label"
            >
              {r.restricted
                ? "RESTRICTED"
                : `RACK ${String.fromCharCode(65 + i)}`}
            </text>
          </g>
        ))}
        {world.stations.map((station, i) => (
          <g key={station.id}>
            <rect
              x={station.x * 50 - 23}
              y={station.y * 50 - 23}
              width="46"
              height="46"
              rx="8"
              fill={i === 0 ? "#193a3c" : "#192c3e"}
              stroke={i === 0 ? "#3e9c8d" : "#3b6b93"}
              strokeDasharray="4 3"
            />
            <circle
              cx={station.x * 50}
              cy={station.y * 50}
              r="5"
              fill={i === 0 ? "#62d8b5" : "#55b1df"}
            />
            <text
              textAnchor="middle"
              x={station.x * 50}
              y={station.y * 50 + 42}
              className="station-label"
            >
              {station.name.toUpperCase()}
            </text>
          </g>
        ))}
        {path.length > 0 && (
          <polyline
            points={path.map((p) => `${p[0] * 50},${p[1] * 50}`).join(" ")}
            fill="none"
            stroke="#49d5e9"
            strokeWidth="3"
            strokeDasharray="8 6"
          />
        )}
        {s && (
          <g transform={`translate(${s.x * 50},${s.y * 50})`}>
            <circle r="64" fill="url(#glow)" />
            {s.ranges.map((r, i) => (
              <line
                key={i}
                x2={Math.cos(s.yaw + (i * Math.PI) / 8) * r * 50}
                y2={Math.sin(s.yaw + (i * Math.PI) / 8) * r * 50}
                stroke="#30bed5"
                opacity=".13"
              />
            ))}
            <g transform={`rotate(${(s.yaw * 180) / Math.PI})`}>
              <path d="M 37 0 L 22 -8 L 22 8 Z" fill="#77d9ef" />
              <rect
                x="-18"
                y="-16"
                width="36"
                height="32"
                rx="9"
                fill="#52bddd"
                stroke="#a4edfc"
                strokeWidth="2"
              />
              <rect
                x="-11"
                y="-21"
                width="22"
                height="6"
                rx="2"
                fill="#708896"
              />
              <rect
                x="-11"
                y="15"
                width="22"
                height="6"
                rx="2"
                fill="#708896"
              />
              <circle r="6" fill="#122b3c" />
            </g>
            <text x="-24" y="-35" className="robot-label">
              RL-01
            </text>
          </g>
        )}
      </svg>
      <div className="map-legend">
        <span>
          <i />
          Robot / planned route
        </span>
        <span>
          <i className="box" />
          Static obstacle
        </span>
        <span>
          <i className="amber box" />
          Restricted zone
        </span>
        <span className="mono">1 m ━</span>
      </div>
    </div>
  );
}
function Controls({ robot }: { robot: RobotHook }) {
  const [speed, setSpeed] = useState(0.6),
    [active, setActive] = useState("");
  const held = useRef<ReturnType<typeof setInterval> | null>(null);
  const stop = useCallback(() => {
    if (held.current) {
      clearInterval(held.current);
      held.current = null;
      void robot.command(0, 0).catch(() => {});
    }
    setActive("");
  }, [robot.command]);
  const start = useCallback(
    (v: number, w: number, key: string) => {
      if (held.current) return;
      setActive(key);
      void robot.command(v * speed, w).catch(() => {});
      held.current = setInterval(
        () => void robot.command(v * speed, w).catch(() => {}),
        120,
      );
    },
    [robot.command, speed],
  );
  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (
        (e.target as HTMLElement).closest("input,textarea,select,button") ||
        e.repeat
      )
        return;
      const map: Record<string, [number, number]> = {
        ArrowUp: [1, 0],
        w: [1, 0],
        ArrowDown: [-1, 0],
        s: [-1, 0],
        ArrowLeft: [0, -1.2],
        a: [0, -1.2],
        ArrowRight: [0, 1.2],
        d: [0, 1.2],
      };
      if (map[e.key]) {
        e.preventDefault();
        start(...map[e.key], e.key);
      }
      if (e.key === " ") {
        e.preventDefault();
        stop();
        void robot.api("/safety/estop", {}).catch(() => {});
      }
    };
    const up = (e: KeyboardEvent) => {
      if (
        [
          "ArrowUp",
          "ArrowDown",
          "ArrowLeft",
          "ArrowRight",
          "w",
          "a",
          "s",
          "d",
        ].includes(e.key)
      )
        stop();
    };
    const visibility = () => {
      if (document.hidden) stop();
    };
    window.addEventListener("keydown", down);
    window.addEventListener("keyup", up);
    window.addEventListener("blur", stop);
    document.addEventListener("visibilitychange", visibility);
    return () => {
      window.removeEventListener("keydown", down);
      window.removeEventListener("keyup", up);
      window.removeEventListener("blur", stop);
      document.removeEventListener("visibilitychange", visibility);
      if (held.current) {
        clearInterval(held.current);
        held.current = null;
        void robot.api("/safety/cancel", {}).catch(() => {});
      }
    };
  }, [start, stop, robot.api]);
  return (
    <>
      <div className="control-pad">
        {(
          [
            ["Forward", ArrowUp, 1, 0, "up"],
            ["Left", ArrowLeft, 0, -1.2, "left"],
            ["Stop", Square, 0, 0, "stop"],
            ["Right", ArrowRight, 0, 1.2, "right"],
            ["Reverse", ArrowDown, -1, 0, "down"],
          ] as const
        ).map(([label, Icon, v, w, key]) => (
          <button
            key={key}
            aria-label={label}
            className={`pad-button ${key} ${active === key ? "held" : ""}`}
            onPointerDown={(e) => {
              e.currentTarget.setPointerCapture(e.pointerId);
              if (key === "stop") {
                stop();
                void robot.api("/safety/cancel", {}).catch(() => {});
              } else start(v, w, key);
            }}
            onPointerUp={stop}
            onPointerCancel={stop}
            onLostPointerCapture={stop}
          >
            <Icon size={20} />
          </button>
        ))}
      </div>
      <p className="small muted center">Hold to move · WASD / arrow keys</p>
      <label className="range-label">
        Linear speed<span className="mono">{speed.toFixed(1)} m/s</span>
        <input
          aria-label="Linear speed"
          type="range"
          min=".2"
          max="1.2"
          step=".1"
          value={speed}
          onChange={(e) => setSpeed(+e.target.value)}
        />
      </label>
      <div className="safety-actions">
        <button
          className="danger"
          onClick={() => {
            stop();
            void robot.api("/safety/estop", {}).catch(() => {});
          }}
        >
          <ShieldAlert size={16} />
          Emergency stop<span className="keycap">SPACE</span>
        </button>
        <button
          className="secondary full"
          onClick={() => void robot.api("/safety/reset", {}).catch(() => {})}
        >
          <RotateCcw size={14} />
          Reset safety latch
        </button>
      </div>
      <div className="info-note">
        <ShieldAlert size={14} />
        <span>
          Commands expire after 300 ms. Recovery requires a fresh heartbeat and
          explicit reset.
        </span>
      </div>
    </>
  );
}
function Missions({ robot }: { robot: RobotHook }) {
  const [target, setTarget] = useState("dock_b");
  return (
    <Panel title="Autonomous mission" icon={MapPin}>
      <div className="panel-body">
        <label className="field-label">
          Destination
          <select value={target} onChange={(e) => setTarget(e.target.value)}>
            {robot.world?.stations.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </label>
        <div className="button-row">
          <button
            className="primary"
            disabled={robot.connection !== "connected"}
            onClick={() =>
              void robot
                .api("/missions", { action: "navigate", target })
                .catch(() => {})
            }
          >
            <Play size={14} />
            Start mission
          </button>
          <button
            className="secondary"
            aria-label="Cancel mission"
            onClick={() => void robot.api("/safety/cancel", {}).catch(() => {})}
          >
            <Square size={14} />
          </button>
        </div>
        <div className="row-between mission-progress">
          <span className="small muted">
            {robot.frame?.state.mission_status || "No active mission"}
          </span>
          <span className="mono small">
            {fmt((robot.frame?.state.progress || 0) * 100, 0)}%
          </span>
        </div>
        <div className="progress-track">
          <div
            style={{ width: `${(robot.frame?.state.progress || 0) * 100}%` }}
          />
        </div>
      </div>
    </Panel>
  );
}
function Events({ frame }: { frame?: Frame }) {
  return (
    <Panel
      title="Event stream"
      icon={Radio}
      extra={<span className="small muted">Latest 100 events</span>}
    >
      <div className="events">
        {frame?.events.slice(0, 10).map((e, i) => (
          <div className="event" key={`${e.time}-${i}`}>
            <span className="mono muted">+{e.time.toFixed(2)}s</span>
            <span className={`event-tag ${e.kind}`}>{e.kind}</span>
            <span>{e.detail}</span>
          </div>
        ))}
        {!frame && <p className="muted">Waiting for controller telemetry…</p>}
      </div>
    </Panel>
  );
}
function AIConsole({ robot }: { robot: RobotHook }) {
  const [text, setText] = useState("Deliver the package to Dock B"),
    [preview, setPreview] = useState<{ mission: Mission; path: Point[] }>();
  return (
    <div className="two-column">
      <Panel
        title="Mission planner"
        icon={Terminal}
        extra={<Badge tone="amber">Deterministic parser</Badge>}
      >
        <div className="panel-body">
          <p>
            Describe a destination. Review the validated route before approving
            movement.
          </p>
          <label className="field-label">
            Mission instruction
            <textarea
              maxLength={300}
              value={text}
              onChange={(e) => {
                setText(e.target.value);
                setPreview(undefined);
              }}
            />
          </label>
          <div className="suggestions">
            {[
              "Move to loading",
              "Return to charging",
              "Navigate to inspection",
            ].map((p) => (
              <button
                className="chip"
                key={p}
                onClick={() => {
                  setText(p);
                  setPreview(undefined);
                }}
              >
                {p}
              </button>
            ))}
          </div>
          <button
            className="primary"
            disabled={!robot.session}
            onClick={() =>
              void robot
                .api("/plan", { text })
                .then(setPreview)
                .catch(() => setPreview(undefined))
            }
          >
            <ScanLine size={16} />
            Preview mission
          </button>
          {preview && (
            <div className="mission-preview">
              <Badge tone="green">
                <CheckCircle2 size={12} />
                Schema validated
              </Badge>
              <pre>{JSON.stringify(preview.mission, null, 2)}</pre>
              <button
                className="primary full"
                onClick={() =>
                  void robot.api("/missions", preview.mission).catch(() => {})
                }
              >
                <CheckCircle2 size={16} />
                Approve and execute
              </button>
            </div>
          )}
          <div className="info-note">
            <ShieldAlert size={16} />
            <span>
              No external LLM is connected. The parser selects allowlisted
              stations. The C++ controller validates every movement.
            </span>
          </div>
        </div>
      </Panel>
      {robot.world && (
        <Panel title="Route preview" icon={Focus}>
          <Warehouse
            world={robot.world}
            frame={robot.frame}
            preview={preview?.path}
          />
        </Panel>
      )}
    </div>
  );
}
interface Benchmark {
  id: string;
  status: string;
  config: { hz: number; samples: number };
  execution_us?: { p50: number; p95: number; p99: number };
  rows: { sample: number; loop_us: number; jitter_us: number }[];
}
function Performance({ robot }: { robot: RobotHook }) {
  const [hz, setHz] = useState(100),
    [samples, setSamples] = useState(100),
    [history, setHistory] = useState<Benchmark[]>([]);
  useEffect(() => {
    if (!robot.session) return;
    const poll = () =>
      void robot
        .api("/benchmarks")
        .then(setHistory)
        .catch(() => {});
    poll();
    const t = setInterval(poll, 1000);
    return () => clearInterval(t);
  }, [robot.api, robot.session]);
  const b = history[0],
    m = robot.frame?.metrics;
  return (
    <>
      <div className="metric-grid">
        <Metric
          label="p50 execution"
          value={fmt(m?.loop_us.p50)}
          unit="µs"
          caption="C++ tick + binding"
        />
        <Metric
          label="p95 execution"
          value={fmt(m?.loop_us.p95)}
          unit="µs"
          caption="Rolling 1,000 samples"
        />
        <Metric
          label="p99 execution"
          value={fmt(m?.loop_us.p99)}
          unit="µs"
          caption={`Max ${fmt(m?.loop_us.max)} µs`}
        />
        <Metric
          label="Browser request RTT"
          value={fmt(robot.rtt)}
          unit="ms"
          caption="Latest HTTP round trip"
        />
      </div>
      <div className="two-column">
        <Panel title="Reproducible benchmark" icon={Activity}>
          <div className="panel-body">
            <p>
              Runs an isolated C++ engine using monotonic timing. Your active
              robot stays under operator control.
            </p>
            <div className="form-row">
              <label className="field-label">
                Frequency
                <select value={hz} onChange={(e) => setHz(+e.target.value)}>
                  {[10, 50, 100].map((n) => (
                    <option key={n} value={n}>
                      {n} Hz
                    </option>
                  ))}
                </select>
              </label>
              <label className="field-label">
                Samples
                <input
                  type="number"
                  min={20}
                  max={1000}
                  value={samples}
                  onChange={(e) => setSamples(+e.target.value)}
                />
              </label>
            </div>
            <div className="button-row">
              <button
                className="primary"
                disabled={b?.status === "running"}
                onClick={() =>
                  void robot
                    .api("/benchmarks", { hz, samples, warmup: 10 })
                    .catch(() => {})
                }
              >
                <Play size={14} />
                Run benchmark
              </button>
              <button
                className="secondary"
                onClick={() =>
                  void robot
                    .api("/benchmarks", undefined, "DELETE")
                    .catch(() => {})
                }
              >
                <Pause size={14} />
                Cancel
              </button>
            </div>
            <div className="info-note">
              C++ Engine.tick + Python binding. Warm-up: 10 samples. Excludes
              DDS and network transport.
            </div>
            <dl className="telemetry-list">
              {[
                ["Scheduling deviation p95", `${fmt(m?.jitter_us.p95)} µs`],
                ["Periods over 25 ms", m?.deadline_misses ?? "—"],
                ["Gateway process CPU", `${fmt(m?.cpu_percent, 1)}%`],
                ["Gateway memory", `${fmt(m?.rss_mb, 1)} MB`],
                [
                  "Adapter command delivery",
                  m?.delivery_ratio == null
                    ? "No commands"
                    : fmt(m.delivery_ratio * 100, 1) + "%",
                ],
                ["Adapter command throughput", `${fmt(m?.throughput_hz)} /s`],
              ].map(([label, value]) => (
                <div key={label}>
                  <dt>{label}</dt>
                  <dd>{value}</dd>
                </div>
              ))}
            </dl>
          </div>
        </Panel>
        <Panel
          title="Measured execution samples"
          icon={CircuitBoard}
          extra={<Badge>{b?.status || "Awaiting run"}</Badge>}
        >
          <div className="chart">
            {b?.rows.length ? (
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={b.rows}>
                  <XAxis dataKey="sample" stroke="#8298ac" />
                  <YAxis stroke="#8298ac" unit="µs" />
                  <Tooltip
                    contentStyle={{
                      background: "#15202c",
                      border: "1px solid #344252",
                    }}
                  />
                  <Line
                    dataKey="loop_us"
                    stroke="#5ad2ed"
                    dot={false}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <div className="empty-state">
                <Activity size={32} />
                <p>Run a benchmark to collect real samples.</p>
              </div>
            )}
          </div>
          <div className="panel-body">
            <p className="small">
              DDS QoS comparisons require the ROS engineering runtime. No DDS
              results are substituted here.
            </p>
          </div>
        </Panel>
      </div>
      <Panel title="Benchmark history" icon={Layers3}>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                {[
                  "Run",
                  "Rate",
                  "Samples",
                  "Status",
                  "p50 / p95 / p99 (µs)",
                  "Raw results",
                ].map((t) => (
                  <th key={t}>{t}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {history.map((r) => (
                <tr key={r.id}>
                  <td className="mono">{r.id.slice(0, 8)}</td>
                  <td>{r.config.hz} Hz</td>
                  <td>{r.rows.length}</td>
                  <td>
                    <Badge>{r.status}</Badge>
                  </td>
                  <td className="mono">
                    {fmt(r.execution_us?.p50)} / {fmt(r.execution_us?.p95)} /{" "}
                    {fmt(r.execution_us?.p99)}
                  </td>
                  <td>
                    <a
                      className="text-link"
                      href={`${robot.base}/api/sessions/${robot.session}/benchmarks/${r.id}.csv`}
                      download
                    >
                      CSV
                    </a>
                    <button
                      className="text-link"
                      onClick={() => {
                        const url = URL.createObjectURL(
                          new Blob([JSON.stringify(r, null, 2)], {
                            type: "application/json",
                          }),
                        );
                        const a = document.createElement("a");
                        a.href = url;
                        a.download = `robolink-${r.id}.json`;
                        a.click();
                        setTimeout(() => URL.revokeObjectURL(url), 1000);
                      }}
                    >
                      JSON
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {!history.length && (
            <p className="muted panel-body">
              No benchmark runs in this session.
            </p>
          )}
        </div>
      </Panel>
    </>
  );
}
function FaultLab({ robot }: { robot: RobotHook }) {
  const [faults, setFaults] = useState<Faults>(cleanFaults);
  return (
    <div className="two-column">
      <Panel
        title="Transport fault configuration"
        icon={FlaskConical}
        extra={<Badge tone="amber">Simulation only</Badge>}
      >
        <div className="panel-body">
          <label className="range-label">
            Command delay<span className="mono">{faults.delay_ms} ms</span>
            <input
              aria-label="Command delay"
              type="range"
              min="0"
              max="1200"
              step="50"
              value={faults.delay_ms}
              onChange={(e) =>
                setFaults({ ...faults, delay_ms: +e.target.value })
              }
            />
          </label>
          <label className="range-label">
            Command drop probability
            <span className="mono">
              {fmt(faults.drop_probability * 100, 0)}%
            </span>
            <input
              aria-label="Drop probability"
              type="range"
              min="0"
              max="1"
              step=".1"
              value={faults.drop_probability}
              onChange={(e) =>
                setFaults({ ...faults, drop_probability: +e.target.value })
              }
            />
          </label>
          {(
            [
              [
                "heartbeat_loss",
                "Suppress browser heartbeats",
                "Watchdog latches COMMUNICATION_LOST.",
              ],
              [
                "duplicate",
                "Duplicate delivered commands",
                "The second delivery must be rejected.",
              ],
              [
                "out_of_order",
                "Reorder sequence numbers",
                "Subtract two from each sequence.",
              ],
              [
                "stale",
                "Deliver stale commands",
                "Age each command by one second.",
              ],
            ] as const
          ).map(([key, label, detail]) => (
            <label className="toggle-row" key={key}>
              <span>
                {label}
                <small>{detail}</small>
              </span>
              <input
                type="checkbox"
                checked={faults[key]}
                onChange={(e) =>
                  setFaults({ ...faults, [key]: e.target.checked })
                }
              />
            </label>
          ))}
          <div className="button-row mt">
            <button
              className="primary"
              onClick={() => void robot.api("/faults", faults).catch(() => {})}
            >
              <Zap size={15} />
              Apply faults
            </button>
            <button
              className="secondary"
              onClick={() => {
                setFaults(cleanFaults);
                void robot.api("/faults", cleanFaults).catch(() => {});
              }}
            >
              <RotateCcw size={14} />
              Clear faults
            </button>
          </div>
          <button className="secondary full mt" onClick={robot.disconnect}>
            <Unplug size={15} />
            Disconnect telemetry client
          </button>
          <div className="info-note">
            Sequence, stale and duplicate faults apply to manual commands. Start
            a mission and suppress heartbeats to test the watchdog. Clear
            faults, then explicitly reset safety.
          </div>
        </div>
      </Panel>
      <div>
        <Panel title="Observed safety response" icon={ShieldAlert}>
          <div className="panel-body">
            <div className="big-state">
              {robot.frame?.state.mode || "Awaiting controller"}
            </div>
            <p>{robot.frame?.state.reason?.replaceAll("_", " ")}</p>
            <dl className="telemetry-list">
              {[
                ["Rejected commands", robot.frame?.state.rejected ?? "—"],
                [
                  "Actual linear velocity",
                  `${fmt(robot.frame?.state.linear)} m/s`,
                ],
                ["Watchdog threshold", "750 ms"],
              ].map(([k, v]) => (
                <div key={k}>
                  <dt>{k}</dt>
                  <dd>{v}</dd>
                </div>
              ))}
            </dl>
          </div>
        </Panel>
        <Events frame={robot.frame} />
      </div>
    </div>
  );
}
function Architecture({ robot }: { robot: RobotHook }) {
  return (
    <>
      <Panel
        title="Runtime topology"
        icon={GitBranch}
        extra={<Badge>Lightweight C++ mode</Badge>}
      >
        <div className="architecture">
          {(
            [
              [
                Boxes,
                "React control center",
                "REST commands · WebSocket telemetry",
              ],
              [Link2, "FastAPI gateway", "Bounded queues · isolated engines"],
              [
                CircuitBoard,
                "C++17 controller",
                "Safety state machine · watchdog · A*",
              ],
              [
                Focus,
                "Warehouse simulator",
                "Kinematics · collision guard · range rays",
              ],
            ] as const
          ).map(([Icon, title, detail], i) => (
            <React.Fragment key={title}>
              <div className="arch-node">
                <Icon size={26} />
                <strong>{title}</strong>
                <span>{detail}</span>
                <Badge
                  tone={robot.connection === "connected" ? "green" : "amber"}
                >
                  {robot.connection === "connected" ? "Connected" : "Waiting"}
                </Badge>
              </div>
              {i < 3 && <ChevronRight className="arch-connector" />}
            </React.Fragment>
          ))}
        </div>
      </Panel>
      <div className="two-column">
        <Panel title="Engineering decisions" icon={Code2}>
          <div className="panel-body prose">
            <h3>One controller, two adapters</h3>
            <p>
              C++ owns motion, navigation, collision checks and safety. pybind11
              connects the gateway. The rclcpp adapter embeds the same core.
            </p>
            <h3>Explicit ownership</h3>
            <p>
              The gateway serializes engines on one asyncio loop. The ROS
              adapter uses a mutex. No network operations run inside a
              controller tick.
            </p>
            <h3>Human-approved planning</h3>
            <p>
              The Python parser resolves allowlisted destinations. A preview
              does not move the robot; execution is a separate request.
            </p>
          </div>
        </Panel>
        <Panel title="ROS 2 engineering environment" icon={Radio}>
          <div className="panel-body prose">
            <Badge tone="amber">
              Separate runtime · see verification report
            </Badge>
            <p>
              The Jazzy workspace provides interfaces, rclcpp controller, rclpy
              planner, telemetry bridge and bringup. DDS tests require the ROS
              container.
            </p>
            <pre>
              colcon build --parallel-workers 2<br />
              ros2 launch robolink_bringup warehouse.launch.py
            </pre>
            <p>
              The public simulator does not claim to measure DDS latency,
              deadlines or liveliness.
            </p>
          </div>
        </Panel>
      </div>
    </>
  );
}
function Docs({ robot }: { robot: RobotHook }) {
  const [docs, setDocs] = useState<{ name: string; text: string }[]>([]),
    [selected, setSelected] = useState(0);
  useEffect(() => {
    void fetch(robot.base + "/api/documentation")
      .then((r) => r.json())
      .then(setDocs)
      .catch(() => {});
  }, [robot.base]);
  return (
    <div className="docs-layout">
      <div className="docs-menu">
        {docs.map((d, i) => (
          <button
            key={d.name}
            onClick={() => setSelected(i)}
            className={i === selected ? "selected" : ""}
          >
            <BookOpen size={15} />
            {d.name.replace(".md", "")}
          </button>
        ))}
        <a
          href="https://github.com/Om-Beast/RoboLink"
          target="_blank"
          rel="noreferrer"
        >
          View GitHub source
        </a>
      </div>
      <Panel
        title={docs[selected]?.name || "Engineering documentation"}
        icon={BookOpen}
      >
        <pre className="document-text">
          {docs[selected]?.text || "Documentation is loading…"}
        </pre>
      </Panel>
    </div>
  );
}
function App() {
  const robot = useRobot(),
    [page, setPage] = useState(0),
    [history, setHistory] = useState<{ sample: number; execution: number }[]>(
      [],
    );
  useEffect(() => {
    if (robot.frame?.metrics.loop_us.p95 != null)
      setHistory((p) => [
        ...p.slice(-59),
        { sample: p.length, execution: robot.frame!.metrics.loop_us.p95! },
      ]);
  }, [robot.frame]);
  const s = robot.frame?.state,
    m = robot.frame?.metrics;
  return (
    <div className="app">
      <aside className="sidebar">
        <a className="brand" href="#">
          <div className="brand-icon">
            <Boxes size={24} />
          </div>
          <span>
            RoboLink<small>PHYSICAL AI PLATFORM</small>
          </span>
        </a>
        <div className="workspace-label">WORKSPACE</div>
        <div className="workspace-card">
          <CircuitBoard size={21} />
          <span>
            Warehouse operations<small>Research environment</small>
          </span>
          <ChevronRight size={14} />
        </div>
        <div className="workspace-label">CONTROL CENTER</div>
        <nav aria-label="Main navigation">
          {pages.map(([name, Icon], i) => (
            <button
              key={name}
              onClick={() => setPage(i)}
              className={page === i ? "selected" : ""}
            >
              <Icon size={18} />
              {name}
              {i === page && <i />}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="build-card">
            <div className="row-between">
              <Radio size={16} />
              <Badge>v1.0</Badge>
            </div>
            <strong>Shared C++ engine</strong>
            <p>Lightweight transport adapter</p>
            <span className="small muted">No physical robot connected</span>
          </div>
          <a
            href="https://github.com/Om-Beast/RoboLink"
            target="_blank"
            rel="noreferrer"
          >
            <Code2 size={16} />
            Source & engineering docs
          </a>
          <div className="owner">
            <div>OK</div>
            <span>
              Om Kesharwani<small>RoboLink engineering</small>
            </span>
          </div>
        </div>
      </aside>
      <main>
        <header className="topbar">
          <div>
            <span className="muted">Control center</span>
            <ChevronRight size={14} />
            <span>{pages[page][0]}</span>
          </div>
          <div>
            <span
              className={`connection ${robot.connection === "connected" ? "online" : ""}`}
            >
              <Wifi size={14} />
              {robot.connection === "connected"
                ? "Gateway connected"
                : robot.connection}
            </span>
            <span className="mono small">SIMULATION</span>
          </div>
        </header>
        <div className="content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">ROBOLINK / OPERATIONS</div>
              <h1>{pages[page][0]}</h1>
              <p>
                {
                  [
                    "Monitor, navigate and safely operate your warehouse robot.",
                    "Direct control with command expiry and safety interlocks.",
                    "Turn a high-level instruction into a validated mission.",
                    "Measure controller execution and scheduling behavior.",
                    "Observe safety responses under transport failures.",
                    "Inspect the components behind each movement.",
                    "Setup, architecture, safety and measurement methodology.",
                  ][page]
                }
              </p>
            </div>
            <div className="heading-badges">
              <Badge tone="green">
                <ShieldAlert size={13} />
                Safety monitored
              </Badge>
              <Badge>Native C++ simulation</Badge>
            </div>
          </div>
          {robot.error && (
            <div role="alert" className="error-banner">
              {robot.error}
            </div>
          )}
          {page === 0 && (
            <>
              <div className="metric-grid">
                <Metric
                  label="Robot state"
                  value={s?.mode || "CONNECTING"}
                  caption={
                    s?.reason.replaceAll("_", " ") || "Starting simulation"
                  }
                />
                <Metric
                  label="Linear velocity"
                  value={fmt(s?.linear)}
                  unit="m/s"
                  caption={`Angular ${fmt(s?.angular)} rad/s`}
                />
                <Metric
                  label="Controller p95"
                  value={fmt(m?.loop_us.p95)}
                  unit="µs"
                  caption="Measured C++ tick + binding"
                />
                <Metric
                  label="Control frequency"
                  value={robot.frame ? "50" : "—"}
                  unit="Hz"
                  caption={`${m?.deadline_misses ?? 0} periods over 25 ms`}
                />
              </div>
              <div className="mission-grid">
                <div>
                  <Panel
                    title="Live warehouse"
                    icon={Focus}
                    extra={
                      <Badge tone={s?.mode === "AUTONOMOUS" ? "green" : "cyan"}>
                        {s?.mode || "Connecting"}
                      </Badge>
                    }
                  >
                    {robot.world ? (
                      <Warehouse world={robot.world} frame={robot.frame} />
                    ) : (
                      <div className="empty-state tall">
                        <Radio size={32} />
                        <p>Starting the C++ simulation…</p>
                        <small>
                          A cold backend may need a moment to wake up.
                        </small>
                      </div>
                    )}
                    <div className="pose-bar">
                      <span>
                        <b>X</b> {fmt(s?.x)} m
                      </span>
                      <span>
                        <b>Y</b> {fmt(s?.y)} m
                      </span>
                      <span>
                        <b>Heading</b>{" "}
                        {fmt(s ? (s.yaw * 180) / Math.PI : undefined, 1)}°
                      </span>
                      <span>16 simulated range rays</span>
                    </div>
                  </Panel>
                  <Events frame={robot.frame} />
                </div>
                <div>
                  <Missions robot={robot} />
                  <Panel title="Manual control" icon={Command}>
                    <div className="panel-body">
                      <Controls robot={robot} />
                    </div>
                  </Panel>
                  <Panel
                    title="Control execution"
                    icon={Activity}
                    extra={<span className="small mono muted">p95 · µs</span>}
                  >
                    <div className="mini-chart">
                      <ResponsiveContainer width="100%" height={90}>
                        <LineChart data={history}>
                          <Line
                            dataKey="execution"
                            dot={false}
                            stroke="#57cce9"
                            strokeWidth={2}
                            isAnimationActive={false}
                          />
                          <Tooltip
                            contentStyle={{
                              background: "#15202c",
                              border: "1px solid #344252",
                            }}
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </Panel>
                </div>
              </div>
            </>
          )}
          {page === 1 && (
            <div className="two-column">
              <Panel title="Manual control" icon={Command}>
                <div className="panel-body">
                  <Controls robot={robot} />
                  <p className="ack mono" role="status">
                    {robot.ack}
                  </p>
                </div>
              </Panel>
              <div>
                <Missions robot={robot} />
                <Events frame={robot.frame} />
              </div>
            </div>
          )}
          {page === 2 && <AIConsole robot={robot} />}{" "}
          {page === 3 && <Performance robot={robot} />}{" "}
          {page === 4 && <FaultLab robot={robot} />}{" "}
          {page === 5 && <Architecture robot={robot} />}{" "}
          {page === 6 && <Docs robot={robot} />}
          <footer>
            <span>
              <CircleDot size={12} />
              Research simulator · no hard real-time or certified safety
              guarantees
            </span>
            <span className="mono">
              SESSION ISOLATED ·{" "}
              {robot.frame ? fmt(robot.frame.uptime, 0) + "s" : "CONNECTING"}
            </span>
          </footer>
        </div>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
