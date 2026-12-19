"""Fast two-stage SHA-256 duplicate detection."""

from __future__ import annotations

import hashlib
import os
from collections import defaultdict
from pathlib import Path

from .types import DATE_SOURCE_PRIORITY, DateSource


def quick_hash(path: Path, chunk_size: int = 65536) -> str:
    """Hash file size + first and last chunks to quickly filter non-duplicates."""
    size = path.stat().st_size
    h = hashlib.sha256()
    h.update(f"{size}:".encode("ascii"))
    if size > 0:
        with path.open("rb") as f:
            h.update(f.read(chunk_size))
            if size > chunk_size * 2:
                f.seek(-chunk_size, os.SEEK_END)
                h.update(f.read(chunk_size))
    return h.hexdigest()


def full_sha256(path: Path, buffer_size: int = 1024 * 1024) -> str:
    """Compute the full streaming SHA-256 digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(buffer_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def find_duplicates(
    files: list[Path],
    date_sources: dict[Path, DateSource] | None = None,
) -> dict[Path, tuple[str, Path | None]]:
    """
    Detect exact byte duplicates via size -> quick hash -> full SHA-256.

    Returns a mapping for every file that participated in a size+quick-hash candidate group
    and had its full SHA-256 computed: ``{path: (sha256, canonical_path_or_None)}``.
    ``canonical_path_or_None`` is ``None`` for the chosen canonical file and the canonical
    ``Path`` for each exact duplicate.
    """
    by_size: dict[int, list[Path]] = defaultdict(list)
    for p in files:
        try:
            by_size[p.stat().st_size].append(p)
        except OSError:
            continue

    by_full: dict[str, list[Path]] = defaultdict(list)
    results: dict[Path, tuple[str, Path | None]] = {}

    for _size, same_size in by_size.items():
        if len(same_size) < 2:
            continue

        by_quick: dict[str, list[Path]] = defaultdict(list)
        for p in same_size:
            try:
                by_quick[quick_hash(p)].append(p)
            except OSError:
                continue

        for same_quick in by_quick.values():
            if len(same_quick) < 2:
                continue
            for p in same_quick:
                try:
                    digest = full_sha256(p)
                except OSError:
                    continue
                by_full[digest].append(p)

    def _canonical_key(p: Path) -> tuple[int, int, int, str]:
        rank = 99
        if date_sources and p in date_sources:
            rank = DATE_SOURCE_PRIORITY.get(date_sources[p], 99)
        s = str(p)
        return (rank, len(p.parts), len(s), s.lower())

    for digest, group in by_full.items():
        ordered = sorted(group, key=_canonical_key)
        canonical = ordered[0]
        results[canonical] = (digest, None)
        for dup in ordered[1:]:
            results[dup] = (digest, canonical)

    return results
