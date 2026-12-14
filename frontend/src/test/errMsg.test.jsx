import { describe, expect, it } from "vitest";
import { errMsg } from "../lib/cn";
import { isChunkError } from "../components/ui/ErrorBoundary";

describe("errMsg", () => {
  it("reads the API error envelope", () => {
    expect(errMsg({ response: { status: 400, data: { error: { message: "Bad code" } } } })).toBe("Bad code");
  });
  it("handles timeouts, rate limits and 5xx", () => {
    expect(errMsg({ code: "ECONNABORTED" })).toMatch(/too long/);
    expect(errMsg({ response: { status: 429, data: {} } })).toMatch(/Too many/);
    expect(errMsg({ response: { status: 502, data: {} } })).toMatch(/Server error/);
  });
  it("detects stale chunk errors", () => {
    expect(isChunkError(new TypeError("Failed to fetch dynamically imported module: /assets/x.js"))).toBe(true);
    expect(isChunkError(new Error("boom"))).toBe(false);
  });
});
