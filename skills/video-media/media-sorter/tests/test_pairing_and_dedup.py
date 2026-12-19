"""Tests for Live Photo pairing, sidecar handling, deduplication, and idempotency."""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from media_sorter.executor import execute_plan
from media_sorter.pairing import scan_and_bundle
from media_sorter.planner import build_plan
from media_sorter.types import (
    DateSource,
    DuplicatePolicy,
    LayoutRule,
    OperationMode,
    RenameStyle,
    RunConfig,
    TransferAction,
)


def _save_jpeg_with_exif(path: Path, dto: str, color: tuple[int, int, int]) -> None:
    img = Image.new("RGB", (12, 12), color=color)
    exif = img.getexif()
    exif.get_ifd(0x8769)[36867] = dto
    img.save(path, format="JPEG", exif=exif.tobytes())


class TestPairingAndDedup(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.manifests = self.root / "manifests"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_live_photo_bundle_and_burst_collision_suffix(self) -> None:
        import pillow_heif

        pillow_heif.register_heif_opener()

        src = self.root / "src"
        src.mkdir()

        # Two distinct Live Photo bundles sharing the EXACT same EXIF second (burst).
        for stem, color in (("IMG_1001", (255, 0, 0)), ("IMG_1002", (0, 255, 0))):
            heic = src / f"{stem}.HEIC"
            img = Image.new("RGB", (16, 16), color=color)
            exif = img.getexif()
            exif.get_ifd(0x8769)[36867] = "2025:04:12 14:30:05"
            img.save(heic, format="HEIF", exif=exif.tobytes())
            (src / f"{stem}.MOV").write_bytes(b"fake-mov-data-" + stem.encode())
            (src / f"{stem}.AAE").write_text(f"sidecar-{stem}", encoding="utf-8")

        # Standalone .MOV and unmatched .AAE
        (src / "VID_20250413_090000.MOV").write_bytes(b"standalone-video-bytes")
        (src / "ORPHAN.AAE").write_text("orphan", encoding="utf-8")

        cfg = RunConfig(
            source=src,
            mode=OperationMode.RENAME_IN_PLACE,
            rename_style=RenameStyle.DATETIME,
            duplicate_policy=DuplicatePolicy.SKIP,
            dry_run=True,
        )
        scan = scan_and_bundle(cfg)
        self.assertEqual(scan.live_photo_pairs, 2)
        self.assertEqual(len(scan.unmatched_sidecars), 1)

        ops = build_plan(scan, cfg)
        ops_by_src = {op.src.name: op for op in ops}

        # Bundle 1 gets base stem; Bundle 2 gets _001 across all 3 files simultaneously.
        self.assertEqual(ops_by_src["IMG_1001.HEIC"].dst.name, "2025-04-12_14-30-05.heic")
        self.assertEqual(ops_by_src["IMG_1001.MOV"].dst.name, "2025-04-12_14-30-05.mov")
        self.assertEqual(ops_by_src["IMG_1001.AAE"].dst.name, "2025-04-12_14-30-05.aae")
        self.assertEqual(ops_by_src["IMG_1001.MOV"].date_info.source, DateSource.PAIRED_PRIMARY)

        self.assertEqual(ops_by_src["IMG_1002.HEIC"].dst.name, "2025-04-12_14-30-05_001.heic")
        self.assertEqual(ops_by_src["IMG_1002.MOV"].dst.name, "2025-04-12_14-30-05_001.mov")
        self.assertEqual(ops_by_src["IMG_1002.AAE"].dst.name, "2025-04-12_14-30-05_001.aae")

        # Standalone .MOV renamed independently; orphan .AAE skipped.
        self.assertEqual(ops_by_src["VID_20250413_090000.MOV"].dst.name, "2025-04-13_09-00-00.mov")
        self.assertEqual(ops_by_src["ORPHAN.AAE"].action, "skip_unmatched_sidecar")
        self.assertIsNone(ops_by_src["ORPHAN.AAE"].dst)

    def test_exact_duplicates_vs_same_size_different_bytes(self) -> None:
        src = self.root / "src"
        sub = src / "nested"
        sub.mkdir(parents=True)

        orig = src / "IMG_20240101_120000.jpg"
        _save_jpeg_with_exif(orig, "2024:01:01 12:00:00", (10, 20, 30))

        # Exact byte duplicate inside nested subfolder.
        dup = sub / "copy_of_img.jpg"
        shutil.copy2(orig, dup)

        # Same file size, different bytes (must NOT be flagged duplicate).
        raw = orig.read_bytes()
        flipped = bytearray(raw)
        mid = len(flipped) // 2
        flipped[mid] ^= 0xFF
        same_size_diff = sub / "same_size_diff.jpg"
        same_size_diff.write_bytes(bytes(flipped))
        self.assertEqual(orig.stat().st_size, same_size_diff.stat().st_size)

        cfg = RunConfig(
            source=src,
            dest=self.root / "dest",
            mode=OperationMode.SORT,
            action=TransferAction.COPY,
            layout=LayoutRule.YEAR_MONTH,
            duplicate_policy=DuplicatePolicy.QUARANTINE,
            dry_run=True,
        )
        scan = scan_and_bundle(cfg)
        self.assertEqual(scan.duplicate_count, 1)

        ops = build_plan(scan, cfg)
        ops_by_src = {op.src: op for op in ops}
        self.assertIn("_Duplicates", str(ops_by_src[dup].dst))
        self.assertNotIn("_Duplicates", str(ops_by_src[same_size_diff].dst))

    def test_rerun_idempotency_skips_already_exists(self) -> None:
        src = self.root / "src"
        dest = self.root / "dest"
        src.mkdir()
        _save_jpeg_with_exif(src / "photo.jpg", "2024:09:05 11:22:33", (55, 66, 77))

        cfg1 = RunConfig(
            source=src,
            dest=dest,
            mode=OperationMode.SORT,
            action=TransferAction.COPY,
            layout=LayoutRule.YEAR_MONTH,
            rename_style=RenameStyle.DATETIME,
            dry_run=False,
        )
        res1 = execute_plan(build_plan(scan_and_bundle(cfg1), cfg1), cfg1, self.manifests)
        self.assertEqual(res1.completed, 1)
        expected = dest / "2024" / "09" / "2024-09-05_11-22-33.jpg"
        self.assertTrue(expected.exists())

        # Re-run should detect identical destination and skip rather than creating _001.
        cfg2 = RunConfig(
            source=src,
            dest=dest,
            mode=OperationMode.SORT,
            action=TransferAction.COPY,
            layout=LayoutRule.YEAR_MONTH,
            rename_style=RenameStyle.DATETIME,
            dry_run=True,
        )
        ops2 = build_plan(scan_and_bundle(cfg2), cfg2)
        self.assertEqual(len(ops2), 1)
        self.assertEqual(ops2[0].action, "skip_already_exists")
        self.assertFalse((dest / "2024" / "09" / "2024-09-05_11-22-33_001.jpg").exists())


if __name__ == "__main__":
    unittest.main()
