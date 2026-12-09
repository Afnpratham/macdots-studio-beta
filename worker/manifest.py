"""Validate source-backed, media-first video projects before rendering.

This module has no YouTube, OAuth, analytics, storage, or account integration.
"""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse

MODE = "DOCUMENTARY_MEDIA_FIRST_V2"
ALLOWED_RIGHTS = {
    "ORIGINAL",
    "PUBLIC_DOMAIN_VERIFIED",
    "LICENSE_VERIFIED",
    "PREVIEW_ONLY_UNVERIFIED_RIGHTS",
}
PREVIEW_ONLY_RIGHTS = "PREVIEW_ONLY_UNVERIFIED_RIGHTS"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm"}


class CreativeHoldError(PermissionError):
    """The project does not meet the selected creative or rights policy."""


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _source_file(project: Path, media_root: Path, value: object, index: int) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Shot {index}: a media file path is required")
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = project / candidate
    resolved = candidate.resolve()
    if not resolved.is_relative_to(media_root):
        raise CreativeHoldError(f"Shot {index}: media must remain inside the project media/ directory")
    return resolved


def validate_project(project_dir: str | Path, require_files: bool = True) -> dict:
    """Validate a project manifest and return a safe rendering summary.

    Expected layout:
        project/
          media_first_manifest.json
          narration.wav
          captions.ass
          media/...

    Every manifest file path must resolve inside project/media. Symlinks
    that escape that directory are rejected.
    """
    project = Path(project_dir).expanduser().resolve()
    if not project.is_dir():
        raise FileNotFoundError("Project directory does not exist")

    manifest_path = project / "media_first_manifest.json"
    if not manifest_path.resolve().is_relative_to(project):
        raise CreativeHoldError("Manifest symlinks must remain inside the project directory")
    if not manifest_path.is_file():
        raise FileNotFoundError("media_first_manifest.json is required")
    if manifest_path.stat().st_size > 1_000_000:
        raise ValueError("Manifest exceeds the 1 MB limit")
    try:
        spec = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("Manifest must be valid UTF-8 JSON") from exc
    if not isinstance(spec, dict):
        raise ValueError("Manifest root must be a JSON object")
    if spec.get("mode") != MODE:
        raise ValueError(f"Expected mode {MODE}")

    shots = spec.get("shots")
    if not isinstance(shots, list) or not 3 <= len(shots) <= 50:
        raise ValueError("A project requires between 3 and 50 shots")

    media_root = (project / "media").resolve()
    if not media_root.is_relative_to(project):
        raise CreativeHoldError("The media/ directory must remain inside the project directory")
    if require_files and not media_root.is_dir():
        raise FileNotFoundError("Project media/ directory is required")

    counts = {"image": 0, "video": 0}
    total_seconds = 0.0
    video_seconds = 0.0
    unique_assets: set[str] = set()
    rights_review_required = False
    normalized_shots = []

    for index, shot in enumerate(shots):
        if not isinstance(shot, dict):
            raise ValueError(f"Shot {index}: each shot must be an object")
        kind = shot.get("kind")
        if kind not in counts:
            raise ValueError(f"Shot {index}: kind must be image or video")
        counts[kind] += 1

        rights = shot.get("rights_status")
        if rights not in ALLOWED_RIGHTS:
            raise CreativeHoldError(f"Shot {index}: rights status is missing or unsupported")
        if rights == PREVIEW_ONLY_RIGHTS:
            rights_review_required = True

        source_url = shot.get("source_url")
        parsed_url = urlparse(source_url) if isinstance(source_url, str) else None
        if not parsed_url or parsed_url.scheme != "https" or not parsed_url.netloc:
            raise ValueError(f"Shot {index}: a source URL using HTTPS is required")

        purpose = shot.get("visual_purpose")
        if not isinstance(purpose, str) or len(purpose.strip()) < 12:
            raise ValueError(f"Shot {index}: describe the exact visual purpose")

        seconds = shot.get("duration_s")
        if not _is_number(seconds) or not 0.5 <= float(seconds) <= 16:
            raise ValueError(f"Shot {index}: duration_s must be between 0.5 and 16 seconds")
        seconds = float(seconds)
        total_seconds += seconds
        if kind == "video":
            video_seconds += seconds

        source = _source_file(project, media_root, shot.get("file"), index)
        if require_files:
            if not source.is_file():
                raise FileNotFoundError(f"Shot {index}: media file is missing")
            allowed_extensions = VIDEO_EXTENSIONS if kind == "video" else IMAGE_EXTENSIONS
            if source.suffix.lower() not in allowed_extensions:
                raise ValueError(f"Shot {index}: unsupported {kind} file extension")
        unique_assets.add(str(source))

        source_start = shot.get("source_start_s", 0)
        if not _is_number(source_start) or float(source_start) < 0:
            raise ValueError(f"Shot {index}: source_start_s must be a non-negative number")

        normalized_shots.append({
            **shot,
            "file": str(source),
            "duration_s": seconds,
            "source_start_s": float(source_start),
        })

    if counts["video"] < 1 or counts["image"] < 1:
        raise CreativeHoldError("The documentary preset requires both moving footage and photographs")
    if not 8 <= total_seconds <= 180:
        raise ValueError("Total visual duration must be between 8 and 180 seconds")

    if total_seconds >= 35:
        if len(shots) < 12 or counts["video"] < 5 or counts["image"] < 2:
            raise CreativeHoldError(
                "Projects of 35 seconds or longer require 12+ shots, five motion clips, and two photographs"
            )
        if len(unique_assets) < 10:
            raise CreativeHoldError("Projects of 35 seconds or longer require ten distinct source assets")
        if video_seconds / total_seconds < 0.5:
            raise CreativeHoldError("Moving footage must cover at least 50% of the visual timeline")

    if require_files:
        for required in ("narration.wav", "captions.ass"):
            required_path = project / required
            if not required_path.resolve().is_relative_to(project):
                raise CreativeHoldError(f"{required} must remain inside the project directory")
            if not required_path.is_file():
                raise FileNotFoundError(f"{required} is required before rendering")

    return {
        "mode": MODE,
        "shot_count": len(shots),
        "shots_per_kind": counts,
        "unique_assets": len(unique_assets),
        "total_visual_seconds": round(total_seconds, 3),
        "motion_coverage": round(video_seconds / total_seconds, 4),
        "rights_review_required": rights_review_required,
        "publishing_enabled": False,
        "shots": normalized_shots,
    }
