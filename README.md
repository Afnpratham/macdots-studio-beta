# MacDots Studio private cloud beta

This is a **separate** Next.js project. It does not include or expose any
local CreatorOS personal YouTube OAuth secrets, saved tokens, SQLite, Drive
receipts, voice model weights, footage, or publication data.

## Implemented
- Premium responsive MacDots landing page.
- Owner/private-beta deployment protected by Vercel Authentication.
- Private studio cloud-readiness page.
- Honest /api/health response.
- /api/channels enforces Supabase session and RLS when configured. Until
  then returns HTTP 503 rather than leaking any existing CreatorOS accounts.
- Google sign-in and callback scaffold via Supabase Auth, inactive until
  a **dedicated** new project is provisioned.
- SQL migration with owner-scoped tables (workspaces, memberships, channels,
  video projects, jobs, private assets, publish receipts, entitlements),
  explicit RLS and a private media bucket, intentionally not yet applied.
- Vercel production builds checked with npm run build and TypeScript.

## Not yet implemented
- Customer onboarding, payment checkout, YouTube OAuth authorization,
  rendering workers, Google Drive/R2 asset movement, scheduling, publishing
  and an authenticated multiuser product. DO NOT portray this as completed.
- No demo records, fake growth numbers, or automatic uploads.

## Next steps
1. Owner chooses a new Supabase organization. Do **not** reuse the existing
   PixelBridge Production project. Supabase project may incur costs.
2. Create the dedicated project, apply migration and verify two-user
   cross-tenant isolation for every RLS table, including storage.
3. Configure Supabase Google sign-in and callback URL, then add URL and
   publishable key as Vercel encrypted environment variables; never expose
   service-role or OAuth refresh tokens to client code.
4. Create a persistent Python production backend plus worker queue on
   Railway/Render/Fly; render in isolated containers, not a Vercel function.
5. Store all customer media in private workspace-prefixed storage and serve
   signed time-limited links. Do not use the founder's Google Drive for
   other customers.
6. Implement separate OAuth per YouTube channel with identity verification
   using YouTube channels.list(mine=true), support separate Google accounts
   and Brand Account selection, and store tokens encrypted in a secret store.
7. Add entitlements, plan limits, exact-SHA video approvals, source-rights
   review, duplicate upload prevention, upload receipts and audit logging.
8. Complete Razorpay merchant onboarding before implementing subscriptions.
9. Launch public user signup only after tests, audits and legal policies.
10. Build the ChatGPT MCP plugin against the *same* authenticated backend.

## Development
npm ci
npm run typecheck
npm run build
npm run dev

Never deploy the personal CreatorOS Python HTTP localhost service verbatim.
It explicitly assumes local-only access and uses owner-specific storage.

## MacDots rebrand and deployment
The selected product name is **MacDots**, with customer-facing dashboard **MacDots Studio** and future ChatGPT plugin **MacDots**. No domain has been purchased and trademark clearance is outstanding. The registered `macdots.ai` domain is not configured; do not link to or claim ownership of it. Historical internal product name CreatorOS refers only to the private developer-facing original.

## CreatorOS Premium V3 visual parity (2026-11-15)
MacDots `/studio` now uses the same sidebar/topbar/dashboard format and eight-stage production orientation as the owner's running CreatorOS app, with independent and tenant-safe data. See `docs/CREATOROS_PARITY_AND_MODEL_DEPLOYMENT.md`. Presentation styles are synced and namespaced via `scripts/sync-creatoros-design.mjs`. This is a read-only cloud beta UI, **not** a production render, voice synthesis, uploader or real-time migration. Existing CreatorOS, StayHooked and Metricool services are not modified.
