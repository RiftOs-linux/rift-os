import "server-only";
import { connection } from "next/server";
import { publicTeamResponseSchema, type TeamDirectoryResult } from "./schema";

const MAX_RESPONSE_BYTES = 256 * 1024;
const MAX_AVATAR_BUNDLE_BYTES = 6 * 1024 * 1024;
const PUBLIC_AVATAR_PATH = /^\/api\/team\/avatar\/[0-9]{1,20}\.png$/;
const PNG_DATA_URL = /^data:image\/png;base64,[A-Za-z0-9+/=]+$/;

export type TeamAvatarBundleResult = {
  avatars: Record<string, string>;
  fallback: boolean;
};

function teamEndpointUrl(): { status: "not-configured" } | { status: "invalid" } | { status: "ok"; url: URL } {
  const configuredEndpoint = process.env.TEAM_API_URL;
  if (configuredEndpoint === "") return { status: "not-configured" };
  const endpoint = configuredEndpoint?.trim() || "https://rift.example/api/team/public";
  try {
    const url = new URL(endpoint);
    if (!["http:", "https:"].includes(url.protocol) || url.username || url.password) {
      return { status: "invalid" };
    }
    return { status: "ok", url };
  } catch {
    return { status: "invalid" };
  }
}

async function readBoundedBytes(response: Response, maxBytes: number): Promise<Buffer | null> {
  const reader = response.body?.getReader();
  if (!reader) return null;
  const chunks: Uint8Array[] = [];
  let length = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      length += value.byteLength;
      if (length > maxBytes) {
        await reader.cancel();
        return null;
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  return Buffer.concat(chunks);
}

export async function getTeamDirectory(): Promise<TeamDirectoryResult> {
  await connection();
  const target = teamEndpointUrl();
  if (target.status === "not-configured") return { status: "not-configured" };
  if (target.status === "invalid") return { status: "unavailable" };

  try {
    const response = await fetch(target.url, {
      headers: { Accept: "application/json" },
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(5000),
    });
    if (!response.ok || !response.headers.get("content-type")?.toLowerCase().includes("application/json")) {
      await response.body?.cancel();
      return { status: "unavailable" };
    }
    const body = await readBoundedBytes(response, MAX_RESPONSE_BYTES);
    if (!body) return { status: "unavailable" };
    const parsed = publicTeamResponseSchema.safeParse(JSON.parse(body.toString("utf8")));
    if (!parsed.success) return { status: "unavailable" };
    const directoryUrl = new URL(target.url);
    const groups = parsed.data.groups.map((group) => ({
      key: group.key,
      members: group.members.map(({ avatar, ...member }) => ({
        ...member,
        avatarUrl: avatar === null ? null : resolveAvatar(avatar, directoryUrl.origin),
      })),
    }));
    if (!groups.some((group) => group.members.length > 0)) return { status: "empty" };
    return { status: "ready", directory: { groups } };
  } catch {
    return { status: "unavailable" };
  }
}

export async function getTeamAvatarBundle(): Promise<TeamAvatarBundleResult> {
  await connection();
  const target = teamEndpointUrl();
  if (target.status !== "ok") return { avatars: {}, fallback: true };

  try {
    const bundleUrl = new URL("/api/team/avatars", target.url.origin);
    const response = await fetch(bundleUrl, {
      headers: { Accept: "application/json" },
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(8000),
    });
    if (!response.ok || !response.headers.get("content-type")?.toLowerCase().includes("application/json")) {
      await response.body?.cancel();
      return { avatars: {}, fallback: true };
    }
    const body = await readBoundedBytes(response, MAX_AVATAR_BUNDLE_BYTES);
    if (!body) return { avatars: {}, fallback: true };
    const raw = JSON.parse(body.toString("utf8")) as { avatars?: unknown };
    if (!raw || typeof raw.avatars !== "object" || raw.avatars === null || Array.isArray(raw.avatars)) {
      return { avatars: {}, fallback: true };
    }
    const avatars: Record<string, string> = {};
    for (const [key, value] of Object.entries(raw.avatars as Record<string, unknown>)) {
      if (PUBLIC_AVATAR_PATH.test(key) && typeof value === "string" && PNG_DATA_URL.test(value)) {
        avatars[key] = value;
      }
    }
    return { avatars, fallback: false };
  } catch {
    return { avatars: {}, fallback: true };
  }
}

function resolveAvatar(path: string, origin: string): string {
  if (PUBLIC_AVATAR_PATH.test(path)) {
    return path;
  }
  const resolved = new URL(path, origin);
  if (resolved.protocol !== "https:" || resolved.origin !== origin) {
    throw new Error("Invalid public avatar URL");
  }
  return resolved.toString();
}
