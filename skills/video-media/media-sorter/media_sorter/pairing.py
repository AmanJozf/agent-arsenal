"""Directory discovery, parallel metadata extraction, and iPhone Live Photo pairing."""

from __future__ import annotations

import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from .dates import _read_file_mtime, classify_media, extract_date
from .hashing import find_duplicates
from .types import DateResolution, DateSource, MediaBundle, MediaFile, OperationMode, RunConfig

SKIP_FILENAMES: frozenset[str] = frozenset({"thumbs.db", "desktop.ini", ".ds_store", "icon\r"})
SKIP_DIRS: frozenset[str] = frozenset(
    {"$recycle.bin", "system volume information", "@eadir", ".git", "__pycache__"}
)

_PRIMARY_PHOTO_ORDER: dict[str, int] = {
    ".heic": 0,
    ".heif": 1,
    ".dng": 2,
    ".jpg": 3,
    ".jpeg": 4,
    ".png": 5,
    ".webp": 6,
}


@dataclass
class ScanResult:
    source: Path
    bundles: list[MediaBundle]
    unmatched_sidecars: list[MediaFile]
    ignored_count: int
    total_media_files: int
    live_photo_pairs: int
    duplicate_count: int
    duplicate_bytes: int


def _is_under_dir(path: Path, parent: Path) -> bool:
    p_norm = os.path.normcase(str(path.resolve()))
    d_norm = os.path.normcase(str(parent.resolve()))
    if p_norm == d_norm:
        return True
    if not d_norm.endswith(os.sep):
        d_norm += os.sep
    return p_norm.startswith(d_norm)


def _should_skip_file(path: Path) -> bool:
    name_lower = path.name.lower()
    if name_lower in SKIP_FILENAMES:
        return True
    if path.name.startswith("._"):
        return True
    if path.name.startswith(".__ms_tmp_"):
        return True
    return False


def discover_files(
    source: Path,
    recursive: bool = True,
    exclude_dir: Path | None = None,
) -> tuple[list[tuple[Path, str, int]], int]:
    """Walk source directory and return ``(media_entries, ignored_count)``."""
    entries: list[tuple[Path, str, int]] = []
    ignored = 0

    exclude_norm: str | None = None
    if exclude_dir is not None:
        exclude_norm = os.path.normcase(str(exclude_dir.resolve()))

    def _is_excluded_dir(d: Path) -> bool:
        if d.name.lower() in SKIP_DIRS:
            return True
        if exclude_norm is not None:
            cur = os.path.normcase(str(d.resolve()))
            prefix = exclude_norm if exclude_norm.endswith(os.sep) else exclude_norm + os.sep
            if cur == exclude_norm or cur.startswith(prefix):
                return True
        return False

    if recursive:
        for dirpath, dirnames, filenames in os.walk(source):
            dp = Path(dirpath)
            dirnames[:] = [d for d in sorted(dirnames) if not _is_excluded_dir(dp / d)]
            for fname in sorted(filenames):
                p = dp / fname
                if _should_skip_file(p):
                    ignored += 1
                    continue
                mtype = classify_media(p)
                if mtype == "other":
                    ignored += 1
                    continue
                try:
                    size = p.stat().st_size
                except OSError:
                    ignored += 1
                    continue
                entries.append((p, mtype, size))
    else:
        for p in sorted(source.iterdir()):
            if not p.is_file():
                continue
            if _should_skip_file(p):
                ignored += 1
                continue
            mtype = classify_media(p)
            if mtype == "other":
                ignored += 1
                continue
            try:
                size = p.stat().st_size
            except OSError:
                ignored += 1
                continue
            entries.append((p, mtype, size))

    return entries, ignored


