"""Automated technical video checks. Human review and rights clearance stay separate."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:  # Contact sheets are optional; codec checks are not.
    Image = ImageDraw = None


def _binary(variable: str, default: str) -> str:
    value = os.environ.get(variable, default)
    resolved = shutil.which(value) if not Path(value).is_absolute() else value
    if not resolved or not Path(resolved).exists():
        raise FileNotFoundError(f"Required executable not found: {default}")
    return str(resolved)


def probe_media(path: str | Path) -> dict:
    media = Path(path).expanduser().resolve()
    if not media.is_file():
        raise FileNotFoundError("Video file does not exist")
    ffprobe = _binary("FFPROBE_BIN", "ffprobe")
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(media)],
        capture_output=True, text=True, check=True, timeout=60,
    )
    return json.loads(result.stdout)


def probe_duration(path: str | Path) -> float:
    data = probe_media(path)
    return float(data["format"]["duration"])


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _detect(path: Path, kind: str) -> tuple[list[str], bool]:
    ffmpeg = _binary("FFMPEG_BIN", "ffmpeg")
    if kind == "black":
        filters = "blackdetect=d=0.30:pix_th=0.08:pic_th=0.99"
        args = [ffmpeg, "-hide_banner", "-nostats", "-loglevel", "info", "-i", str(path),
                "-vf", filters, "-an", "-f", "null", "-"]
        pattern = r"black_start:[^\r\n]+"
    else:
        filters = "silencedetect=noise=-45dB:d=0.95"
        args = [ffmpeg, "-hide_banner", "-nostats", "-loglevel", "info", "-i", str(path),
                "-af", filters, "-vn", "-f", "null", "-"]
        pattern = r"silence_start:[^\r\n]+"
    result = subprocess.run(args, capture_output=True, text=True, timeout=300)
    matches = re.findall(pattern, result.stderr)
    return matches, result.returncode == 0


def _contact_sheet(path: Path, duration: float, output_dir: Path) -> str | None:
    if Image is None:
        return None
    ffmpeg = _binary("FFMPEG_BIN", "ffmpeg")
    width, height, columns = 230, 410, 5
    page = Image.new("RGB", (width * columns, height * 2), "#101116")
    draw = ImageDraw.Draw(page)
    with tempfile.TemporaryDirectory(prefix="macdots-qa-") as temp:
        for index in range(10):
            seconds = (index + 0.5) * duration / 10
            frame = Path(temp) / f"frame-{index:02d}.jpg"
            result = subprocess.run(
                [ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                 "-ss", str(round(seconds, 3)), "-i", str(path),
                 "-frames:v", "1", "-vf", f"scale={width}:{height}", str(frame)],
                capture_output=True, text=True, timeout=60,
            )
            if result.returncode or not frame.is_file():
                continue
            with Image.open(frame) as sample:
                x, y = (index % columns) * width, (index // columns) * height
                page.paste(sample.convert("RGB"), (x, y))
                draw.rectangle((x, y, x + width, y + 25), fill="#08080a")
                draw.text((x + 6, y + 6), f"{seconds:.1f}s", fill="white")
    output = output_dir / "qa_contact_sheet.jpg"
    if output.is_symlink() or not output.resolve().is_relative_to(output_dir):
        raise PermissionError("Contact sheet output must remain inside the report directory")
    page.save(output, quality=88)
    return output.name


def check_video(video_file: str | Path, output_dir: str | Path | None = None) -> dict:
    """Check codec, dimensions, duration, black frames and long silence.

    The result always keeps publication blocked. It is not an editorial,
    scientific, copyright, or human-listening approval.
    """
    media = Path(video_file).expanduser().resolve()
    if not media.is_file():
        raise FileNotFoundError("Video file does not exist")
    report_dir = Path(output_dir).expanduser().resolve() if output_dir else media.parent
    report_dir.mkdir(parents=True, exist_ok=True)

    data = probe_media(media)
    streams = data.get("streams", [])
    video = next((item for item in streams if item.get("codec_type") == "video"), {})
    audio = next((item for item in streams if item.get("codec_type") == "audio"), {})
    duration = float(data.get("format", {}).get("duration", 0))
    issues = []

    if not video:
        issues.append("No video stream")
    if not audio:
        issues.append("No audio stream")
    if video.get("codec_name") != "h264":
        issues.append("Video codec must be H.264")
    if audio.get("codec_name") != "aac":
        issues.append("Audio codec must be AAC")
    if (video.get("width"), video.get("height")) != (1080, 1920):
        issues.append("Output must be 1080x1920 portrait")
    if video.get("r_frame_rate") != "30/1":
        issues.append("Output must be 30 fps")
    if not 8 <= duration <= 180:
        issues.append("Duration must be between 8 and 180 seconds")

    black, black_ok = _detect(media, "black")
    silent, silence_ok = _detect(media, "silence")
    if not black_ok:
        issues.append("Black-frame scan failed")
    if not silence_ok:
        issues.append("Silence scan failed")
    if black:
        issues.append("Possible black gaps detected; inspect the contact sheet")
    if len(silent) > 2:
        issues.append("Multiple long silence segments detected")

    sheet = _contact_sheet(media, duration, report_dir)
    report = {
        "file": media.name,
        "duration_s": round(duration, 3),
        "video_codec": video.get("codec_name"),
        "audio_codec": audio.get("codec_name"),
        "resolution": [video.get("width"), video.get("height")],
        "frame_rate": video.get("r_frame_rate"),
        "black_segment_count": len(black),
        "long_silence_count": len(silent),
        "contact_sheet": sheet,
        "machine_technical_pass": not issues,
        "issues": issues,
        "sha256": _sha256(media),
        "human_review_required": True,
        "rights_review_required": True,
        "publishing_enabled": False,
        "publish_state": "BLOCKED_PENDING_HUMAN_REVIEW",
    }
    report_path = report_dir / "qa_report.json"
    if report_path.is_symlink() or not report_path.resolve().is_relative_to(report_dir):
        raise PermissionError("QA report must remain inside the report directory")
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report
