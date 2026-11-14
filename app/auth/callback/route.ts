import { NextRequest, NextResponse } from "next/server";
import { configured, createUserClient } from "@/lib/supabase";
export async function GET(request: NextRequest) {
  if (!configured) return NextResponse.redirect(new URL("/?error=not-configured", request.url));
  const code = request.nextUrl.searchParams.get("code");
  if (!code) return NextResponse.redirect(new URL("/?error=missing-code", request.url));
  const supabase = await createUserClient();
  const { error } = await supabase!.auth.exchangeCodeForSession(code);
  return NextResponse.redirect(new URL(error ? "/?error=login-failed" : "/studio", request.url));
}
