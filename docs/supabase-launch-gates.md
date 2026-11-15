# MacDots dedicated Supabase launch gate

Status: preflight only. No user accounts or YouTube tokens migrated.

## Verified on 2026-11-15
- Existing production Next.js beta: `macdots-studio-beta` on Vercel, protected by Vercel Authentication.
- Private source: `Afnpratham/macdots-studio-beta`.
- AFN Supabase org: Free plan; quoted new project cost $0/month at check time.
- Existing PixelBridge Production Supabase project is unrelated and must not be reused.
- Existing schema: `supabase/migrations/202611150001_foundation.sql` (not applied to new database).
- Google OAuth, customer identity, cloud rendering, publishing, billing: NOT live.

## Production release gates (in order)
1. Create *new* AFN project in `ap-south-1` after cost-confirmation workflow. If the quote changes, stop for approval.
2. Run the existing migration **only** in the newly created MacDots project. Verify creation and RLS for every exposed table; use security advisors before access is enabled.
3. Construct two distinct test identities A/B. A may select their own workspace and records; B must receive no rows from A's workspace on workspaces, youtube_channels, video_projects, production_jobs, media_assets, publish_receipts, and plan_entitlements. Anonymous requests must not see user data.
4. Confirm no client write access to connected channels, jobs, assets, receipts, or entitlements. Workspaces may be created only when `owner_id=auth.uid()`; users may not move ownership.
5. Verify storage bucket `macdots-private-media` is private and direct anonymous/authenticated reads/writes fail. Later use server-issued time-limited signed operations with workspace ownership checks.
6. Configure app authentication separately from YouTube OAuth: Supabase Google sign-in, HTTPS callback allowlist for MacDots, secure cookies/PKCE and verified server claims.
7. Configure Vercel variables only after project exists: `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`. Never add admin, service-role, refresh-token, or YouTube credentials to public variables or git.
8. Build onboarding and workspace creation with server validation, idempotent retry behavior, logout/session-expiry handling, and authorization checks on every API route.
9. Only then implement multi-channel Google OAuth: choose Google/Brand Account, confirm `channels.list(mine=true)`, encrypt per-channel refresh tokens server-side, support revoke/reconnect, and isolate per workspace.
10. Keep rendering/upload workers outside Vercel request handlers. Require exact-SHA user approval before channel upload; record idempotent publish receipts.
11. Complete subscription onboarding and security/legal gates before switching from private beta to public signup.

## Mandatory negative tests
- A's signed-in session cannot read or mutate B's workspace.
- Changing `workspace_id` or `project_id` in a request cannot cross tenancy.
- Non-owner or anonymous session cannot connect a YouTube account, enqueue a job, issue a signed media link, approve/upload a video, or change billing.
- Tokens never appear in API JSON, logs, screenshots, browser bundles or public tables.
- Invalid/replayed OAuth state, wrong callback origin, revoked tokens and expired sessions fail closed.
- Worker retries cannot upload a video twice.
- Vercel deployment protection remains enabled throughout the beta.

## Preserve existing operations
Do not alter CreatorOS on the user's Mac, StayHooked YouTube credentials/channels, Metricool schedules, or existing publishing automation. No migration of personal local databases or media into a shared cloud environment.
