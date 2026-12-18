import assert from "node:assert/strict";
import test from "node:test";
import { parseSiteStats } from "../src/lib/site-stats.ts";

test("reads the downloads and PCs from stats.json", () => {
  assert.deepEqual(parseSiteStats({ complete: 3348, machines: 3630 }), { downloads: 3348, pcs: 3630 });
});

test("ignores fields it does not show", () => {
  assert.deepEqual(parseSiteStats({ complete: 1, machines: 2, machines_14d: 9, date: "2026-12-13" }), { downloads: 1, pcs: 2 });
});

test("returns null when a count is missing or invalid", () => {
  assert.equal(parseSiteStats({ complete: 3348 }), null);
  assert.equal(parseSiteStats({ complete: -1, machines: 2 }), null);
  assert.equal(parseSiteStats({ complete: "3348", machines: 3630 }), null);
  assert.equal(parseSiteStats({ complete: 1.5, machines: 3630 }), null);
  assert.equal(parseSiteStats(null), null);
});

test("getSiteStats reads the live file on disk, so the numbers follow it", async () => {
  const { readFileSync } = await import("node:fs");
  const src = readFileSync(new URL("../src/lib/site-stats.ts", import.meta.url), "utf8");
  const comp = readFileSync(new URL("../src/components/site-stats.tsx", import.meta.url), "utf8");
  assert.match(comp, /await connection\(\)/, "the counters must be rendered per visit, not frozen at build");
  assert.match(src, /readFile\(STATS_FILE/, "the counters must come from the local stats file first");
});
