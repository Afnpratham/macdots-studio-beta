import { NextRequest, NextResponse } from "next/server";
import { configured, createUserClient } from "@/lib/supabase";

export async function GET(request: NextRequest) {
  if (!configured) return NextResponse.json(
    { error: "Sign-in is disabled until the dedicated database is configured" },
    { status: 503 }
  );
  const supabase = await createUserClient();
  const origin = request.nextUrl.origin;
  const { data, error } = await supabase!.auth.signInWithOAuth({
    provider: "google",
    options: { redirectTo: `${origin}/auth/callback` }
  });
  if (error || !data.url) return NextResponse.json({ error: "Google sign-in unavailable" }, { status: 503 });
  return NextResponse.redirect(data.url);
}
