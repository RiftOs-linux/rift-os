import { z } from "zod";

const INVITE_API = "https://discord.com/api/v10/invites/rift?with_counts=true";
const REVALIDATE_SECONDS = 600;
const TIMEOUT_MS = 3000;
const MAX_COUNT = 10_000_000;

const count = z.number().int().min(0).max(MAX_COUNT);
const inviteSchema = z.object({
  approximate_member_count: count,
  approximate_presence_count: count,
});

export type DiscordCounts = { members: number; online: number };

export function parseDiscordCounts(data: unknown): DiscordCounts | null {
  const parsed = inviteSchema.safeParse(data);
  if (!parsed.success) return null;
  return {
    members: parsed.data.approximate_member_count,
    online: parsed.data.approximate_presence_count,
  };
}

/** Server to server: the visitor's browser never contacts Discord. Null when Discord does not answer. */
export async function getDiscordCounts(): Promise<DiscordCounts | null> {
  try {
    const response = await fetch(INVITE_API, {
      headers: { Accept: "application/json", "User-Agent": "rift.example" },
      next: { revalidate: REVALIDATE_SECONDS },
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    if (!response.ok) {
      console.warn(`discord counts: HTTP ${response.status}`);
      return null;
    }
    return parseDiscordCounts(await response.json());
  } catch (error) {
    console.warn("discord counts unavailable:", error instanceof Error ? error.message : error);
    return null;
  }
}
