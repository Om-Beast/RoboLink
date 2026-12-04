import { describe, it, expect } from "vitest";
import { fmt, wsUrl, cleanFaults } from "./types";
describe("Transport and empty metrics", () => {
  it("keeps unmeasured values empty", () => {
    expect(fmt(null)).toBe("—");
    expect(fmt(undefined)).toBe("—");
    expect(fmt(0)).toBe("0.00");
  });
  it("uses encrypted websocket for HTTPS", () => {
    expect(
      wsUrl("https://robot.example", "/api/telemetry", "http://local"),
    ).toBe("wss://robot.example/api/telemetry");
  });
  it("supports same-origin development", () => {
    expect(wsUrl("", "/api/test", "http://localhost:8000")).toBe(
      "ws://localhost:8000/api/test",
    );
  });
  it("starts with faults disabled", () => {
    expect(Object.values(cleanFaults).every((x) => !x)).toBe(true);
  });
});
