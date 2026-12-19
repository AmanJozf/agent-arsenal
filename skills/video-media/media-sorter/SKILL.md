---
name: media-sorter
description: Lossless photo, HEIC, iPhone Live Photo, screenshot, and video organizer and renamer using real embedded metadata (EXIF, QuickTime/ffprobe, filename fallback), SHA-256 duplicate quarantine, dry-run previews, and full undo manifests. Use when sorting or renaming phone dumps, photo libraries, or large media folders by date without compressing or losing files.
---

# Media Sorter

Losslessly inspect, rename, and organize photos, `.HEIC`/`.HEIF`, iPhone Live Photo pairs (`.HEIC` + `.MOV` + `.AAE`/`.XMP`), screenshots, and videos by their real capture date using the bundled Python CLI (`sort_media.py`).

## Requirements

- Python 3.10+ (`pillow` and `pillow-heif` for `.HEIC`/`.HEIF` EXIF support)
- `ffprobe` on `PATH` (for `.MOV`/`.MP4` video timestamps)

Install Python dependencies if missing:

```powershell
python -m pip install pillow pillow-heif
```

## Safe Default Workflow (Always Follow)

1. **Inspect first (read-only):** Show total files, media types, date sources, Live Photo pairs, and exact duplicate count before changing anything.
2. **Dry-run preview before applying:** Never run `--apply` until the user confirms layout (`rename-in-place` vs `YYYY` vs `YYYY/MM`), naming style (`datetime` default), and duplicate handling.
3. **Quarantine duplicates, never delete permanently:** Move exact SHA-256 duplicates to `_Duplicates\`. If the user asks to delete duplicates after reviewing, **always send them to the OS Recycle Bin** (never `rm` / `unlink` permanently):
   - Windows PowerShell:
     ```powershell
     Add-Type -AssemblyName Microsoft.VisualBasic
     [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($path, 'OnlyErrorDialogs', 'SendToRecycleBin')
     ```
4. **Verify counts & report the undo manifest path** after every `--apply` run.
5. **Zero quality loss:** The tool only reads metadata and renames/moves original files—never compresses, resizes, or re-encodes media.

## Commands

Run from this skill's directory (or pass the full path to `sort_media.py`).

### 1. Inspect a folder (read-only)

```powershell
python sort_media.py inspect "D:\Photos\PhoneDump" --workers 12
python sort_media.py inspect "D:\Photos\PhoneDump" --json
```

### 2. Rename contents in place (keeps existing folder tree untouched)

```powershell
# Dry-run preview
python sort_media.py run "D:\Photos\MyFolder" --mode rename-in-place --rename datetime --duplicates quarantine

# Apply changes (saves JSON undo manifest)
python sort_media.py run "D:\Photos\MyFolder" --mode rename-in-place --rename datetime --duplicates quarantine --apply
```

### 3. Sort into date folders (`YYYY`, `YYYY/MM`, `YYYY/YYYY-MM`, `YYYY/MM/DD`, or `flat`)

```powershell
# Copy (non-destructive default)
python sort_media.py run "D:\Photos\PhoneDump" --dest "D:\Photos\Sorted" --layout YYYY/MM --action copy --apply

# Move into year folders right inside the same folder (fast for huge 20GB+ libraries)
python sort_media.py run "D:\Photos\PhoneDump" --dest "D:\Photos\PhoneDump" --mode sort --action move --layout YYYY --rename datetime --duplicates quarantine --workers 12 --apply
```

### 4. Undo any completed run

```powershell
python sort_media.py undo "manifests\run_YYYYMMDD_HHMMSS_ffffff.json"
python sort_media.py undo "manifests\run_YYYYMMDD_HHMMSS_ffffff.json" --apply
```

## Date Detection Priority

1. **Embedded metadata**
   - Images: EXIF `DateTimeOriginal` → `DateTimeDigitized` → `DateTime` (plus PNG metadata fallback)
   - Videos: `com.apple.quicktime.creationdate` (keeps local wall-clock time) → format `creation_time` → stream `creation_time`
2. **Filename patterns** (`IMG_20250412_143005`, `PXL_...`, `VID_...`, `Screenshot_2025-01-19-09-15-22`, WhatsApp `IMG-20230704-WA0012`, `YYYY-MM-DD`, Unix timestamps)
3. **Filesystem timestamp** fallback (prefers an earlier valid creation time over a later transfer mtime)

Bogus/sentinel dates (`0000:00:00`, `1904-01-01`, `1970-01-01`, pre-1990, or far future) are rejected automatically.

## Rename Styles

- `datetime` *(default)*: `2025-04-12_14-30-05.heic` (or `2025-04-12.jpg` when only a date is available)
- `datetime-orig`: `2025-04-12_14-30-05_IMG_1234.heic` (avoids double-prefixing)
- `date-orig`: `2025-04-12_IMG_1234.heic` (avoids double-prefixing)
- `keep`: preserve original filename
