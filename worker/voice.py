"""Optional local Supertonic adapter. Model weights and credentials are never bundled."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def render_voice(project_dir: str | Path) -> dict:
    """Create narration.wav from story.json using a separately installed model.

    The model package and weights must be installed/mounted by the operator.
    Automatic downloads are disabled. Captions are deliberately not generated:
    speech-aligned captions require a separate alignment and human review step.
    """
    if os.environ.get("SUPERTONIC_LICENSE_ACCEPTED", "").lower() not in {"1", "true", "yes"}:
        raise PermissionError("Set SUPERTONIC_LICENSE_ACCEPTED after reviewing the model licence")
    model_value = os.environ.get("SUPERTONIC_MODEL_DIR")
    if not model_value:
        raise RuntimeError("SUPERTONIC_MODEL_DIR must point to a mounted model directory")
    model_dir = Path(model_value).expanduser().resolve()
    if not model_dir.is_dir():
        raise FileNotFoundError("Configured Supertonic model directory is unavailable")

    module_path = os.environ.get("SUPERTONIC_PYTHONPATH")
    if module_path:
        resolved_module_path = str(Path(module_path).expanduser().resolve())
        if resolved_module_path not in sys.path:
            sys.path.insert(0, resolved_module_path)

    import numpy as np
    import soundfile as sf
    from supertonic import TTS

    project = Path(project_dir).expanduser().resolve()
    story_path = project / "story.json"
    if not story_path.resolve().is_relative_to(project):
        raise PermissionError("story.json must remain inside the project directory")
    if not story_path.is_file():
        raise FileNotFoundError("story.json is required for narration")
    spec = json.loads(story_path.read_text(encoding="utf-8"))
    language = spec.get("language", "en")
    if language not in {"en", "hi"}:
        raise ValueError("Supported narration languages are en and hi")
    scenes = spec.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("story.json must contain at least one scene")
    narration_path = project / "narration.wav"
    if narration_path.exists() or narration_path.is_symlink():
        raise FileExistsError("narration.wav already exists; create a new project version")
    if not narration_path.resolve().is_relative_to(project):
        raise PermissionError("Narration output must remain inside the project directory")

    engine = TTS(
        model_dir=str(model_dir),
        auto_download=False,
        intra_op_num_threads=int(os.environ.get("VOICE_INTRA_OP_THREADS", "4")),
        inter_op_num_threads=int(os.environ.get("VOICE_INTER_OP_THREADS", "1")),
    )
    voice = engine.get_voice_style(voice_name=str(spec.get("voice", "M1")))
    sample_rate = int(engine.sample_rate)
    speed = float(spec.get("narration_speed", 1.2))
    if not 0.75 <= speed <= 1.5:
        raise ValueError("Narration speed must be between 0.75 and 1.5")

    work = project / ".voice_work"
    if work.exists() or work.is_symlink():
        raise FileExistsError("Voice scratch directory already exists; inspect and remove it before retrying")
    if not work.resolve().is_relative_to(project):
        raise PermissionError("Voice scratch directory must remain inside the project")
    work.mkdir(mode=0o700)
    position = 0.26
    pieces = [np.zeros(round(sample_rate * position), dtype=np.float32)]
    timeline = []

    for index, scene in enumerate(scenes):
        if not isinstance(scene, dict) or not isinstance(scene.get("narration"), str):
            raise ValueError(f"Scene {index} must contain narration text")
        text = scene["narration"].strip()
        if not text or len(text) > 4000:
            raise ValueError(f"Scene {index} narration must contain 1–4000 characters")

        samples, _ = engine.synthesize(
            text,
            voice_style=voice,
            lang=language,
            total_steps=10 if language == "en" else 14,
            speed=speed,
        )
        audio = np.asarray(samples, dtype=np.float32).squeeze()
        if audio.ndim > 1:
            audio = audio.reshape(-1)
        if not len(audio) or not np.isfinite(audio).all():
            raise ValueError(f"Scene {index} produced invalid audio")

        peak = float(np.max(np.abs(audio)))
        threshold = max(0.001, peak * 0.009)
        active = np.flatnonzero(np.abs(audio) > threshold)
        if not len(active):
            raise ValueError(f"Scene {index} produced silence")
        start = max(0, int(active[0]) - round(sample_rate * 0.09))
        end = min(len(audio), int(active[-1]) + 1 + round(sample_rate * 0.12))
        audio = audio[start:end].copy()

        fade = min(round(sample_rate * 0.01), len(audio) // 5)
        if fade:
            audio[:fade] *= np.linspace(0, 1, fade)
            audio[-fade:] *= np.linspace(1, 0, fade)

        duration = len(audio) / sample_rate
        sf.write(work / f"scene_audio_{index:02d}.wav", audio, sample_rate, subtype="PCM_24")
        timeline.append({
            "scene_index": index,
            "start": round(position, 3),
            "end": round(position + duration, 3),
            "narration": text,
        })
        pieces.append(audio)
        position += duration
        pause = 0.24 if index < len(scenes) - 1 else 0.45
        pieces.append(np.zeros(round(sample_rate * pause), dtype=np.float32))
        position += pause

    narration = np.concatenate(pieces)
    peak = float(np.max(np.abs(narration)))
    if peak > 0:
        narration *= min(0.94 / peak, 1.7)
    sf.write(project / "narration.wav", narration, sample_rate, subtype="PCM_24")
    result = {
        "duration_s": round(len(narration) / sample_rate, 3),
        "sample_rate": sample_rate,
        "language": language,
        "voice": str(spec.get("voice", "M1")),
        "scenes": timeline,
        "captions_generated": False,
        "human_review_required": True,
    }
    timeline_path = project / "voice_timeline.json"
    if timeline_path.is_symlink() or not timeline_path.resolve().is_relative_to(project):
        raise PermissionError("Voice timeline must remain inside the project directory")
    timeline_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return result
