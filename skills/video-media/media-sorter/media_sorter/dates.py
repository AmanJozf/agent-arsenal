"""Multi-source capture date extraction for photos, HEIC, videos, and filenames."""

from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from PIL import Image

from .types import DateResolution, DateSource

try:
    import pillow_heif

    pillow_heif.register_heif_opener()
    HEIF_ENABLED = True
except Exception:
    HEIF_ENABLED = False

PHOTO_EXTS: frozenset[str] = frozenset(
    {
        ".jpg",
        ".jpeg",
        ".heic",
        ".heif",
        ".png",
        ".webp",
        ".gif",
        ".bmp",
        ".tif",
        ".tiff",
        ".dng",
        ".cr2",
        ".cr3",
        ".nef",
        ".arw",
        ".raf",
        ".orf",
        ".rw2",
        ".avif",
    }
)

VIDEO_EXTS: frozenset[str] = frozenset(
    {
        ".mov",
        ".mp4",
        ".m4v",
        ".avi",
        ".mkv",
        ".webm",
        ".3gp",
        ".wmv",
        ".mts",
        ".m2ts",
    }
)

SIDECAR_EXTS: frozenset[str] = frozenset({".aae", ".xmp"})

SCREENSHOT_RE = re.compile(r"(screenshot|screen[\s_-]?shot|bildschirmfoto|snip)", re.IGNORECASE)

_EXIF_DT_RE = re.compile(
    r"^\s*(\d{4})[:\-/](\d{2})[:\-/](\d{2})[ T](\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?"
)

_FILENAME_DATETIME_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    # YYYY-MM-DD_HH-MM-SS, 2024-06-01 18.22.10, Screenshot_2025-01-19-09-15-22
    (
        re.compile(
            r"(?<!\d)((?:19|20)\d{2})[-_.](\d{2})[-_.](\d{2})[ T_.\-](\d{2})[-_.:](\d{2})[-_.:](\d{2})(?!\d)"
        ),
        "sep_hms",
    ),
    # Screenshot 2025-04-12 143005 (separated date + compact time)
    (
        re.compile(
            r"(?<!\d)((?:19|20)\d{2})[-_.](\d{2})[-_.](\d{2})[ T_.\-](\d{2})(\d{2})(\d{2})(?:\d{1,6})?(?!\d)"
        ),
        "sep_compact",
    ),
    # IMG_20250412_143005, PXL_20250412_143005123, VID_20250412_143005, Screenshot_20250412-143005
    (
        re.compile(
            r"(?<!\d)((?:19|20)\d{2})(\d{2})(\d{2})[ T_\-](\d{2})(\d{2})(\d{2})(?:\d{1,6})?(?!\d)"
        ),
        "compact_hms",
    ),
)

_WHATSAPP_DATE_RE = re.compile(
    r"(?:^|[^A-Za-z0-9])(?:IMG|VID|PTT|AUD)-((?:19|20)\d{2})(\d{2})(\d{2})-WA\d+",
    re.IGNORECASE,
)
_FILENAME_SEP_DATE_RE = re.compile(r"(?<!\d)((?:19|20)\d{2})[-_.](\d{2})[-_.](\d{2})(?!\d)")
_FILENAME_COMPACT_DATE_RE = re.compile(r"(?<!\d)((?:19|20)\d{2})(\d{2})(\d{2})(?!\d)")
_UNIX_MS_RE = re.compile(r"(?<!\d)(1\d{12})(?!\d)")
_UNIX_S_RE = re.compile(r"(?<!\d)(1\d{9})(?!\d)")

_SENTINEL_DATES = frozenset({(1904, 1, 1), (1970, 1, 1)})


def classify_media(path: Path) -> str:
    """Classify a file path into 'photo', 'video', 'screenshot', 'sidecar', or 'other'."""
    ext = path.suffix.lower()
    if ext in SIDECAR_EXTS:
        return "sidecar"
    if ext in VIDEO_EXTS:
        return "video"
    if ext in PHOTO_EXTS:
        if SCREENSHOT_RE.search(path.name):
            return "screenshot"
        return "photo"
    return "other"


def _is_valid_date(dt: datetime) -> bool:
    """Reject clearly bogus, sentinel, pre-1990, or far-future dates."""
    if dt.year < 1990:
        return False
    if (dt.year, dt.month, dt.day) in _SENTINEL_DATES:
        return False
    if dt > datetime.now() + timedelta(days=2):
        return False
    return True


def _decode_tag(val: Any) -> str:
    if isinstance(val, bytes):
        return val.decode("ascii", errors="ignore").strip("\x00 \t\r\n")
    return str(val).strip("\x00 \t\r\n")


def _parse_exif_datetime(raw: Any) -> datetime | None:
    text = _decode_tag(raw)
    if not text or text.startswith("0000"):
        return None
    m = _EXIF_DT_RE.match(text)
    if not m:
        return None
    try:
        y, mo, d, hh, mm, ss = (int(g) for g in m.groups()[:6])
        dt = datetime(y, mo, d, hh, mm, ss)
    except ValueError:
        return None
    return dt if _is_valid_date(dt) else None


