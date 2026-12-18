import { z } from "zod";

const publicTeamMemberSchema = z.object({
  name: z.string().trim().min(1).max(100),
  avatar: z.string().max(2048).nullable(),
  roles: z.array(z.string().trim().min(1).max(100)).max(50),
  role_names: z.array(z.string().trim().min(1).max(100)).max(50),
});

export const publicTeamResponseSchema = z.object({
  groups: z.array(z.object({
    key: z.string().trim().min(1).max(100),
    members: z.array(publicTeamMemberSchema).max(500),
  })).max(50),
});

export type TeamMember = Omit<z.infer<typeof publicTeamMemberSchema>, "avatar"> & {
  avatarUrl: string | null;
};
export type TeamGroup = { key: string; members: TeamMember[] };
export type TeamDirectory = { groups: TeamGroup[] };
export type TeamDirectoryResult =
  | { status: "not-configured" }
  | { status: "unavailable" }
  | { status: "empty" }
  | { status: "ready"; directory: TeamDirectory };
