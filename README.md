# MacDots Studio — private cloud beta

MacDots Studio is a separate Next.js application for a future multi-workspace
video production product. It is not the personal local production service.

## Implemented

- Responsive MacDots landing page and protected private-beta deployment.
- Studio interface preview with empty, account-independent workspace state.
- Supabase Google sign-in scaffold, inactive until a dedicated project is
  configured.
- Owner-scoped database schema with row-level security and a private media
  bucket. The migration has not been applied to a live database.
- Read-only channel listing that requires a valid signed-in Supabase session.
- Source-only Python media-worker prototype under `worker/`. It validates
  media manifests, optionally invokes an externally installed voice model,
  renders review-only videos with FFmpeg, and runs technical QA.

## Not yet implemented

- Customer onboarding, invitations, subscriptions, or billing.
- YouTube channel OAuth and credential storage.
- Cloud media upload/download routes or tenant-scoped signed playback.
- Supabase-backed job claiming, worker orchestration, retries, and recovery.
- Deployed rendering workers, narration model hosting, or production storage.
- YouTube scheduling, uploads, analytics, or customer-facing publishing.

The worker package is a local CLI/Docker prototype only. It is not connected
to Supabase, the web application, or a customer job queue. It has no YouTube
publishing capability. Do not describe these pending systems as completed.

## Data and security boundaries

This repository intentionally excludes:

- API keys, OAuth tokens, passwords, and account credentials.
- Personal channel identifiers, account records, analytics, and schedules.
- Private production records, release queues, receipts, and research archives.
- Actual video, audio, image, or other customer media assets.
- Model weights, local virtual environments, databases, and generated files.

Never import a personal production database, channel connection, media folder,
or cloud-drive archive into the hosted product. Every customer workspace must
be isolated by server-side authorization and database/storage policies. Never
deploy a personal localhost production server directly to the internet.

## Next steps

1. Provision a dedicated Supabase project only after the owner approves the
   recurring cost. Do not reuse an unrelated production database.
2. Apply the migration to that dedicated project and test two-user
   cross-workspace isolation for every table and storage operation.
3. Complete workspace onboarding and authenticated draft creation.
4. Add server-side, tenant-checked signed upload/download routes for private
   media storage. Do not use a founder's personal cloud drive for customers.
5. Connect the Python worker to an authenticated queue using atomic job
   claiming, bounded retries, idempotency, and per-workspace checks.
6. Build and benchmark the worker in a Linux container. Install voice-model
   packages and weights separately after licence review; never commit weights.
7. Implement separate OAuth grants for each customer's YouTube channel,
   verify the selected channel identity, and store tokens in a server-side
   secret manager.
8. Add exact-file approval, source-rights checks, duplicate-upload prevention,
   verified receipts, audit logs, entitlements, and plan limits.
9. Complete legal, privacy, billing, and security reviews before public signup.
10. Build the ChatGPT integration against the same authenticated backend.

## Development

    npm ci
    npm run typecheck
    npm run build
    npm run dev

Python worker checks:

    python -m pip install -r worker/requirements.txt
    python -m unittest discover -s tests -v
    python -m worker.cli --help

The worker Docker image includes FFmpeg and technical-QA dependencies. It does
not include model weights, credentials, customer assets, or cloud queue access.
See [worker/README.md](worker/README.md).

## Licensing

No licence is granted by this repository at present. Do not assume the source
or separately installed model weights are approved for redistribution or
commercial use. Review each dependency and model licence before deployment.