def _parse_subsec(val: Any) -> str:
    if val is None:
        return ""
    text = _decode_tag(val)
    digits = "".join(ch for ch in text if ch.isdigit())
    return digits[:6]


def _read_image_exif(path: Path) -> DateResolution | None:
    """Read capture timestamp from EXIF (JPEG/HEIC/TIFF/RAW/WebP) or PNG metadata."""
    try:
        with Image.open(path) as img:
            exif = img.getexif()
            exif_ifd = {}
            if exif:
                try:
                    exif_ifd = exif.get_ifd(0x8769) or {}
                except Exception:
                    exif_ifd = {}

            candidates: tuple[tuple[Any, Any, DateSource], ...] = (
                (exif_ifd.get(36867), exif_ifd.get(37521), DateSource.EXIF_ORIGINAL),
                (exif_ifd.get(36868), exif_ifd.get(37522), DateSource.EXIF_DIGITIZED),
                (exif.get(306) if exif else None, exif_ifd.get(37520), DateSource.EXIF_MODIFY),
            )
            for raw_val, raw_subsec, source in candidates:
                if raw_val is None:
                    continue
                dt = _parse_exif_datetime(raw_val)
                if dt is not None:
                    return DateResolution(
                        dt=dt,
                        source=source,
                        has_time=True,
                        subsec=_parse_subsec(raw_subsec),
                        raw_value=_decode_tag(raw_val),
                    )

            # PNG text chunk fallback when no EXIF block exists.
            if path.suffix.lower() == ".png" and getattr(img, "info", None):
                for key in ("Creation Time", "Date:create", "date:create"):
                    raw_info = img.info.get(key)
                    if not raw_info:
                        continue
                    dt = _parse_iso_datetime(str(raw_info), keep_wall_clock=True)
                    if dt is None:
                        dt = _parse_exif_datetime(raw_info)
                    if dt is not None:
                        return DateResolution(
                            dt=dt,
                            source=DateSource.PNG_META,
                            has_time=True,
                            raw_value=str(raw_info).strip(),
                        )
    except Exception:
        return None
    return None


def _parse_iso_datetime(raw: str, keep_wall_clock: bool) -> datetime | None:
    """Parse an ISO-8601 datetime string from video or PNG metadata."""
    text = raw.strip("\x00 \t\r\n")
    if not text or text.startswith("0000"):
        return None
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if dt.year < 1990 or (dt.year, dt.month, dt.day) in _SENTINEL_DATES:
        return None
    if dt.tzinfo is not None:
        if keep_wall_clock:
            dt = dt.replace(tzinfo=None)
        else:
            try:
                dt = dt.astimezone().replace(tzinfo=None)
            except (OSError, OverflowError, ValueError):
                return None
    # Drop microseconds for clean second precision while keeping valid date check.
    dt = dt.replace(microsecond=0)
    return dt if _is_valid_date(dt) else None


def _lookup_tag_ci(tags: dict[str, Any] | None, target: str) -> str | None:
    if not tags:
        return None
    target_lower = target.lower()
    for k, v in tags.items():
        if k.lower() == target_lower and v is not None:
            return str(v)
    return None


def parse_video_probe_data(data: dict[str, Any]) -> DateResolution | None:
    """Extract the best valid timestamp from ffprobe JSON output."""
    fmt_tags = (data.get("format") or {}).get("tags") or {}

    # 1. Apple QuickTime creationdate preserves local wall clock with offset.
    apple_raw = _lookup_tag_ci(fmt_tags, "com.apple.quicktime.creationdate")
    if apple_raw:
        dt = _parse_iso_datetime(apple_raw, keep_wall_clock=True)
        if dt is not None:
            return DateResolution(
                dt=dt,
                source=DateSource.VIDEO_APPLE_DATE,
                has_time=True,
                raw_value=apple_raw,
            )

    # 2. Container format creation_time (typically UTC -> convert to local time).
    fmt_ct = _lookup_tag_ci(fmt_tags, "creation_time")
    if fmt_ct:
        dt = _parse_iso_datetime(fmt_ct, keep_wall_clock=False)
        if dt is not None:
            return DateResolution(
                dt=dt,
                source=DateSource.VIDEO_CREATION_TIME,
                has_time=True,
                raw_value=fmt_ct,
            )

    # 3. First stream with a valid creation_time.
    for stream in data.get("streams") or []:
        st_tags = stream.get("tags") or {}
        st_apple = _lookup_tag_ci(st_tags, "com.apple.quicktime.creationdate")
        if st_apple:
            dt = _parse_iso_datetime(st_apple, keep_wall_clock=True)
            if dt is not None:
                return DateResolution(
                    dt=dt,
                    source=DateSource.VIDEO_APPLE_DATE,
                    has_time=True,
                    raw_value=st_apple,
                )
        st_ct = _lookup_tag_ci(st_tags, "creation_time")
        if st_ct:
            dt = _parse_iso_datetime(st_ct, keep_wall_clock=False)
            if dt is not None:
                return DateResolution(
                    dt=dt,
                    source=DateSource.VIDEO_CREATION_TIME,
                    has_time=True,
                    raw_value=st_ct,
                )
    return None


