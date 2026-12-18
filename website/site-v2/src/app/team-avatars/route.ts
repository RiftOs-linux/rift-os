import { NextResponse } from "next/server";
import { getTeamAvatarBundle } from "@/lib/team/provider";

export async function GET() {
  const result = await getTeamAvatarBundle();
  return NextResponse.json(result, {
    headers: {
      "Cache-Control": result.fallback ? "no-store" : "public, max-age=300",
    },
  });
}
