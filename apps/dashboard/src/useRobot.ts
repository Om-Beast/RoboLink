import { useCallback, useEffect, useRef, useState } from "react";
import type { Frame, World } from "./types";
import { wsUrl } from "./types";
const base =
  (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") ||
  "";
export function useRobot() {
  const [session, setSession] = useState(""),
    [world, setWorld] = useState<World>(),
    [frame, setFrame] = useState<Frame>(),
    [connection, setConnection] = useState("connecting"),
    [error, setError] = useState(""),
    [ack, setAck] = useState("Awaiting command"),
    [rtt, setRtt] = useState<number>();
  const sequence = useRef(0),
    socket = useRef<WebSocket | null>(null);
  const request = useCallback(
    async (path: string, body?: unknown, method?: string) => {
      const begin = performance.now();
      const response = await fetch(base + path, {
        method: method || (body ? "POST" : "GET"),
        headers: body ? { "Content-Type": "application/json" } : undefined,
        body: body ? JSON.stringify(body) : undefined,
      });
      setRtt(performance.now() - begin);
      const data = await response.json();
      if (!response.ok)
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : JSON.stringify(data.detail),
        );
      return data;
    },
    [],
  );
  useEffect(() => {
    let disposed = false,
      retry: ReturnType<typeof setTimeout>,
      heartbeat: ReturnType<typeof setInterval>,
      attempts = 0,
      sid = "";
    const connect = async () => {
      try {
        setConnection("connecting");
        if (!sid) {
          const created = await request("/api/sessions", {});
          if (disposed) {
            void request("/api/sessions/" + created.id, undefined, "DELETE");
            return;
          }
          sid = created.id;
          setSession(sid);
          setWorld(created.world);
        } else await request(`/api/sessions/${sid}/state`);
        if (disposed) return;
        const ws = new WebSocket(wsUrl(base, `/api/sessions/${sid}/telemetry`));
        socket.current = ws;
        ws.onopen = () => {
          if (disposed) {
            ws.close();
            return;
          }
          attempts = 0;
          setConnection("connected");
          setError("");
          ws.send("heartbeat");
          heartbeat = setInterval(() => {
            if (ws.readyState === WebSocket.OPEN) ws.send("heartbeat");
          }, 250);
        };
        ws.onmessage = (event) => {
          const data = JSON.parse(event.data);
          if (data.type === "telemetry") {
            setFrame(data);
            sequence.current = Math.max(
              sequence.current,
              data.state.last_sequence,
            );
          }
        };
        ws.onerror = () =>
          setError("Telemetry interrupted. Retrying connection…");
        ws.onclose = () => {
          clearInterval(heartbeat);
          if (!disposed) {
            setConnection("reconnecting");
            retry = setTimeout(
              connect,
              Math.min(10000, 1000 * 2 ** attempts++),
            );
          }
        };
      } catch (e) {
        if (!disposed) {
          setConnection("reconnecting");
          setError((e as Error).message);
          if ((e as Error).message.includes("expired")) sid = "";
          retry = setTimeout(connect, Math.min(10000, 1000 * 2 ** attempts++));
        }
      }
    };
    void connect();
    return () => {
      disposed = true;
      clearTimeout(retry);
      clearInterval(heartbeat);
      socket.current?.close();
      if (sid)
        void request(`/api/sessions/${sid}`, undefined, "DELETE").catch(
          () => {},
        );
    };
  }, [request]);
  const api = useCallback(
    async (path: string, body?: unknown, method?: string) => {
      if (!session) throw new Error("Simulator is still starting");
      try {
        const result = await request(
          `/api/sessions/${session}${path}`,
          body,
          method,
        );
        if ("accepted" in result)
          setAck(
            `${result.accepted ? "Acknowledged" : "Rejected"} · ${result.reason}`,
          );
        setError("");
        return result;
      } catch (e) {
        setError((e as Error).message);
        throw e;
      }
    },
    [session, request],
  );
  const command = useCallback(
    (linear: number, angular: number) =>
      api("/commands", {
        sequence: ++sequence.current,
        linear,
        angular,
        ttl: 0.3,
      }),
    [api],
  );
  return {
    frame,
    world,
    connection,
    error,
    ack,
    rtt,
    api,
    command,
    disconnect: () => socket.current?.close(),
    session,
    base,
  };
}