def _read_video_metadata(path: Path) -> DateResolution | None:
    """Invoke ffprobe to read creation timestamps from video containers."""
    try:
        proc = subprocess.run(
            [
                "ffprobe",
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                str(path),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None
    return parse_video_probe_data(data)


def parse_filename_date(name: str) -> DateResolution | None:
    """Parse date/datetime from common camera, phone, screenshot, and chat filenames."""
    stem = Path(name).stem
    current_year = datetime.now().year

    # 1. Full datetime patterns
    for pattern, _kind in _FILENAME_DATETIME_PATTERNS:
        m = pattern.search(stem)
        if not m:
            continue
        try:
            y, mo, d, hh, mm, ss = (int(g) for g in m.groups())
            if not (1990 <= y <= current_year + 1):
                continue
            dt = datetime(y, mo, d, hh, mm, ss)
        except ValueError:
            continue
        if _is_valid_date(dt):
            return DateResolution(
                dt=dt,
                source=DateSource.FILENAME_DATETIME,
                has_time=True,
                raw_value=m.group(0),
            )

    # 2. WhatsApp date-only patterns (IMG-20230704-WA0012, VID-20230704-WA0005)
    m = _WHATSAPP_DATE_RE.search(stem)
    if m:
        try:
            y, mo, d = (int(g) for g in m.groups())
            dt = datetime(y, mo, d)
            if _is_valid_date(dt):
                return DateResolution(
                    dt=dt,
                    source=DateSource.FILENAME_DATE,
                    has_time=False,
                    raw_value=m.group(0),
                )
        except ValueError:
            pass

    # 3. Separated YYYY-MM-DD
    m = _FILENAME_SEP_DATE_RE.search(stem)
    if m:
        try:
            y, mo, d = (int(g) for g in m.groups())
            if 1995 <= y <= current_year + 1:
                dt = datetime(y, mo, d)
                if _is_valid_date(dt):
                    return DateResolution(
                        dt=dt,
                        source=DateSource.FILENAME_DATE,
                        has_time=False,
                        raw_value=m.group(0),
                    )
        except ValueError:
            pass

    # 4. Compact YYYYMMDD
    for m in _FILENAME_COMPACT_DATE_RE.finditer(stem):
        try:
            y, mo, d = (int(g) for g in m.groups())
            if not (1995 <= y <= current_year + 1):
                continue
            dt = datetime(y, mo, d)
            if _is_valid_date(dt):
                return DateResolution(
                    dt=dt,
                    source=DateSource.FILENAME_DATE,
                    has_time=False,
                    raw_value=m.group(0),
                )
        except ValueError:
            continue

    # 5. Unix millisecond timestamps (e.g., FB_IMG_1712932205123.jpg)
    for m in _UNIX_MS_RE.finditer(stem):
        try:
            ts = int(m.group(1)) / 1000.0
            dt = datetime.fromtimestamp(ts).replace(microsecond=0)
            if 2000 <= dt.year <= 2035 and _is_valid_date(dt):
                return DateResolution(
                    dt=dt,
                    source=DateSource.FILENAME_DATETIME,
                    has_time=True,
                    raw_value=m.group(1),
                )
        except (OSError, OverflowError, ValueError):
            continue

    # 6. Unix second timestamps
    for m in _UNIX_S_RE.finditer(stem):
        try:
            ts = int(m.group(1))
            dt = datetime.fromtimestamp(ts)
            if 2000 <= dt.year <= 2035 and _is_valid_date(dt):
                return DateResolution(
                    dt=dt,
                    source=DateSource.FILENAME_DATETIME,
                    has_time=True,
                    raw_value=m.group(1),
                )
        except (OSError, OverflowError, ValueError):
            continue

    return None


def _read_file_mtime(path: Path) -> DateResolution:
    """Fallback to filesystem timestamps, preferring an earlier valid creation time."""
    st = path.stat()
    chosen_dt = datetime.fromtimestamp(st.st_mtime).replace(microsecond=0)
    raw = f"mtime:{chosen_dt.isoformat()}"
    try:
        created_dt = datetime.fromtimestamp(st.st_ctime).replace(microsecond=0)
        if created_dt.year >= 1995 and created_dt < chosen_dt:
            chosen_dt = created_dt
            raw = f"ctime:{chosen_dt.isoformat()}"
    except (OSError, OverflowError, ValueError):
        pass
    return DateResolution(
        dt=chosen_dt,
        source=DateSource.FILE_MTIME,
        has_time=True,
        raw_value=raw,
    )


def extract_date(path: Path, media_type: str | None = None) -> DateResolution:
    """Extract capture date in priority order: embedded metadata -> filename -> filesystem."""
    mtype = media_type or classify_media(path)
    if mtype in ("photo", "screenshot"):
        meta = _read_image_exif(path)
        if meta is not None:
            return meta
    elif mtype == "video":
        meta = _read_video_metadata(path)
        if meta is not None:
            return meta

    fname_dt = parse_filename_date(path.name)
    if fname_dt is not None:
        return fname_dt

    return _read_file_mtime(path)
