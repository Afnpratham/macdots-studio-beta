import { NextResponse } from "next/server";
export const dynamic = "force-dynamic";
export async function GET() {
  return NextResponse.json({
    name: "AFriendly Studio",
    status: "private-beta-scaffold",
    dashboard: "deployed",
    authentication: process.env.NEXT_PUBLIC_SUPABASE_URL ? "configured" : "awaiting-dedicated-project",
    youtube: "not-connected",
    production_workers: "not-deployed",
    billing: "not-enabled",
    data: "no-existing-creatoros-data-migrated"
  }, { headers: { "Cache-Control": "no-store" } });
}
