# MacDots media worker prototype

This package extracts the reusable, media-first rendering and technical-QA
logic into an isolated Python worker. It contains source code only.

## Scope and current limitations

- Validates a source-linked media manifest and enforces the documentary preset.
- Optionally generates narration through a separately installed Supertonic model.
- Composes 1080x1920, 30 fps H.264/AAC review videos with FFmpeg.
- Produces a technical QA report and contact sheet.
- Keeps every render in a review-only state.

It is **not yet connected** to Supabase, the cloud job queue, customer storage,
YouTube OAuth, analytics, scheduling, uploads, billing, or the MacDots web UI.
Do not treat this package as a deployed customer-facing worker. The cloud beta
continues to show worker deployment as pending.

## Project layout

A worker job receives one isolated project directory:

    project/
      story.json                    # Optional input for voice generation
      media_first_manifest.json
      narration.wav                 # Required before rendering
      captions.ass                  # Manually aligned captions required
      original_music.wav            # Optional, rights-cleared score
      media/
        shot-01.mp4
        shot-02.jpg

Manifest paths must resolve inside the project's media/ directory. Symlinks
that escape that directory are rejected.

## Manifest fields

Each shot requires:

- kind: image or video
- file: path under media/
- duration_s: 0.5–16 seconds
- source_url: HTTPS source or provenance page
- rights_status: ORIGINAL, PUBLIC_DOMAIN_VERIFIED, LICENSE_VERIFIED, or
  PREVIEW_ONLY_UNVERIFIED_RIGHTS
- visual_purpose: a concrete description of why the shot supports the story

Video shots may also set source_start_s and source_label.

The documentary preset requires both moving footage and photographs. Projects
of 35 seconds or longer require at least 12 shots, five video shots, two image
shots, ten distinct source files, and 50% moving-footage coverage. Total
duration must be 8–180 seconds.

PREVIEW_ONLY_UNVERIFIED_RIGHTS permits a review render only and sets
rights_review_required=true. It does not grant distribution rights.

## Local development

Install FFmpeg/FFprobe and Python dependencies:

    python -m pip install -r worker/requirements.txt

Validate a project:

    python -m worker.cli validate /path/to/project

Generate voice (optional; requires a separately installed model):

    export SUPERTONIC_MODEL_DIR=/mounted/path/to/model
    export SUPERTONIC_PYTHONPATH=/mounted/path/to/supertonic/python
    export SUPERTONIC_LICENSE_ACCEPTED=1
    python -m worker.cli voice /path/to/project

Render and inspect:

    python -m worker.cli render /path/to/project
    python -m worker.cli qa /path/to/project/review_not_approved.mp4

The voice adapter never downloads model weights. Review the upstream model
licence and restrictions before commercial deployment. Model weights and
voice styles are not included in this repository. Speech-aligned captions are
not auto-generated; provide captions.ass only after alignment review.

## Docker

Build:

    docker build -f worker/Dockerfile -t macdots-media-worker .

Run with a project directory mounted read/write:

    docker run --rm -v /absolute/project:/job macdots-media-worker validate /job

The default image installs FFmpeg plus libass/freetype support and technical-QA
dependencies. Caption rendering requires the FFmpeg ass filter; source labels
are omitted automatically if drawtext is unavailable. It does not include
Supertonic, model weights, customer credentials, or cloud queue access.

Generated scratch folders are created inside each project and ignored by Git;
inspect and remove them after a failed job before retrying.

## Safety boundaries

- No API keys, OAuth tokens, account credentials, or customer secrets.
- No production projects, release queues, analytics, channel IDs, or personal
  account records.
- No video/audio assets, model weights, local virtual environments, or
  generated build outputs.
- No YouTube publishing or scheduling code in this worker package.
- Every render remains blocked pending human review, source-rights clearance,
  and separate cloud approval controls.
