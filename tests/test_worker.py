import json
import tempfile
import unittest
from pathlib import Path

from worker.manifest import CreativeHoldError, MODE, validate_project


class ManifestValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="macdots-worker-test-")
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.media = self.project / "media"
        self.media.mkdir()

    def write_project(self, shots):
        (self.project / "narration.wav").write_bytes(b"test narration fixture")
        (self.project / "captions.ass").write_text("[Script Info]\nTitle: test")
        (self.project / "media_first_manifest.json").write_text(
            json.dumps({"mode": MODE, "shots": shots})
        )

    def shot(self, index, kind="video", duration=4.0, rights="ORIGINAL", file=None):
        ext = ".mp4" if kind == "video" else ".jpg"
        name = file or f"shot-{index:02d}{ext}"
        target = self.media / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"fixture")
        return {
            "kind": kind,
            "file": f"media/{name}",
            "duration_s": duration,
            "source_start_s": 0,
            "source_url": "https://example.org/research/source",
            "rights_status": rights,
            "visual_purpose": f"Specific visual purpose for shot {index}",
        }

    def test_short_project_accepts_mixed_real_media_types(self):
        shots = [
            self.shot(1, "video", 4),
            self.shot(2, "image", 4),
            self.shot(3, "video", 3),
        ]
        self.write_project(shots)
        result = validate_project(self.project)
        self.assertEqual(result["shot_count"], 3)
        self.assertEqual(result["shots_per_kind"], {"image": 1, "video": 2})
        self.assertFalse(result["publishing_enabled"])

    def test_long_documentary_preset_requires_motion_and_distinct_assets(self):
        shots = []
        for index in range(12):
            kind = "video" if index < 6 else "image"
            duration = 5 if kind == "video" else 2
            shots.append(self.shot(index, kind, duration))
        self.write_project(shots)
        result = validate_project(self.project)
        self.assertEqual(result["shot_count"], 12)
        self.assertEqual(result["unique_assets"], 12)
        self.assertGreaterEqual(result["motion_coverage"], 0.5)

    def test_long_project_with_too_few_shots_is_rejected(self):
        shots = [
            self.shot(index, "video" if index < 6 else "image", 4)
            for index in range(11)
        ]
        self.write_project(shots)
        with self.assertRaises(CreativeHoldError):
            validate_project(self.project)

    def test_paths_cannot_escape_media_directory(self):
        outside = self.project / "private.jpg"
        outside.write_bytes(b"not a project asset")
        shots = [
            self.shot(1, "video", 3),
            self.shot(2, "image", 3),
            self.shot(3, "video", 3),
        ]
        shots[1]["file"] = "../private.jpg"
        self.write_project(shots)
        with self.assertRaises(CreativeHoldError):
            validate_project(self.project)

    def test_symlink_cannot_escape_media_directory(self):
        outside = self.project / "outside.mp4"
        outside.write_bytes(b"private")
        link = self.media / "escape.mp4"
        try:
            link.symlink_to(outside)
        except OSError:
            self.skipTest("Symlinks unavailable in this environment")
        shots = [
            self.shot(1, "video", 3),
            self.shot(2, "image", 3),
            self.shot(3, "video", 3),
        ]
        shots[0]["file"] = "media/escape.mp4"
        self.write_project(shots)
        with self.assertRaises(CreativeHoldError):
            validate_project(self.project)

    def test_manifest_symlink_cannot_escape_project(self):
        external_temp = tempfile.TemporaryDirectory(prefix="macdots-manifest-")
        self.addCleanup(external_temp.cleanup)
        external = Path(external_temp.name) / "manifest.json"
        external.write_text(json.dumps({"mode": MODE, "shots": []}))
        link = self.project / "media_first_manifest.json"
        try:
            link.symlink_to(external)
        except OSError:
            self.skipTest("Symlinks unavailable in this environment")
        with self.assertRaises(CreativeHoldError):
            validate_project(self.project)

    def test_caption_symlink_cannot_escape_project(self):
        external_temp = tempfile.TemporaryDirectory(prefix="macdots-caption-")
        self.addCleanup(external_temp.cleanup)
        external = Path(external_temp.name) / "captions.ass"
        external.write_text("private caption fixture")
        (self.project / "narration.wav").write_bytes(b"fixture")
        try:
            (self.project / "captions.ass").symlink_to(external)
        except OSError:
            self.skipTest("Symlinks unavailable in this environment")
        shots = [
            self.shot(1, "video", 3),
            self.shot(2, "image", 3),
            self.shot(3, "video", 3),
        ]
        (self.project / "media_first_manifest.json").write_text(
            json.dumps({"mode": MODE, "shots": shots})
        )
        with self.assertRaises(CreativeHoldError):
            validate_project(self.project)

    def test_media_directory_symlink_cannot_escape_project(self):
        external_temp = tempfile.TemporaryDirectory(prefix="macdots-external-")
        self.addCleanup(external_temp.cleanup)
        external = Path(external_temp.name)
        self.media.rmdir()
        try:
            self.media.symlink_to(external, target_is_directory=True)
        except OSError:
            self.skipTest("Symlinks unavailable in this environment")
        shots = [
            self.shot(1, "video", 3),
            self.shot(2, "image", 3),
            self.shot(3, "video", 3),
        ]
        self.write_project(shots)
        with self.assertRaises(CreativeHoldError):
            validate_project(self.project)

    def test_preview_only_rights_are_marked_for_human_clearance(self):
        shots = [
            self.shot(1, "video", 3, "PREVIEW_ONLY_UNVERIFIED_RIGHTS"),
            self.shot(2, "image", 3),
            self.shot(3, "video", 3),
        ]
        self.write_project(shots)
        result = validate_project(self.project)
        self.assertTrue(result["rights_review_required"])
        self.assertFalse(result["publishing_enabled"])

    def test_missing_or_unknown_rights_are_rejected(self):
        shots = [
            self.shot(1, "video", 3, "UNVERIFIED"),
            self.shot(2, "image", 3),
            self.shot(3, "video", 3),
        ]
        self.write_project(shots)
        with self.assertRaises(CreativeHoldError):
            validate_project(self.project)

    def test_manifest_requires_https_provenance(self):
        shots = [
            self.shot(1, "video", 3),
            self.shot(2, "image", 3),
            self.shot(3, "video", 3),
        ]
        shots[0]["source_url"] = "http://example.org/source"
        self.write_project(shots)
        with self.assertRaises(ValueError):
            validate_project(self.project)

    def test_manifest_requires_narration_and_captions_before_render(self):
        shots = [
            self.shot(1, "video", 3),
            self.shot(2, "image", 3),
            self.shot(3, "video", 3),
        ]
        (self.project / "media_first_manifest.json").write_text(
            json.dumps({"mode": MODE, "shots": shots})
        )
        with self.assertRaises(FileNotFoundError):
            validate_project(self.project)


if __name__ == "__main__":
    unittest.main()
