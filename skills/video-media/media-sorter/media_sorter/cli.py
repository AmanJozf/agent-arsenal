"""Command-line interface for media-sorter."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Sequence

from .dates import HEIF_ENABLED
from .executor import execute_plan, undo_manifest, write_csv_report
from .pairing import scan_and_bundle
from .planner import build_plan
from .types import (
    DuplicatePolicy,
    LayoutRule,
    OperationMode,
    RenameStyle,
    RunConfig,
    TransferAction,
)

DEFAULT_MANIFEST_DIR = Path(__file__).resolve().parent.parent / "manifests"


def _fmt_bytes(num_bytes: int) -> str:
    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{num_bytes} B"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sort_media.py",
        description="Organize and rename photos, HEIC, Live Photos, and videos by real capture date.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # inspect
    p_ins = sub.add_parser("inspect", help="Audit a folder (dates, sources, HEIC/Live Photos, duplicates).")
    p_ins.add_argument("source", type=Path, help="Folder to inspect.")
    p_ins.add_argument("--no-recursive", action="store_true", help="Do not scan subfolders.")
    p_ins.add_argument("--workers", type=int, default=8, help="Parallel metadata worker threads (default: 8).")
    p_ins.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    # run
    p_run = sub.add_parser("run", help="Plan (dry-run by default) or apply sorting/renaming.")
    p_run.add_argument("source", type=Path, help="Source folder to scan.")
    p_run.add_argument("--dest", type=Path, default=None, help="Destination root (sort mode only; default: <source>_Sorted).")
    p_run.add_argument(
        "--mode",
        choices=[m.value for m in OperationMode],
        default=OperationMode.SORT.value,
        help="sort (into date folders) or rename-in-place (keep existing folder tree untouched).",
    )
    p_run.add_argument(
        "--action",
        choices=[a.value for a in TransferAction],
        default=TransferAction.COPY.value,
        help="In sort mode: copy (default, non-destructive) or move.",
    )
    p_run.add_argument(
        "--layout",
        choices=[l.value for l in LayoutRule],
        default=LayoutRule.YEAR_MONTH.value,
        help="Subfolder layout in sort mode (default: YYYY/MM).",
    )
    p_run.add_argument(
        "--rename",
        choices=[r.value for r in RenameStyle],
        default=RenameStyle.DATETIME.value,
        help="Filename rename pattern (default: datetime -> YYYY-MM-DD_HH-MM-SS.ext).",
    )
    p_run.add_argument("--prefix", type=str, default="", help="Optional prefix prepended to renamed filenames.")
    p_run.add_argument(
        "--duplicates",
        choices=[d.value for d in DuplicatePolicy],
        default=None,
        help="Duplicate policy: quarantine (default for sort), skip (default for rename-in-place), or keep.",
    )
    p_run.add_argument("--separate-screenshots", action="store_true", help="Put screenshots under Screenshots/<layout> in sort mode.")
    p_run.add_argument("--preserve-ext-case", action="store_true", help="Keep original extension casing instead of lowercasing.")
    p_run.add_argument("--no-recursive", action="store_true", help="Do not scan subfolders.")
    p_run.add_argument("--prune-empty-dirs", action="store_true", help="Remove empty source subfolders after sort --action move.")
    p_run.add_argument("--workers", type=int, default=8, help="Parallel metadata worker threads (default: 8).")
    p_run.add_argument("--report", type=Path, default=None, help="Write full CSV plan report to this path.")
    p_run.add_argument("--manifest-dir", type=Path, default=DEFAULT_MANIFEST_DIR, help="Directory to store JSON undo manifests.")
    p_run.add_argument("--apply", action="store_true", help="Actually execute changes (without this flag, only a dry-run preview is shown).")

    # undo
    p_undo = sub.add_parser("undo", help="Revert a previous run using its JSON manifest.")
    p_undo.add_argument("manifest", type=Path, help="Path to run_*.json manifest file.")
    p_undo.add_argument("--apply", action="store_true", help="Actually revert changes (dry-run by default).")

    return parser


def _cmd_inspect(args: argparse.Namespace) -> int:
    cfg = RunConfig(
        source=args.source,
        mode=OperationMode.RENAME_IN_PLACE,
        recursive=not args.no_recursive,
        workers=max(1, args.workers),
        dry_run=True,
    )
    scan = scan_and_bundle(cfg)

    ext_counts: Counter[str] = Counter()
    type_counts: Counter[str] = Counter()
    source_counts: Counter[str] = Counter()
    subfolder_counts: Counter[str] = Counter()
    dates = []

    for b in scan.bundles:
        for mf in b.all_files:
            ext_counts[mf.ext] += 1
            type_counts[mf.media_type] += 1
            parent_rel = str(mf.rel_path.parent)
            subfolder_counts["(root)" if parent_rel == "." else parent_rel] += 1
        source_counts[b.primary.date_info.source.value] += 1
        dates.append(b.primary.date_info.dt)

    for sc in scan.unmatched_sidecars:
        ext_counts[sc.ext] += 1
        type_counts[sc.media_type] += 1
        parent_rel = str(sc.rel_path.parent)
        subfolder_counts["(root)" if parent_rel == "." else parent_rel] += 1

    date_min = min(dates).strftime("%Y-%m-%d %H:%M:%S") if dates else None
    date_max = max(dates).strftime("%Y-%m-%d %H:%M:%S") if dates else None

    samples = []
    for b in scan.bundles[:10]:
        p = b.primary
        dt_str = (
            p.date_info.dt.strftime("%Y-%m-%d %H:%M:%S")
            if p.date_info.has_time
            else p.date_info.dt.strftime("%Y-%m-%d")
        )
        samples.append(
            {
                "rel_path": str(p.rel_path),
                "date": dt_str,
                "source": p.date_info.source.value,
                "companions": [c.path.name for c in b.companions],
                "duplicate_of": str(p.duplicate_of) if p.duplicate_of else None,
            }
        )

    if args.as_json:
        payload = {
            "source": str(scan.source),
            "heif_enabled": HEIF_ENABLED,
            "total_media_files": scan.total_media_files,
            "bundles": len(scan.bundles),
            "live_photo_pairs": scan.live_photo_pairs,
            "unmatched_sidecars": len(scan.unmatched_sidecars),
            "ignored_non_media": scan.ignored_count,
            "by_media_type": dict(type_counts.most_common()),
            "by_extension": dict(ext_counts.most_common()),
            "by_date_source": dict(source_counts.most_common()),
            "subfolders": dict(subfolder_counts.most_common()),
            "date_range": {"min": date_min, "max": date_max},
            "duplicate_count": scan.duplicate_count,
            "duplicate_bytes": scan.duplicate_bytes,
            "samples": samples,
        }
        print(json.dumps(payload, indent=2))
        return 0

    print(f"Inspect report: {scan.source}")
    print(f"HEIC/HEIF support: {'enabled (pillow-heif)' if HEIF_ENABLED else 'disabled'}")
    print(f"Total media files: {scan.total_media_files} ({len(scan.bundles)} bundles, {scan.live_photo_pairs} Live Photo pairs)")
    print(f"Unmatched sidecars: {len(scan.unmatched_sidecars)} | Ignored non-media: {scan.ignored_count}")
    if date_min and date_max:
        print(f"Date range: {date_min}  ->  {date_max}")
    print(f"Exact duplicates (primaries): {scan.duplicate_count} ({_fmt_bytes(scan.duplicate_bytes)} reclaimable)")

    print("\nBy media type:")
    for k, v in type_counts.most_common():
        print(f"  {k:<12} {v}")

    print("\nBy extension:")
    for k, v in ext_counts.most_common():
        print(f"  {k:<12} {v}")

    print("\nBy date source (primaries):")
    for k, v in source_counts.most_common():
        print(f"  {k:<22} {v}")

    print(f"\nSubfolders ({len(subfolder_counts)}):")
    for k, v in subfolder_counts.most_common(20):
        print(f"  {v:>5}  {k}")
    if len(subfolder_counts) > 20:
        print(f"  ... and {len(subfolder_counts) - 20} more")

    print("\nSample resolved dates (up to 10):")
    for s in samples:
        pair_note = f"  [+{', '.join(s['companions'])}]" if s["companions"] else ""
        dup_note = "  [DUPLICATE]" if s["duplicate_of"] else ""
        print(f"  {s['date']}  ({s['source']})  {s['rel_path']}{pair_note}{dup_note}")

    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    mode = OperationMode(args.mode)
    if args.duplicates is None:
        dup_policy = (
            DuplicatePolicy.QUARANTINE if mode == OperationMode.SORT else DuplicatePolicy.SKIP
        )
    else:
        dup_policy = DuplicatePolicy(args.duplicates)

    cfg = RunConfig(
        source=args.source,
        dest=args.dest,
        mode=mode,
        action=TransferAction(args.action),
        layout=LayoutRule(args.layout),
        rename_style=RenameStyle(args.rename),
        prefix=args.prefix,
        duplicate_policy=dup_policy,
        separate_screenshots=args.separate_screenshots,
        lowercase_ext=not args.preserve_ext_case,
        recursive=not args.no_recursive,
        prune_empty_dirs=args.prune_empty_dirs,
        workers=max(1, args.workers),
        dry_run=not args.apply,
        report_path=args.report,
        manifest_dir=args.manifest_dir,
    )

    scan = scan_and_bundle(cfg)
    ops = build_plan(scan, cfg)

    report_written: Path | None = None
    if cfg.report_path is not None:
        report_written = write_csv_report(ops, cfg.report_path)

    summary = execute_plan(ops, cfg, cfg.manifest_dir or DEFAULT_MANIFEST_DIR)

    header = "DRY RUN PREVIEW (no files changed)" if summary.dry_run else "APPLIED CHANGES"
    print(f"=== {header} ===")
    print(f"Source: {scan.source}")
    print(f"Mode: {cfg.mode.value} | Rename: {cfg.rename_style.value} | Duplicates: {cfg.duplicate_policy.value}")
    if cfg.mode == OperationMode.SORT:
        dest_display = cfg.dest.expanduser().resolve() if cfg.dest else scan.source.with_name(f"{scan.source.name}_Sorted")
        print(f"Dest: {dest_display} | Action: {cfg.action.value} | Layout: {cfg.layout.value}")
    print(f"Bundles: {len(scan.bundles)} | Live Photo pairs: {scan.live_photo_pairs}")

    print("\nPlanned counts by action:")
    for action, count in sorted(summary.counts_by_action.items()):
        print(f"  {action:<24} {count}")

    active_samples = [op for op in ops if op.dst is not None and op.action in ("copy", "move", "rename")][:12]
    if active_samples:
        print("\nSample mappings (up to 12):")
        for op in active_samples:
            print(f"  [{op.action}] {op.src}  ->  {op.dst}  ({op.date_info.source.value})")

    if report_written is not None:
        print(f"\nCSV report written: {report_written}")

    if not summary.dry_run:
        print(f"\nCompleted operations: {summary.completed}")
        if summary.pruned_dirs:
            print(f"Pruned empty directories: {summary.pruned_dirs}")
        if summary.manifest_path:
            print(f"Undo manifest: {summary.manifest_path}")
        if summary.errors:
            print(f"\nErrors ({len(summary.errors)}):")
            for err in summary.errors[:20]:
                print(f"  - {err}")
            return 1
    else:
        print("\nRe-run with --apply to execute these changes.")

    return 0


def _cmd_undo(args: argparse.Namespace) -> int:
    result = undo_manifest(args.manifest, dry_run=not args.apply)
    if result["dry_run"]:
        print(f"=== UNDO DRY RUN (no files changed) ===")
        print(f"Manifest: {result['manifest']}")
        print(f"Would restore moves/renames: {result['would_restore_moves']}")
        print(f"Would delete copies:         {result['would_delete_copies']}")
        print(f"Would check created dirs:    {result['would_check_dirs']}")
        print("\nRe-run with --apply to revert.")
        return 0

    print("=== UNDO APPLIED ===")
    print(f"Manifest: {result['manifest']}")
    print(f"Restored moves/renames: {result['restored_moves']}")
    print(f"Deleted copies:         {result['deleted_copies']}")
    print(f"Removed empty dirs:     {result['removed_dirs']}")
    if result["errors"]:
        print(f"\nErrors ({len(result['errors'])}):")
        for err in result["errors"][:20]:
            print(f"  - {err}")
        return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "inspect":
            return _cmd_inspect(args)
        if args.command == "run":
            return _cmd_run(args)
        if args.command == "undo":
            return _cmd_undo(args)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0
