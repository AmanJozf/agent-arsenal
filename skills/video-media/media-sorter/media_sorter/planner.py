"""Pure planning engine: computes destination paths, renames, duplicates, and collisions."""

from __future__ import annotations

import os
import re
from datetime import datetime
from pathlib import Path

from .hashing import full_sha256
from .pairing import ScanResult
from .types import (
    DateResolution,
    DuplicatePolicy,
    LayoutRule,
    MediaBundle,
    OperationMode,
    PlannedOp,
    RenameStyle,
    RunConfig,
    TransferAction,
)

_WINDOWS_INVALID_CHARS = re.compile(r'[<>:"/\\|?*]')


def _norm_key(path: Path) -> str:
    return os.path.normcase(str(path.resolve()))


def _layout_subdir(dt: datetime, layout: LayoutRule) -> Path:
    if layout == LayoutRule.YEAR_MONTH:
        return Path(dt.strftime("%Y")) / dt.strftime("%m")
    if layout == LayoutRule.YEAR_YMONTH:
        return Path(dt.strftime("%Y")) / dt.strftime("%Y-%m")
    if layout == LayoutRule.YEAR_MONTH_DAY:
        return Path(dt.strftime("%Y")) / dt.strftime("%m") / dt.strftime("%d")
    if layout == LayoutRule.YEAR:
        return Path(dt.strftime("%Y"))
    return Path(".")


def _sanitize_stem(stem: str) -> str:
    cleaned = _WINDOWS_INVALID_CHARS.sub("_", stem).strip(" .")
    return cleaned or "media"


def _already_starts_with_stamp(orig_stem: str, date_prefix: str, compact_prefix: str) -> bool:
    low = orig_stem.lower()
    if low == date_prefix.lower() or low.startswith(date_prefix.lower() + "_") or low.startswith(date_prefix.lower() + "-") or low.startswith(date_prefix.lower() + " "):
        return True
    if compact_prefix and (low == compact_prefix.lower() or low.startswith(compact_prefix.lower() + "_") or low.startswith(compact_prefix.lower() + "-")):
        return True
    return False


def build_base_stem(
    orig_stem: str,
    date_info: DateResolution,
    rename_style: RenameStyle,
    prefix: str = "",
) -> str:
    """Compute target stem (before any collision suffix or extension)."""
    dt = date_info.dt
    date_str = dt.strftime("%Y-%m-%d")
    dt_str = dt.strftime("%Y-%m-%d_%H-%M-%S")
    compact_date = dt.strftime("%Y%m%d")
    compact_dt = dt.strftime("%Y%m%d_%H%M%S")

    if rename_style == RenameStyle.KEEP:
        base = orig_stem
    elif rename_style == RenameStyle.DATETIME:
        base = dt_str if date_info.has_time else date_str
    elif rename_style == RenameStyle.DATETIME_ORIG:
        stamp = dt_str if date_info.has_time else date_str
        compact = compact_dt if date_info.has_time else compact_date
        if _already_starts_with_stamp(orig_stem, stamp, compact):
            base = orig_stem
        else:
            base = f"{stamp}_{orig_stem}"
    elif rename_style == RenameStyle.DATE_ORIG:
        if _already_starts_with_stamp(orig_stem, date_str, compact_date):
            base = orig_stem
        else:
            base = f"{date_str}_{orig_stem}"
    else:
        base = orig_stem

    if prefix:
        if not base.lower().startswith(prefix.lower()):
            base = f"{prefix}{base}"

    return _sanitize_stem(base)


def _format_ext(path: Path, lowercase_ext: bool) -> str:
    return path.suffix.lower() if lowercase_ext else path.suffix


def _default_dest_root(config: RunConfig) -> Path:
    if config.dest is not None:
        return config.dest.expanduser().resolve()
    source = config.source.expanduser().resolve()
    return source.with_name(f"{source.name}_Sorted")


