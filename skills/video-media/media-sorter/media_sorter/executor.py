"""Safe plan execution, CSV reporting, JSON manifest recording, and full undo."""

from __future__ import annotations

import csv
import json
import os
import shutil
import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from .hashing import full_sha256
from .types import OperationMode, PlannedOp, RunConfig, TransferAction

CSV_COLUMNS = (
    "action",
    "reason",
    "media_type",
    "bundle_id",
    "detected_date",
    "date_source",
    "size_bytes",
    "src",
    "dst",
    "duplicate_of",
)


@dataclass
class RunSummary:
    dry_run: bool
    counts_by_action: dict[str, int]
    completed: int = 0
    errors: list[str] = field(default_factory=list)
    manifest_path: Path | None = None
    pruned_dirs: int = 0


def _norm_key(path: Path) -> str:
    return os.path.normcase(str(path.resolve()))


def write_csv_report(ops: list[PlannedOp], report_path: Path) -> Path:
    """Write a UTF-8 CSV preview/audit report for planned operations."""
    resolved = report_path.expanduser().resolve()
    resolved.parent.mkdir(parents=True, exist_ok=True)
    with resolved.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_COLUMNS)
        for op in ops:
            dt_str = (
                op.date_info.dt.strftime("%Y-%m-%d %H:%M:%S")
                if op.date_info.has_time
                else op.date_info.dt.strftime("%Y-%m-%d")
            )
            writer.writerow(
                [
                    op.action,
                    op.reason,
                    op.media_type,
                    op.bundle_id,
                    dt_str,
                    op.date_info.source.value,
                    op.size,
                    str(op.src),
                    str(op.dst) if op.dst is not None else "",
                    str(op.duplicate_of) if op.duplicate_of is not None else "",
                ]
            )
    return resolved


def _ensure_dir_tracked(target_dir: Path, created_dirs: list[str], created_keys: set[str]) -> None:
    """Create target_dir and record every newly created directory (parent-first)."""
    to_create: list[Path] = []
    cur = target_dir.resolve()
    while not cur.exists():
        to_create.append(cur)
        parent = cur.parent
        if parent == cur:
            break
        cur = parent
    for d in reversed(to_create):
        d.mkdir(exist_ok=True)
        key = _norm_key(d)
        if key not in created_keys:
            created_keys.add(key)
            created_dirs.append(str(d))


def _move_with_two_phase(
    pairs: list[tuple[Path, Path, dict[str, Any]]],
    created_dirs: list[str],
    created_keys: set[str],
    errors: list[str],
    completed_records: list[dict[str, Any]],
) -> int:
    """
    Execute a batch of move/rename operations safely, handling cycles and Windows
    case-only renames via two-phase temp staging.
    """
    if not pairs:
        return 0

    active_src_keys = {_norm_key(src) for src, _dst, _rec in pairs}
    staged_items: list[tuple[Path, Path, Path, dict[str, Any]]] = []  # (orig_src, tmp_path, dst, rec)
    direct_items: list[tuple[Path, Path, dict[str, Any]]] = []

    for src, dst, rec in pairs:
        if _norm_key(dst) in active_src_keys:
            tmp_path = src.with_name(f".__ms_tmp_{uuid.uuid4().hex}{src.suffix}")
            staged_items.append((src, tmp_path, dst, rec))
        else:
            direct_items.append((src, dst, rec))

    # Phase 1: move all cycle/case-only sources to unique sibling temp paths.
    active_staged: list[tuple[Path, Path, Path, dict[str, Any]]] = []
    for orig_src, tmp_path, dst, rec in staged_items:
        try:
            if not orig_src.exists():
                errors.append(f"Missing source: {orig_src}")
                continue
            os.replace(orig_src, tmp_path)
            active_staged.append((orig_src, tmp_path, dst, rec))
        except OSError as exc:
            errors.append(f"Stage failed {orig_src} -> {tmp_path}: {exc}")

    completed = 0

    # Phase 2a: move non-staged items (guaranteed destinations are not in active_src_keys).
    for src, dst, rec in direct_items:
        try:
            if not src.exists():
                errors.append(f"Missing source: {src}")
                continue
            if dst.exists():
                errors.append(f"Refusing to overwrite existing destination: {dst}")
                continue
            _ensure_dir_tracked(dst.parent, created_dirs, created_keys)
            shutil.move(str(src), str(dst))
            completed_records.append(rec)
            completed += 1
        except OSError as exc:
            errors.append(f"Move failed {src} -> {dst}: {exc}")

    # Phase 2b: move staged items from temp paths to final destinations.
    for orig_src, tmp_path, dst, rec in active_staged:
        try:
            if dst.exists():
                # Restore original name if destination unexpectedly exists.
                try:
                    if not orig_src.exists():
                        os.replace(tmp_path, orig_src)
                except OSError:
                    pass
                errors.append(f"Refusing to overwrite existing destination: {dst}")
                continue
            _ensure_dir_tracked(dst.parent, created_dirs, created_keys)
            shutil.move(str(tmp_path), str(dst))
            completed_records.append(rec)
            completed += 1
        except OSError as exc:
            # Attempt rollback of temp file to original path.
            try:
                if tmp_path.exists() and not orig_src.exists():
                    os.replace(tmp_path, orig_src)
            except OSError:
                pass
            errors.append(f"Finalize move failed {orig_src} -> {dst}: {exc}")

    return completed