def scan_and_bundle(config: RunConfig) -> ScanResult:
    """Scan source, extract dates in parallel, pair Live Photos/sidecars, and detect duplicates."""
    source = config.source.expanduser().resolve()
    if not source.exists() or not source.is_dir():
        raise FileNotFoundError(f"Source directory does not exist: {source}")

    exclude_dir: Path | None = None
    if config.mode == OperationMode.SORT and config.dest is not None:
        dest_resolved = config.dest.expanduser().resolve()
        if _is_under_dir(dest_resolved, source) and os.path.normcase(str(dest_resolved)) != os.path.normcase(str(source)):
            exclude_dir = dest_resolved

    entries, ignored_count = discover_files(source, recursive=config.recursive, exclude_dir=exclude_dir)

    # Extract dates in parallel only for real media files (not sidecars).
    media_entries = [(p, mtype, size) for p, mtype, size in entries if mtype != "sidecar"]
    sidecar_entries = [(p, mtype, size) for p, mtype, size in entries if mtype == "sidecar"]

    dates_by_path: dict[Path, DateResolution] = {}
    if media_entries:
        workers = max(1, min(config.workers, len(media_entries)))
        if workers == 1:
            for p, mtype, _size in media_entries:
                dates_by_path[p] = extract_date(p, mtype)
        else:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futures = {pool.submit(extract_date, p, mtype): p for p, mtype, _size in media_entries}
                for fut, p in futures.items():
                    dates_by_path[p] = fut.result()

    # Build MediaFile objects grouped by (normcase(parent_dir), stem.lower()).
    groups: dict[tuple[str, str], list[MediaFile]] = defaultdict(list)

    for p, mtype, size in media_entries:
        mf = MediaFile(
            path=p,
            rel_path=p.relative_to(source),
            media_type=mtype,
            size=size,
            ext=p.suffix.lower(),
            date_info=dates_by_path[p],
        )
        key = (os.path.normcase(str(p.parent)), p.stem.lower())
        groups[key].append(mf)

    sidecar_groups: dict[tuple[str, str], list[MediaFile]] = defaultdict(list)
    for p, mtype, size in sidecar_entries:
        placeholder_dt = _read_file_mtime(p)
        mf = MediaFile(
            path=p,
            rel_path=p.relative_to(source),
            media_type=mtype,
            size=size,
            ext=p.suffix.lower(),
            date_info=placeholder_dt,
        )
        key = (os.path.normcase(str(p.parent)), p.stem.lower())
        sidecar_groups[key].append(mf)

    bundles: list[MediaBundle] = []
    unmatched_sidecars: list[MediaFile] = []
    live_photo_pairs = 0
    bundle_idx = 0

    for key in sorted(groups.keys()):
        items = groups[key]
        sidecars = sorted(sidecar_groups.pop(key, []), key=lambda x: x.ext)
        photos = [x for x in items if x.media_type in ("photo", "screenshot")]
        movs = [x for x in items if x.ext == ".mov"]
        other_videos = [x for x in items if x.media_type == "video" and x.ext != ".mov"]

        if photos and movs:
            # Pair Live Photo: pick best photo as primary, attach .mov + sidecars.
            photos_sorted = sorted(
                photos,
                key=lambda x: (_PRIMARY_PHOTO_ORDER.get(x.ext, 50), x.name_lower if hasattr(x, "name_lower") else x.path.name.lower()),
            )
            primary = photos_sorted[0]
            companions: list[MediaFile] = []
            for comp in [*movs, *sidecars]:
                comp.date_info = DateResolution(
                    dt=primary.date_info.dt,
                    source=DateSource.PAIRED_PRIMARY,
                    has_time=primary.date_info.has_time,
                    subsec=primary.date_info.subsec,
                    raw_value=primary.date_info.raw_value,
                )
                companions.append(comp)
            bundle_idx += 1
            bundles.append(MediaBundle(bundle_id=f"b{bundle_idx:05d}", primary=primary, companions=companions))
            live_photo_pairs += 1

            # Any additional photos/videos sharing the same stem stay independent.
            for extra in [*photos_sorted[1:], *other_videos]:
                bundle_idx += 1
                bundles.append(MediaBundle(bundle_id=f"b{bundle_idx:05d}", primary=extra))
        else:
            # Attach sidecars to the first matching photo or video in deterministic order.
            ordered_media = sorted(
                items,
                key=lambda x: (
                    0 if x.media_type in ("photo", "screenshot") else 1,
                    _PRIMARY_PHOTO_ORDER.get(x.ext, 50),
                    x.path.name.lower(),
                ),
            )
            first = ordered_media[0]
            companions = []
            for sc in sidecars:
                sc.date_info = DateResolution(
                    dt=first.date_info.dt,
                    source=DateSource.PAIRED_PRIMARY,
                    has_time=first.date_info.has_time,
                    subsec=first.date_info.subsec,
                    raw_value=first.date_info.raw_value,
                )
                companions.append(sc)
            bundle_idx += 1
            bundles.append(MediaBundle(bundle_id=f"b{bundle_idx:05d}", primary=first, companions=companions))
            for extra in ordered_media[1:]:
                bundle_idx += 1
                bundles.append(MediaBundle(bundle_id=f"b{bundle_idx:05d}", primary=extra))

    # Remaining sidecars have no matching photo/video in the same folder.
    for key in sorted(sidecar_groups.keys()):
        unmatched_sidecars.extend(sorted(sidecar_groups[key], key=lambda x: x.path.name.lower()))

    # Deduplicate across primary media files.
    primary_paths = [b.primary.path for b in bundles]
    date_sources = {b.primary.path: b.primary.date_info.source for b in bundles}
    dup_map = find_duplicates(primary_paths, date_sources=date_sources)

    dup_count = 0
    dup_bytes = 0
    for b in bundles:
        info = dup_map.get(b.primary.path)
        if info is not None:
            digest, canonical = info
            b.primary.sha256 = digest
            if canonical is not None:
                b.primary.duplicate_of = canonical
                dup_count += 1
                dup_bytes += b.primary.size

    # Deterministic ordering for stable naming and suffix assignment.
    bundles.sort(
        key=lambda b: (
            b.primary.date_info.dt,
            b.primary.date_info.subsec,
            str(b.primary.rel_path).lower(),
        )
    )

    total_media_files = sum(len(b.all_files) for b in bundles) + len(unmatched_sidecars)

    return ScanResult(
        source=source,
        bundles=bundles,
        unmatched_sidecars=unmatched_sidecars,
        ignored_count=ignored_count,
        total_media_files=total_media_files,
        live_photo_pairs=live_photo_pairs,
        duplicate_count=dup_count,
        duplicate_bytes=dup_bytes,
    )
