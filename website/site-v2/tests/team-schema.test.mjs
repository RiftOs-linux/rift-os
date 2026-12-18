import assert from "node:assert/strict";
import test from "node:test";
import { publicTeamResponseSchema } from "../src/lib/team/schema.ts";

const publishedShape = () => ({
  groups: [{
    key: "developers",
    members: [{
      name: "hesaboat",
      avatar: "/api/team/avatar/554847371561926667.png",
      roles: ["developers", "translators"],
      role_names: ["Rift Developer", "Translator"],
    }],
  }],
});

test("accepts the public API payload and null avatars", () => {
  assert.equal(publicTeamResponseSchema.safeParse(publishedShape()).success, true);
  const payload = publishedShape();
  payload.groups[0].members[0].avatar = null;
  assert.equal(publicTeamResponseSchema.safeParse(payload).success, true);
  assert.equal(publicTeamResponseSchema.safeParse({ groups: [] }).success, true);
});

test("rejects malformed required fields and excessive collections", () => {
  const payload = publishedShape();
  payload.groups[0].members[0].roles = [];
  assert.equal(publicTeamResponseSchema.safeParse(payload).success, true);
  assert.equal(publicTeamResponseSchema.safeParse({ groups: [{ key: "developers", members: [{}] }] }).success, false);
  assert.equal(publicTeamResponseSchema.safeParse({ groups: Array.from({ length: 51 }, (_, i) => ({ key: String(i), members: [] })) }).success, false);
});

test("ignores additional fields to tolerate compatible upstream additions", () => {
  const payload = publishedShape();
  payload.generated_at = "2026-12-06T00:00:00Z";
  payload.groups[0].members[0].discord_id = "private-to-the-contract";
  const parsed = publicTeamResponseSchema.safeParse(payload);
  assert.equal(parsed.success, true);
  assert.equal("discord_id" in parsed.data.groups[0].members[0], false);
});
