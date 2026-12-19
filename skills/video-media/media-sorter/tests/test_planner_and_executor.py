"""End-to-end tests for sort, rename-in-place, cycles, case-only renames, undo, and CLI."""

from __future__ import annotations

import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from media_sorter.executor import execute_plan, undo_manifest, write_csv_report
from media_sorter.pairing import scan_and_bundle
from media_sorter.planner import build_plan
from media_sorter.types import (
    DateResolution,
    DateSource,
    DuplicatePolicy,
    LayoutRule,
    OperationMode,
    PlannedOp,
    RenameStyle,
    RunConfig,
    TransferAction,
)
from datetime import datetime


def _save_jpeg(path: Path, dto: str, color: tuple[int, int, int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (10, 10), color=color)
    exif = img.getexif()
    exif.get_ifd(0x8769)[36867] = dto
    img.save(path, format="JPEG", exif=exif.tobytes())


class TestPlannerAndExecutor(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.manifests = self.root / "manifests"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_sort_copy_and_move_with_undo(self) -> None:
        src = self.root / "src"
        dest_copy = self.root / "dest_copy"
        p1 = src / "trip" / "IMG_001.JPG"
        p2 = src / "IMG_002.JPG"
        _save_jpeg(p1, "2024:03:15 10:00:00", (200, 10, 10))
        _save_jpeg(p2, "2025:11:20 21:30:45", (10, 200, 10))

        # COPY sort + undo
        cfg_copy = RunConfig(
            source=src,
            dest=dest_copy,
            mode=OperationMode.SORT,
            action=TransferAction.COPY,
            layout=LayoutRule.YEAR_MONTH,
            rename_style=RenameStyle.DATETIME,
            dry_run=False,
        )
        summary_copy = execute_plan(build_plan(scan_and_bundle(cfg_copy), cfg_copy), cfg_copy, self.manifests)
        self.assertEqual(summary_copy.completed, 2)
        self.assertEqual(summary_copy.errors, [])
        self.assertTrue((dest_copy / "2024" / "03" / "2024-03-15_10-00-00.jpg").exists())
        self.assertTrue((dest_copy / "2025" / "11" / "2025-11-20_21-30-45.jpg").exists())
        self.assertTrue(p1.exists() and p2.exists())

        assert summary_copy.manifest_path is not None
        undo_res = undo_manifest(summary_copy.manifest_path, dry_run=False)
        self.assertEqual(undo_res["deleted_copies"], 2)
        self.assertEqual(undo_res["errors"], [])
        self.assertFalse(dest_copy.exists())
        self.assertTrue(p1.exists() and p2.exists())

        # MOVE sort + prune empty dirs + undo
        dest_move = self.root / "dest_move"
        cfg_move = RunConfig(
            source=src,
            dest=dest_move,
            mode=OperationMode.SORT,
            action=TransferAction.MOVE,
            layout=LayoutRule.YEAR_MONTH,
            rename_style=RenameStyle.DATETIME,
            prune_empty_dirs=True,
            dry_run=False,
        )
        summary_move = execute_plan(build_plan(scan_and_bundle(cfg_move), cfg_move), cfg_move, self.manifests)
        self.assertEqual(summary_move.completed, 2)
        self.assertEqual(summary_move.errors, [])
        self.assertEqual(summary_move.pruned_dirs, 1)
        self.assertFalse(p1.exists())
        self.assertFalse((src / "trip").exists())

        assert summary_move.manifest_path is not None
        undo_move = undo_manifest(summary_move.manifest_path, dry_run=False)
        self.assertEqual(undo_move["restored_moves"], 2)
        self.assertEqual(undo_move["errors"], [])
        self.assertTrue(p1.exists() and p2.exists())
        self.assertFalse(dest_move.exists())

    def test_rename_in_place_preserves_subfolders_and_undo(self) -> None:
        src = self.root / "album"
        f1 = src / "Berlin Trip" / "Day 1" / "DSC001.JPG"
        f2 = src / "Berlin Trip" / "2024-05-01_already.jpg"
        _save_jpeg(f1, "2024:05:01 09:10:11", (10, 10, 200))
        _save_jpeg(f2, "2024:05:01 12:00:00", (200, 200, 10))

        cfg = RunConfig(
            source=src,
            mode=OperationMode.RENAME_IN_PLACE,
            rename_style=RenameStyle.DATE_ORIG,
            duplicate_policy=DuplicatePolicy.SKIP,
            dry_run=False,
        )
        ops = build_plan(scan_and_bundle(cfg), cfg)
        summary = execute_plan(ops, cfg, self.manifests)
        # f1 renamed, f2 already has date prefix so skipped unchanged.
        self.assertEqual(summary.completed, 1)
        self.assertEqual(summary.counts_by_action.get("skip_unchanged"), 1)
        self.assertEqual(summary.errors, [])

        # Folder names untouched; f2 NOT double-prefixed.
        self.assertTrue((src / "Berlin Trip" / "Day 1" / "2024-05-01_DSC001.jpg").exists())
        self.assertTrue((src / "Berlin Trip" / "2024-05-01_already.jpg").exists())

        assert summary.manifest_path is not None
        undo_res = undo_manifest(summary.manifest_path, dry_run=False)
        self.assertEqual(undo_res["restored_moves"], 1)
        self.assertEqual(undo_res["errors"], [])
        self.assertTrue(f1.exists() and f2.exists())

    def test_case_only_rename_and_circular_swap(self) -> None:
        src = self.root / "cycles"
        src.mkdir()
        a = src / "a.jpg"
        b = src / "b.jpg"
        c = src / "IMG.JPG"
        a.write_bytes(b"content-A")
        b.write_bytes(b"content-B")
        c.write_bytes(b"content-C")

        dt_info = DateResolution(dt=datetime(2025, 1, 1, 12, 0, 0), source=DateSource.EXIF_ORIGINAL, has_time=True)
        ops = [
            PlannedOp("b1", a, b, "rename", "swap", dt_info, 9, "photo"),
            PlannedOp("b2", b, a, "rename", "swap", dt_info, 9, "photo"),
            PlannedOp("b3", c, src / "img.jpg", "rename", "case-only", dt_info, 9, "photo"),
        ]
        cfg = RunConfig(source=src, mode=OperationMode.RENAME_IN_PLACE, dry_run=False)
        summary = execute_plan(ops, cfg, self.manifests)
        self.assertEqual(summary.completed, 3)
        self.assertEqual(summary.errors, [])
        self.assertEqual(a.read_bytes(), b"content-B")
        self.assertEqual(b.read_bytes(), b"content-A")
        entries = {p.name for p in src.iterdir()}
        self.assertIn("img.jpg", entries)
        self.assertEqual((src / "img.jpg").read_bytes(), b"content-C")

        # Undo restores original contents and exact casing.
        assert summary.manifest_path is not None
        undo_res = undo_manifest(summary.manifest_path, dry_run=False)
        self.assertEqual(undo_res["restored_moves"], 3)
        self.assertEqual(undo_res["errors"], [])
        self.assertEqual(a.read_bytes(), b"content-A")
        self.assertEqual(b.read_bytes(), b"content-B")
        self.assertIn("IMG.JPG", {p.name for p in src.iterdir()})

    def test_dry_run_csv_and_zero_changes(self) -> None:
        src = self.root / "src"
        dest = self.root / "dest"
        report = self.root / "preview.csv"
        p = src / "one.jpg"
        _save_jpeg(p, "2024:07:20 15:00:00", (99, 88, 77))

        cfg = RunConfig(
            source=src,
            dest=dest,
            mode=OperationMode.SORT,
            action=TransferAction.MOVE,
            dry_run=True,
        )
        ops = build_plan(scan_and_bundle(cfg), cfg)
        write_csv_report(ops, report)
        summary = execute_plan(ops, cfg, self.manifests)

        self.assertTrue(summary.dry_run)
        self.assertTrue(p.exists())
        self.assertFalse(dest.exists())
        self.assertTrue(report.exists())
        with report.open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["action"], "move")
        self.assertEqual(rows[0]["date_source"], "exif_original")

    def test_cli_smoke_inspect_run_undo(self) -> None:
        src = self.root / "cli_src"
        dest = self.root / "cli_dest"
        manifest_dir = self.root / "cli_manifests"
        _save_jpeg(src / "pic.JPG", "2025:06:01 10:20:30", (123, 45, 67))
        script = str(REPO_ROOT / "sort_media.py")

        ins = subprocess.run([sys.executable, script, "inspect", str(src), "--json"], capture_output=True, text=True, check=False)
        self.assertEqual(ins.returncode, 0, ins.stderr)
        self.assertIn('"total_media_files": 1', ins.stdout)

        dry = subprocess.run(
            [sys.executable, script, "run", str(src), "--dest", str(dest), "--manifest-dir", str(manifest_dir)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertFalse(dest.exists())

        apply_run = subprocess.run(
            [sys.executable, script, "run", str(src), "--dest", str(dest), "--manifest-dir", str(manifest_dir), "--apply"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(apply_run.returncode, 0, apply_run.stderr)
        self.assertTrue((dest / "2025" / "06" / "2025-06-01_10-20-30.jpg").exists())

        manifests = list(manifest_dir.glob("run_*.json"))
        self.assertEqual(len(manifests), 1)

        undo_cmd = subprocess.run(
            [sys.executable, script, "undo", str(manifests[0]), "--apply"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(undo_cmd.returncode, 0, undo_cmd.stderr)
        self.assertFalse(dest.exists())


if __name__ == "__main__":
    unittest.main()
