export type Point = [number, number];
export interface World {
  width: number;
  height: number;
  radius: number;
  obstacles: {
    x: number;
    y: number;
    w: number;
    h: number;
    restricted: boolean;
  }[];
  stations: { id: string; name: string; x: number; y: number }[];
}
export interface Robot {
  x: number;
  y: number;
  yaw: number;
  linear: number;
  angular: number;
  mode: string;
  reason: string;
  mission_status: string;
  progress: number;
  accepted: number;
  rejected: number;
  last_sequence: number;
  path: Point[];
  ranges: number[];
}
export interface Stats {
  samples: number;
  p50: number | null;
  p95: number | null;
  p99: number | null;
  max: number | null;
}
export interface Frame {
  state: Robot;
  metrics: {
    loop_us: Stats;
    jitter_us: Stats;
    ack_us: Stats;
    deadline_misses: number;
    delivery_ratio: number | null;
    throughput_hz: number;
    sent: number;
    delivered: number;
    skipped_frames: number;
    rss_mb: number;
    cpu_percent: number;
  };
  events: { time: number; kind: string; detail: string }[];
  transport: string;
  hz: number;
  uptime: number;
}
export interface Mission {
  action: "navigate" | "cancel";
  target: string | null;
  provider: "deterministic";
  approval_required: boolean;
}
export interface Faults {
  delay_ms: number;
  drop_probability: number;
  heartbeat_loss: boolean;
  duplicate: boolean;
  out_of_order: boolean;
  stale: boolean;
}
export const cleanFaults: Faults = {
  delay_ms: 0,
  drop_probability: 0,
  heartbeat_loss: false,
  duplicate: false,
  out_of_order: false,
  stale: false,
};
export const fmt = (n: number | null | undefined, d = 2) =>
  n == null ? "—" : n.toFixed(d);
export function wsUrl(
  base: string,
  path: string,
  origin = window.location.origin,
) {
  const u = new URL(path, base || origin);
  u.protocol = u.protocol === "https:" ? "wss:" : "ws:";
  return u.toString();
}
