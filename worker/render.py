"""Media-first 9:16 compositor. Rendering never grants publishing approval."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from .manifest import validate_project
from .qa import check_video, probe_duration

WIDTH, HEIGHT, FPS = 1080, 1920, 30


def _binary(variable: str, default: str) -> str:
    value = os.environ.get(variable, default)
    resolved = shutil.which(value) if not Path(value).is_absolute() else value
    if not resolved or not Path(resolved).exists():
        raise FileNotFoundError(f"Required executable not found: {default}")
    return str(resolved)


def _filter_path(path: Path) -> str:
    return str(path.resolve()).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def _run(args: list[str], log_path: Path, timeout: int = 300) -> None:
    with log_path.open("a", encoding="utf-8") as log:
        log.write("COMMAND_START\n")
        log.flush()
        result = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
        log.write(f"EXIT={result.returncode}\n")
    if result.returncode:
        raise RuntimeError(f"FFmpeg operation failed. Inspect {log_path.name}")


def _filter_available(ffmpeg: str, name: str) -> bool:
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-filters"], capture_output=True, text=True, timeout=30
    )
    return result.returncode == 0 and re.search(rf"\b{re.escape(name)}\b", result.stdout) is not None


def _font_file() -> str:
    configured = os.environ.get("FONT_FILE")
    candidates = [configured] if configured else []
    candidates += [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return _filter_path(Path(candidate))
    raise FileNotFoundError("No usable font found. Set FONT_FILE to a local TTF font.")


def _safe_label(value: object) -> str:
    text = str(value or "SOURCE FOOTAGE").upper()
    return "".join(char for char in text if char.isalnum() or char in " -/")[:65]


def _concat_quote(path: Path) -> str:
    return str(path.resolve()).replace("'", "'\\''")


def render_project(project_dir: str | Path) -> dict:
    """Render a project into review_not_approved.mp4; never uploads or schedules."""
    project = Path(project_dir).expanduser().resolve()
    summary = validate_project(project, require_files=True)
    final = project / "review_not_approved.mp4"
    if final.exists() or final.is_symlink():
        raise FileExistsError("A rendered review already exists; create a new project version")

    ffmpeg = _binary("FFMPEG_BIN", "ffmpeg")
    if not _filter_available(ffmpeg, "ass"):
        raise RuntimeError("FFmpeg must be built with the libass ass filter to burn reviewed captions")
    drawtext_available = _filter_available(ffmpeg, "drawtext")
    work = project / ".worker_work"
    if work.exists() or work.is_symlink():
        raise FileExistsError("Worker scratch directory already exists; inspect and remove it before retrying")
    if not work.resolve().is_relative_to(project):
        raise PermissionError("Worker scratch directory must remain inside the project")
    work.mkdir(mode=0o700)
    log_path = project / "worker_render.log"
    if not log_path.resolve().is_relative_to(project):
        raise PermissionError("Worker log must remain inside the project")
    log_path.write_text("MACDOTS_MEDIA_WORKER_START\n", encoding="utf-8")
    font = _font_file() if drawtext_available else None
    clips = []

    for index, shot in enumerate(summary["shots"]):
        kind = shot["kind"]
        source = Path(shot["file"]).resolve()
        seconds = float(shot["duration_s"])
        clip = work / f"shot_{index:02d}.mp4"

        if kind == "image":
            input_options = ["-loop", "1", "-framerate", str(FPS), "-i", str(source)]
            first = (
                "[0:v]zoompan=z='min(zoom+0.00028,1.065)':"
                "x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':"
                "d=1:s=1280x960:fps=30"
            )
        else:
            start = float(shot.get("source_start_s", 0))
            source_duration = probe_duration(source)
            if start + seconds > source_duration + 0.15:
                raise ValueError(f"Shot {index}: selected trim exceeds source duration")
            input_options = ["-ss", str(start), "-i", str(source)]
            first = f"[0:v]fps={FPS}"

        label = _safe_label(shot.get("source_label"))
        filter_complex = (
            first + ",split=2[bg][fg];"
            f"[bg]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
            f"crop={WIDTH}:{HEIGHT},boxblur=24:8,eq=brightness=-0.24:saturation=0.65[back];"
            f"[fg]scale={WIDTH}:{HEIGHT-300}:force_original_aspect_ratio=decrease:flags=lanczos,"
            "format=yuva420p[front];"
            "[back][front]overlay=x=(W-w)/2:y=(H-h)/2:shortest=1,"
            "format=yuv420p"
        )
        if drawtext_available:
            filter_complex += (
                f",drawtext=fontfile='{font}':text='{label}':fontsize=23:"
                "fontcolor=white@0.84:box=1:boxcolor=black@0.22:boxborderw=8:"
                "x=45:y=110[vout]"
            )
        else:
            filter_complex += "[vout]"
        command = [
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            *input_options, "-t", str(seconds),
            "-filter_complex", filter_complex, "-map", "[vout]",
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-r", str(FPS), str(clip),
        ]
        _run(command, log_path, timeout=240)
        clips.append(clip)

    concat_file = work / "clips.txt"
    concat_file.write_text(
        "".join(f"file '{_concat_quote(clip)}'\n" for clip in clips),
        encoding="utf-8",
    )
    joined = work / "joined_silent.mp4"
    _run([
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-c", "copy", "-an", str(joined),
    ], log_path)

    narration = project / "narration.wav"
    expected = summary["total_visual_seconds"]
    narration_duration = probe_duration(narration)
    if abs(narration_duration - expected) > 2.5:
        raise RuntimeError("Narration and visual timeline must align within 2.5 seconds")

    music = project / "original_music.wav"
    if (music.exists() or music.is_symlink()) and not music.resolve().is_relative_to(project):
        raise PermissionError("Optional music must remain inside the project directory")
    incomplete = project / "review_incomplete.mp4"
    if incomplete.exists() or incomplete.is_symlink():
        raise FileExistsError("An incomplete render already exists; inspect or remove it before retrying")
    subtitle_filter = "ass='" + _filter_path(project / "captions.ass") + "'"
    audio_filter = "[1:a]volume=1.0[aout]"
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(joined), "-i", str(narration),
    ]
    if music.is_file():
        command += ["-stream_loop", "-1", "-i", str(music)]
        audio_filter = (
            "[1:a]volume=1.0[voice];[2:a]volume=0.105[music];"
            "[voice][music]amix=inputs=2:duration=first:normalize=0[aout]"
        )
    command += [
        "-filter_complex", audio_filter,
        "-map", "0:v:0", "-map", "[aout]",
        "-vf", subtitle_filter,
        "-t", str(expected),
        "-r", str(FPS), "-c:v", "libx264", "-preset", "fast", "-crf", "19",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-ar", "48000", "-movflags", "+faststart", str(incomplete),
    ]
    _run(command, log_path, timeout=600)

    if not incomplete.is_file() or incomplete.stat().st_size < 10_000:
        raise RuntimeError("Rendered file is missing or unexpectedly small")
    report = check_video(incomplete, output_dir=project)
    if not report["machine_technical_pass"]:
        raise RuntimeError("Technical QA failed; review qa_report.json before retrying")

    incomplete.replace(final)
    report["file"] = final.name
    report["rights_review_required"] = summary["rights_review_required"]
    report["publishing_enabled"] = False
    report["publish_state"] = "BLOCKED_PENDING_HUMAN_REVIEW"
    (project / "qa_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return {
        "file": final.name,
        "sha256": report["sha256"],
        "duration_s": report["duration_s"],
        "shot_count": summary["shot_count"],
        "machine_technical_pass": report["machine_technical_pass"],
        "rights_review_required": summary["rights_review_required"],
        "human_review_required": True,
        "publishing_enabled": False,
    }
