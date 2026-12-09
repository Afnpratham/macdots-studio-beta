# MacDots architecture, production parity, and worker deployment

## Product boundary

MacDots Studio is the hosted, multi-workspace product. The original local
production application is a separate development tool. Its database,
credentials, channel records, analytics, release plans, receipts, and media
are not migrated into this repository or the hosted service.

The dashboard is a read-only interface preview until the dedicated identity,
database, storage, and backend services are configured and security-tested.

## Studio interface contract

The Studio carries forward the production workflow's interface orientation:
a left navigation rail, top header, eight areas (Dashboard, Production
Studio, Video Preview, Editorial Calendar, Media Library, Analytics,
Publishing Center, Settings), dark/light mode, card grid, preview area, and
eight-stage workflow (Idea → Script → Assets → Voice → Editing → QA →
Scheduled → Published).

Implementation lives in `app/studio/CreatorOSStudio.tsx`; presentation
styles are scoped under `app/studio/`. The dashboard must show zero or empty
states unless values are backed by authenticated, tenant-specific records.
A proposed calendar slot is never represented as a verified YouTube schedule.

## Planned service architecture

| Workload | Target | Boundary |
| --- | --- | --- |
| Website and customer-facing APIs | Vercel / Next.js | Short requests and orchestration only; no long video renders |
| Authentication, relational records, RLS | Dedicated Supabase project | Workspace-scoped data and server-verified access |
| Private customer media | Private object storage | Workspace-prefixed keys and signed, time-limited access |
| Voice generation | Isolated CPU worker | Separately installed model package and mounted weights |
| Video composition and technical QA | Persistent Python worker | FFmpeg, isolated project directories, bounded concurrency |
| Optional GPU-heavy generation | On-demand GPU provider | Only after measured demand, licence review, and cost approval |
| Research and script generation | Server-side model adapter | Provenance, citation capture, quotas, and vendor-neutral routing |

The database migration is a schema proposal. It has not been applied to a
production Supabase project. The Python worker is a source-only CLI/Docker
prototype; it is not deployed, connected to Supabase, or authorized to access
customer storage.

## Extracted media worker

The package under `worker/` contains account-independent code extracted from
the local media-first production workflow:

- `manifest.py`: validates HTTPS provenance, rights status, file types,
  project-local media paths, durations, and documentary shot requirements.
- `voice.py`: optional Supertonic adapter configured by environment variables.
  It never downloads model weights and does not create captions.
- `render.py`: composes source video and photographs into a 1080×1920,
  30 fps H.264/AAC review export using FFmpeg.
- `qa.py`: checks codecs, resolution, frame rate, black frames, long silence,
  and file hash; it can generate a contact sheet.
- `cli.py`: exposes validate, voice, render, and QA commands.

The worker requires a mounted project directory containing a source manifest,
media, narration, and manually aligned captions. All manifest paths must
resolve inside that project's `media/` directory. The worker never uploads,
schedules, publishes, or reads YouTube credentials. Every render remains
blocked pending human review and rights clearance.

For projects of 35 seconds or longer, the documentary preset requires at
least 12 meaningful shots, five moving clips, two photographs, ten distinct
source files, and at least 50% moving-footage coverage. These are validation
rules, not claims that any customer project has passed review.

### Voice model deployment

The adapter expects a separately installed Supertonic package and a model
directory mounted at runtime through `SUPERTONIC_MODEL_DIR`. The source tree
does not contain model weights, voice-style files, local virtual environments,
or downloaded checkpoints. Automatic downloads are disabled.

The model licence must be reviewed independently before commercial use.
The previously evaluated Supertonic 3 weights were identified as OpenRAIL-M
licensed; confirm the current upstream licence, attribution, restrictions,
and redistribution terms before building a commercial image. The runtime code
and the model weights have separate licensing terms.

## Production and release controls

Every customer video project must have:

- A research trail with primary sources and factual limitations.
- A shot-level source and rights ledger.
- Original or appropriately licensed footage and photographs.
- Narration and speech-aligned captions reviewed against the actual audio.
- Technical checks plus a separate human editorial review.
- An exact-file SHA-256 approval before any future publishing operation.
- A verified customer-owned channel identity and idempotent publishing receipt.

Technical QA is not proof of factual accuracy, rights clearance, or human
listening review. The current worker has no publishing integration.

## Next implementation gates

1. Complete desktop/mobile interface review and accessibility checks.
2. Approve the dedicated database and storage costs before provisioning.
3. Apply RLS and storage policies, then test isolation using at least two
   independent test workspaces.
4. Add authenticated workspace/project APIs and safe private media routes.
5. Connect worker jobs through an atomic queue claim, retries, cancellation,
   and idempotent completion.
6. Build a Linux worker image, install the separately licensed model, and
   benchmark cold-start, CPU use, memory, and render duration.
7. Add per-channel OAuth only after a dedicated secret-management design,
   channel verification, and consent review.
8. Add human approval, publishing receipts, audit events, quotas, billing,
   privacy documentation, and security review before public launch.
