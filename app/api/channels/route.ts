import { NextResponse } from "next/server";
import { configured, createUserClient } from "@/lib/supabase";
export const dynamic = "force-dynamic";
export async function GET() {
  if (!configured) return NextResponse.json(
    { error: "Dedicated Supabase project not connected", channels: [] },
    { status: 503, headers: { "Cache-Control": "no-store" } }
  );
  const supabase = await createUserClient();
  const { data: auth, error: authErr } = await supabase!.auth.getUser();
  if (authErr || !auth.user) return NextResponse.json(
    { error: "Authentication required" }, { status: 401 }
  );
  // Supabase RLS only returns channels for the requesting user's workspaces.
  const { data, error } = await supabase!.from("youtube_channels")
    .select("id,workspace_id,channel_id,display_name,language,connection_state,connected_at")
    .order("connected_at", { ascending: false });
  if (error) return NextResponse.json(
    { error: "Channels could not be loaded" }, { status: 503 }
  );
  return NextResponse.json({ channels: data ?? [] },
    { headers: { "Cache-Control": "private, no-store" } });
}
