"""Core data types and enums for media-sorter."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path


class DateSource(Enum):
    EXIF_ORIGINAL = "exif_original"
    EXIF_DIGITIZED = "exif_digitized"
    EXIF_MODIFY = "exif_modify"
    PNG_META = "png_meta"
    VIDEO_APPLE_DATE = "video_apple_date"
    VIDEO_CREATION_TIME = "video_creation_time"
    FILENAME_DATETIME = "filename_datetime"
    FILENAME_DATE = "filename_date"
    FILE_MTIME = "file_mtime"
    PAIRED_PRIMARY = "paired_primary"


# Lower rank = higher trust (used for canonical duplicate selection).
DATE_SOURCE_PRIORITY: dict[DateSource, int] = {
    DateSource.EXIF_ORIGINAL: 0,
    DateSource.VIDEO_APPLE_DATE: 1,
    DateSource.EXIF_DIGITIZED: 2,
    DateSource.VIDEO_CREATION_TIME: 3,
    DateSource.EXIF_MODIFY: 4,
    DateSource.PNG_META: 5,
    DateSource.FILENAME_DATETIME: 6,
    DateSource.FILENAME_DATE: 7,
    DateSource.FILE_MTIME: 8,
    DateSource.PAIRED_PRIMARY: 9,
}


class OperationMode(Enum):
    SORT = "sort"
    RENAME_IN_PLACE = "rename-in-place"


class TransferAction(Enum):
    COPY = "copy"
    MOVE = "move"


class DuplicatePolicy(Enum):
    QUARANTINE = "quarantine"
    SKIP = "skip"
    KEEP = "keep"


class RenameStyle(Enum):
    DATETIME = "datetime"
    DATETIME_ORIG = "datetime-orig"
    DATE_ORIG = "date-orig"
    KEEP = "keep"


class LayoutRule(Enum):
    YEAR_MONTH = "YYYY/MM"
    YEAR_YMONTH = "YYYY/YYYY-MM"
    YEAR_MONTH_DAY = "YYYY/MM/DD"
    YEAR = "YYYY"
    FLAT = "flat"


@dataclass(frozen=True)
class DateResolution:
    dt: datetime
    source: DateSource
    has_time: bool
    subsec: str = ""
    raw_value: str = ""


@dataclass
class MediaFile:
    path: Path
    rel_path: Path
    media_type: str  # "photo" | "video" | "screenshot" | "sidecar"
    size: int
    ext: str  # lowercase with leading dot, e.g. ".heic"
    date_info: DateResolution
    sha256: str | None = None
    duplicate_of: Path | None = None


@dataclass
class MediaBundle:
    bundle_id: str
    primary: MediaFile
    companions: list[MediaFile] = field(default_factory=list)

    @property
    def all_files(self) -> list[MediaFile]:
        return [self.primary, *self.companions]


@dataclass
class PlannedOp:
    bundle_id: str
    src: Path
    dst: Path | None
    action: str  # "copy" | "move" | "rename" | "quarantine" | "skip_duplicate" | "skip_already_exists" | "skip_unchanged" | "skip_unmatched_sidecar"
    reason: str
    date_info: DateResolution
    size: int
    media_type: str
    duplicate_of: Path | None = None


@dataclass
class RunConfig:
    source: Path
    dest: Path | None = None
    mode: OperationMode = OperationMode.SORT
    action: TransferAction = TransferAction.COPY
    layout: LayoutRule = LayoutRule.YEAR_MONTH
    rename_style: RenameStyle = RenameStyle.DATETIME
    prefix: str = ""
    duplicate_policy: DuplicatePolicy = DuplicatePolicy.QUARANTINE
    separate_screenshots: bool = False
    lowercase_ext: bool = True
    recursive: bool = True
    prune_empty_dirs: bool = False
    workers: int = 8
    dry_run: bool = True
    report_path: Path | None = None
    manifest_dir: Path | None = None