def build_plan(scan: ScanResult, config: RunConfig) -> list[PlannedOp]:
    """Generate a deterministic, conflict-free list of file operations without touching disk."""
    ops: list[PlannedOp] = []
    dest_root = _default_dest_root(config) if config.mode == OperationMode.SORT else scan.source

    is_moving = (
        config.mode == OperationMode.RENAME_IN_PLACE
        or config.action == TransferAction.MOVE
    )

    # All source paths that will potentially vacate their current location in this run.
    vacating_src_keys: set[str] = set()
    if is_moving:
        for b in scan.bundles:
            if b.primary.duplicate_of is not None and config.duplicate_policy == DuplicatePolicy.SKIP:
                continue
            for mf in b.all_files:
                vacating_src_keys.add(_norm_key(mf.path))

    # Reserved destination paths (normcased) to prevent two outputs colliding.
    reserved: set[str] = set()
    dst_hash_cache: dict[str, str] = {}
    src_hash_cache: dict[str, str] = {}

    def _get_src_hash(mf_path: Path, known: str | None = None) -> str:
        if known:
            return known
        key = _norm_key(mf_path)
        if key not in src_hash_cache:
            src_hash_cache[key] = full_sha256(mf_path)
        return src_hash_cache[key]

    def _get_dst_hash(dst_path: Path) -> str:
        key = _norm_key(dst_path)
        if key not in dst_hash_cache:
            dst_hash_cache[key] = full_sha256(dst_path)
        return dst_hash_cache[key]

    def _bundle_action_label(is_quarantine: bool) -> str:
        if is_quarantine:
            return "move" if is_moving else "copy"
        if config.mode == OperationMode.RENAME_IN_PLACE:
            return "rename"
        return config.action.value

    def _check_bundle_candidates(
        bundle: MediaBundle,
        target_dir: Path,
        base_stem: str,
        suffix_num: int,
    ) -> tuple[str, list[Path]]:
        """
        Return status ('ok' | 'already_exists' | 'collision') and candidate paths for a bundle.
        """
        suffix = f"_{suffix_num:03d}" if suffix_num > 0 else ""
        candidates: list[Path] = []
        for mf in bundle.all_files:
            ext = _format_ext(mf.path, config.lowercase_ext)
            candidates.append(target_dir / f"{base_stem}{suffix}{ext}")

        for mf, cand in zip(bundle.all_files, candidates):
            src_key = _norm_key(mf.path)
            cand_key = _norm_key(cand)

            if cand_key in reserved:
                return "collision", candidates

            # Same file on disk (either identical name or case-only rename on Windows).
            if cand_key == src_key:
                continue

            # Another moving file in this same plan currently occupies this path.
            if cand_key in vacating_src_keys:
                continue

            # An unrelated file already exists at the destination on disk.
            if cand.exists():
                try:
                    if cand.stat().st_size == mf.size:
                        if _get_src_hash(mf.path, mf.sha256) == _get_dst_hash(cand):
                            # Only treat as already_exists if primary matches identically.
                            if mf is bundle.primary:
                                return "already_exists", candidates
                            continue
                except OSError:
                    pass
                return "collision", candidates

        return "ok", candidates

    for bundle in scan.bundles:
        primary = bundle.primary
        is_dup = primary.duplicate_of is not None

        # 1. Duplicate policy handling
        if is_dup and config.duplicate_policy == DuplicatePolicy.SKIP:
            for mf in bundle.all_files:
                ops.append(
                    PlannedOp(
                        bundle_id=bundle.bundle_id,
                        src=mf.path,
                        dst=None,
                        action="skip_duplicate",
                        reason=f"exact duplicate of {primary.duplicate_of}",
                        date_info=mf.date_info,
                        size=mf.size,
                        media_type=mf.media_type,
                        duplicate_of=primary.duplicate_of,
                    )
                )
            continue

        is_quarantine = is_dup and config.duplicate_policy == DuplicatePolicy.QUARANTINE
        if is_quarantine:
            rel_parent = primary.rel_path.parent
            if config.mode == OperationMode.RENAME_IN_PLACE:
                # Never create folders in rename-in-place unless quarantine was explicitly requested.
                target_dir = primary.path.parent / "_Duplicates"
            else:
                target_dir = (
                    dest_root / "_Duplicates"
                    if rel_parent == Path(".")
                    else dest_root / "_Duplicates" / rel_parent
                )
            base_stem = _sanitize_stem(primary.path.stem)
        else:
            if config.mode == OperationMode.RENAME_IN_PLACE:
                target_dir = primary.path.parent
            else:
                subdir = _layout_subdir(primary.date_info.dt, config.layout)
                if config.separate_screenshots and primary.media_type == "screenshot":
                    target_dir = dest_root / "Screenshots" / subdir if subdir != Path(".") else dest_root / "Screenshots"
                else:
                    target_dir = dest_root / subdir if subdir != Path(".") else dest_root

            base_stem = build_base_stem(
                orig_stem=primary.path.stem,
                date_info=primary.date_info,
                rename_style=config.rename_style,
                prefix=config.prefix,
            )

        # 2. Resolve collisions across the entire bundle simultaneously.
        suffix_num = 0
        while True:
            status, candidates = _check_bundle_candidates(bundle, target_dir, base_stem, suffix_num)
            if status == "collision":
                suffix_num += 1
                continue
            break

        if status == "already_exists":
            for mf, cand in zip(bundle.all_files, candidates):
                ops.append(
                    PlannedOp(
                        bundle_id=bundle.bundle_id,
                        src=mf.path,
                        dst=cand,
                        action="skip_already_exists",
                        reason="identical file already exists at destination",
                        date_info=mf.date_info,
                        size=mf.size,
                        media_type=mf.media_type,
                        duplicate_of=primary.duplicate_of,
                    )
                )
            continue

        # Reserve every path for this bundle.
        for cand in candidates:
            reserved.add(_norm_key(cand))

        # 3. Emit planned operations for primary and companions.
        action_label = _bundle_action_label(is_quarantine)
        if is_quarantine:
            reason = f"quarantined duplicate of {primary.duplicate_of}"
        elif suffix_num > 0:
            reason = f"date={primary.date_info.source.value} (collision _{suffix_num:03d})"
        else:
            reason = f"date={primary.date_info.source.value}"

        for mf, cand in zip(bundle.all_files, candidates):
            src_key = _norm_key(mf.path)
            cand_key = _norm_key(cand)
            if src_key == cand_key and mf.path.name == cand.name:
                ops.append(
                    PlannedOp(
                        bundle_id=bundle.bundle_id,
                        src=mf.path,
                        dst=cand,
                        action="skip_unchanged",
                        reason="already at target path and name",
                        date_info=mf.date_info,
                        size=mf.size,
                        media_type=mf.media_type,
                        duplicate_of=primary.duplicate_of,
                    )
                )
                continue

            op_action = action_label
            op_reason = reason
            if src_key == cand_key and mf.path.name != cand.name:
                op_action = "rename"
                op_reason = f"{reason} (case-only rename)"
            elif mf is not primary:
                op_reason = f"paired with {primary.path.name}"

            ops.append(
                PlannedOp(
                    bundle_id=bundle.bundle_id,
                    src=mf.path,
                    dst=cand,
                    action=op_action,
                    reason=op_reason,
                    date_info=mf.date_info,
                    size=mf.size,
                    media_type=mf.media_type,
                    duplicate_of=primary.duplicate_of,
                )
            )

    # 4. Record unmatched sidecars so they are never silently moved or renamed.
    for sc in scan.unmatched_sidecars:
        ops.append(
            PlannedOp(
                bundle_id="unmatched",
                src=sc.path,
                dst=None,
                action="skip_unmatched_sidecar",
                reason="no matching photo or video in same folder",
                date_info=sc.date_info,
                size=sc.size,
                media_type=sc.media_type,
            )
        )

    return ops
