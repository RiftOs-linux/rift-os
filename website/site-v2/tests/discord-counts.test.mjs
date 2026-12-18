import assert from "node:assert/strict";
import test from "node:test";
import { parseDiscordCounts } from "../src/lib/discord.ts";

test("reads member and online counts from the invite payload", () => {
  const payload = { guild: { name: "Rift OS" }, approximate_member_count: 330, approximate_presence_count: 95 };
  assert.deepEqual(parseDiscordCounts(payload), { members: 330, online: 95 });
});

test("returns null when counts are missing or invalid", () => {
  assert.equal(parseDiscordCounts({ guild: {} }), null);
  assert.equal(parseDiscordCounts({ approximate_member_count: -1, approximate_presence_count: 2 }), null);
  assert.equal(parseDiscordCounts({ approximate_member_count: "330", approximate_presence_count: 95 }), null);
  assert.equal(parseDiscordCounts(null), null);
});