def _prune_empty_dirs(root: Path) -> int:
    """Remove empty subdirectories beneath root (never removing root itself)."""
    pruned = 0
    root_key = _norm_key(root)
    for dirpath, _dirnames, _filenames in os.walk(root, topdown=False):
        dp = Path(dirpath)
        if _norm_key(dp) == root_key:
            continue
        try:
            if not any(dp.iterdir()):
                dp.rmdir()
                pruned += 1
        except OSError:
            continue
    return pruned


def execute_plan(ops: list[PlannedOp], config: RunConfig, manifest_dir: Path) -> RunSummary:
    """Execute planned operations (or summarize only if config.dry_run is True)."""
    counts = dict(Counter(op.action for op in ops))
    if config.dry_run:
        return RunSummary(dry_run=True, counts_by_action=counts)

    created_dirs: list[str] = []
    created_keys: set[str] = set()
    completed_records: list[dict[str, Any]] = []
    errors: list[str] = []
    completed = 0

    move_pairs: list[tuple[Path, Path, dict[str, Any]]] = []
    copy_ops: list[PlannedOp] = []

    for op in ops:
        if op.dst is None:
            continue
        if op.action in ("move", "rename"):
            rec = {
                "op": op.action,
                "src": str(op.src),
                "dst": str(op.dst),
                "size": op.size,
                "media_type": op.media_type,
                "bundle_id": op.bundle_id,
            }
            move_pairs.append((op.src, op.dst, rec))
        elif op.action == "copy":
            copy_ops.append(op)

    # 1. Execute moves/renames with two-phase cycle & case-only safety.
    completed += _move_with_two_phase(move_pairs, created_dirs, created_keys, errors, completed_records)

    # 2. Execute copies (never overwriting existing files).
    for op in copy_ops:
        assert op.dst is not None
        try:
            if not op.src.exists():
                errors.append(f"Missing source: {op.src}")
                continue
            if op.dst.exists():
                errors.append(f"Refusing to overwrite existing destination: {op.dst}")
                continue
            _ensure_dir_tracked(op.dst.parent, created_dirs, created_keys)
            shutil.copy2(op.src, op.dst)
            digest = full_sha256(op.dst)
            completed_records.append(
                {
                    "op": "copy",
                    "src": str(op.src),
                    "dst": str(op.dst),
                    "size": op.size,
                    "sha256": digest,
                    "media_type": op.media_type,
                    "bundle_id": op.bundle_id,
                }
            )
            completed += 1
        except OSError as exc:
            errors.append(f"Copy failed {op.src} -> {op.dst}: {exc}")

    # 3. Optional pruning of empty source directories after move sort.
    pruned_dirs = 0
    if config.prune_empty_dirs and config.mode == OperationMode.SORT and config.action == TransferAction.MOVE:
        pruned_dirs = _prune_empty_dirs(config.source.expanduser().resolve())

    # 4. Write JSON manifest so the entire run can be undone cleanly.
    manifest_dir_resolved = manifest_dir.expanduser().resolve()
    manifest_dir_resolved.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    manifest_path = manifest_dir_resolved / f"run_{ts}.json"
    manifest_payload = {
        "version": 1,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "source": str(config.source.expanduser().resolve()),
        "dest": str(config.dest.expanduser().resolve()) if config.dest else None,
        "mode": config.mode.value,
        "action": config.action.value,
        "layout": config.layout.value,
        "rename_style": config.rename_style.value,
        "prefix": config.prefix,
        "duplicate_policy": config.duplicate_policy.value,
        "created_dirs": created_dirs,
        "operations": completed_records,
        "errors": errors,
    }
    manifest_path.write_text(json.dumps(manifest_payload, indent=2), encoding="utf-8")

    return RunSummary(
        dry_run=False,
        counts_by_action=counts,
        completed=completed,
        errors=errors,
        manifest_path=manifest_path,
        pruned_dirs=pruned_dirs,
    )


