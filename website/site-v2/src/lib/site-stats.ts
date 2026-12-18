import { readFile } from "node:fs/promises";
import { z } from "zod";

// Written every 5 minutes by the lab (site-stats.py): finished ISO downloads and PCs seen by Rift Update.
const STATS_URL = "https://rift.example/stats.json";
// The same file, on infra-01's disk (site-stats.py installs it there). Read on every visit: the page used to
// keep the numbers of its build, because the sandboxed service cannot write the cache that refreshes it.
const STATS_FILE = process.env.RIFT_STATS_FILE ?? "/srv/www/rift/stats.json";
const REVALIDATE_SECONDS = 600;
const TIMEOUT_MS = 3000;
const MAX_COUNT = 100_000_000;

const count = z.number().int().min(0).max(MAX_COUNT);
const statsSchema = z.object({ complete: count, machines: count });

export type SiteStats = { downloads: number; pcs: number };

export function parseSiteStats(data: unknown): SiteStats | null {
  const parsed = statsSchema.safeParse(data);
  if (!parsed.success) return null;
  return { downloads: parsed.data.complete, pcs: parsed.data.machines };
}

/** Null when the numbers are not there: the page then shows none, never a made-up one. */
export async function getSiteStats(): Promise<SiteStats | null> {
  try {
    return parseSiteStats(JSON.parse(await readFile(STATS_FILE, "utf8")));
  } catch {
    // not on infra-01 (a build or a test machine): fall back to the public copy
  }
  try {
    const response = await fetch(STATS_URL, {
      headers: { Accept: "application/json", "User-Agent": "rift.example" },
      next: { revalidate: REVALIDATE_SECONDS },
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    if (!response.ok) {
      console.warn(`site stats: HTTP ${response.status}`);
      return null;
    }
    return parseSiteStats(await response.json());
  } catch (error) {
    console.warn("site stats unavailable:", error instanceof Error ? error.message : error);
    return null;
  }
}
