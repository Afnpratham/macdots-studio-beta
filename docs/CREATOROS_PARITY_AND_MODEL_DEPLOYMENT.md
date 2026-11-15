# MacDots: CreatorOS Interface Parity and Model Deployment

Reviewed local source: `~/Desktop/Youtube/CreatorOS/web/premium/`, the running 127.0.0.1:4173 dashboard, `STYLE_LOCK.json`, `CREATOROS_MEDIA_FIRST_STANDARD.md`, and `engine/voice_renderer.py` on 2026-11-15.

## UI contract

CreatorOS Premium V3 is the reference for **format, layout and orientation**. MacDots carries forward its 232px left navigation rail, 69px header, eight areas (Dashboard, Production Studio, Video Preview, Editorial Calendar, Media Library, Analytics, Publishing Center, Settings), dark/light mode, card grid, preview hero, and eight-stage workflow (Idea → Script → Assets → Voice → Editing → QA → Scheduled → Published).

Implementation: `app/studio/CreatorOSStudio.tsx`; exact source style rules are namespaced and synchronized from the local reference into `app/studio/creatoros.css` by `scripts/sync-creatoros-design.mjs`. MacDots-specific adaptations live in `app/studio/creatoros-overrides.css`. The separate `/` landing page remains unchanged. The dashboard is a private read-only parity preview until the new backend is authorized and verified.

**Never import CreatorOS SQLite, existing YouTube/Drive/Metricool tokens, local footage, or other personal assets to the hosted product.** Values are zero or empty unless backed by signed-in tenant-specific Supabase rows. StayHooked schedules remain untouched.

## Where models and workers will run

| Workload | Target deployment | Rationale / prerequisite |
| --- | --- | --- |
| Website, Studio, customer-facing APIs | **Vercel** (existing `macdots-studio-beta`) | Fast Next.js routes, sessions, orchestration. No long FFmpeg jobs or model hosting in request handlers |
| Auth, relational records, RLS, approvals, queue metadata, first private storage | **Dedicated Supabase** (new AFN project, ap-south-1 Mumbai) | Independent workspaces, cross-tenant policies, private bucket. New project not provisioned until cost confirmation |
| Voice generation: **Supertonic 3 M1** | **Railway CPU Docker worker** (planned) | ONNX Runtime, native English/Hindi, no GPU needed at initial scale. Local source model footprint ~380 MB ONNX + ~2.8 MB voice styles |
| Media-first video composition, captions, audio mastering, checks | **Railway persistent background worker** (planned) | FFmpeg and pipeline jobs must outlive HTTP requests. Isolate render processes and limit concurrency |
| Optional open-weight diffusion image/video generation, GPU-heavy ASR | **Modal on-demand GPU** (planned only if needed) | Per-job GPU inference, scale down when unused. No GPU service provisioned |
| Text research/script model | **Provider API via server-side adapter** (vendor not selected) | Provenance, research citations, API quotas and model-agnostic routing |
| Large-scale customer media | **Private Supabase Storage** initially; **Cloudflare R2** if cost justified | Signed access per workspace, not the owner's personal Drive |

**Model migration details:** Local CreatorOS voice module hardcodes `~/Desktop/SIH_r3/VoiceShield_Hinglish_Fake/models/supertonic-3`; replace that with a Linux container path and model package, benchmark CPU cold start and pronunciation against the accepted M1 reference, and do not commit weights. Supertonic 3 weights are OpenRAIL-M licensed, not MIT; commercial hosted use must preserve license and required restrictions/attribution and prohibit nonconsensual impersonation. The example runtime code has a separate MIT license.

**No model is deployed in the cloud yet.** Railway and Modal services require separate credential, account and cost approval before creating resources. Existing HPC is for training/research, not a customer inference backend.

## Production parity and release controls

Use CreatorOS `DOCUMENTARY_MEDIA_FIRST_V2`: research with primary sources; video/photo evidence and license ledger before scripting; truthful opening within two seconds; at least 12 meaningful shots, five genuine motion clips, two photographs, 10 distinct source assets and 50% real motion footage for typical 35+ sec Shorts; approved M1 narration and manually reviewed speech-aligned white/yellow captions; 1080×1920 30fps H.264/AAC; sound mastering and rights checks. All counts are quality targets not evidence of completed content.

Each cloud video project requires a distinct channel OAuth grant, verified YouTube channel ID, per-user authorization, reproducible render inputs, technical plus editorial QA, rights clearance, exact SHA-256 approval, idempotent upload and verified publishing receipt. Never equate a proposed calendar slot with a scheduled upload. Never expose owner-local CreatorOS HTTP server to the internet.

## Next gates

1. Complete dashboard parity UI review on desktop and mobile; validate no mock statistics.
2. Provision new Supabase database only after explicit $0/month cost confirmation workflow; apply prewritten migration and test A/B tenant isolation.
3. Add workspace onboarding and real draft creation; keep publishing disabled until exact-file approval system passes integration tests.
4. Create isolated Linux render/TTS image and run local test with sanitized assets before cloud billable deployment.
5. Provision Railway worker with verified costs; benchmark Supertonic 3 M1 and media-first compositor, add queue/idempotency/recovery.
6. Add optional GPU generation on Modal only when there is real demand and licenses/cost budget are approved; complete separate Google OAuth and consent, billing and public-release review.