def undo_manifest(manifest_path: Path, dry_run: bool = True) -> dict[str, Any]:
    """
    Revert a completed run from its JSON manifest.

    In dry_run mode, reports what would be restored/deleted without changing disk.
    """
    mpath = manifest_path.expanduser().resolve()
    if not mpath.exists():
        raise FileNotFoundError(f"Manifest not found: {mpath}")

    data = json.loads(mpath.read_text(encoding="utf-8"))
    operations: list[dict[str, Any]] = list(reversed(data.get("operations") or []))
    created_dirs: list[str] = list(reversed(data.get("created_dirs") or []))

    move_back_pairs: list[tuple[Path, Path, dict[str, Any]]] = []
    copy_deletes: list[dict[str, Any]] = []

    for rec in operations:
        op_type = rec.get("op")
        src = Path(rec["src"])
        dst = Path(rec["dst"])
        if op_type in ("move", "rename"):
            # Reverse direction: dst -> src
            move_back_pairs.append((dst, src, rec))
        elif op_type == "copy":
            copy_deletes.append(rec)

    if dry_run:
        return {
            "dry_run": True,
            "manifest": str(mpath),
            "would_restore_moves": len(move_back_pairs),
            "would_delete_copies": len(copy_deletes),
            "would_check_dirs": len(created_dirs),
            "errors": [],
        }

    errors: list[str] = []
    dummy_dirs: list[str] = []
    dummy_keys: set[str] = set()
    moved_records: list[dict[str, Any]] = []

    restored_moves = _move_with_two_phase(
        move_back_pairs,
        dummy_dirs,
        dummy_keys,
        errors,
        moved_records,
    )

    deleted_copies = 0
    for rec in copy_deletes:
        dst = Path(rec["dst"])
        expected_size = rec.get("size")
        expected_sha = rec.get("sha256")
        try:
            if not dst.exists():
                errors.append(f"Copied file already missing: {dst}")
                continue
            if expected_size is not None and dst.stat().st_size != expected_size:
                errors.append(f"Refusing to delete modified copy (size mismatch): {dst}")
                continue
            if expected_sha and full_sha256(dst) != expected_sha:
                errors.append(f"Refusing to delete modified copy (hash mismatch): {dst}")
                continue
            dst.unlink()
            deleted_copies += 1
        except OSError as exc:
            errors.append(f"Delete copy failed {dst}: {exc}")

    removed_dirs = 0
    for d_str in created_dirs:
        d = Path(d_str)
        try:
            if d.exists() and d.is_dir() and not any(d.iterdir()):
                d.rmdir()
                removed_dirs += 1
        except OSError:
            continue

    return {
        "dry_run": False,
        "manifest": str(mpath),
        "restored_moves": restored_moves,
        "deleted_copies": deleted_copies,
        "removed_dirs": removed_dirs,
        "errors": errors,
    }
