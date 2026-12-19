# media-sorter

Reusable Python CLI to audit, organize, and rename photos, HEIC/HEIF images, iPhone Live Photo pairs (`.heic` + `.mov` + `.aae`), and videos by their real capture date.

## Requirements

- Python 3.10+ (tested on 3.14)
- `pillow` and `pillow-heif` (for `.HEIC`/`.HEIF` EXIF support)
- `ffprobe` on `PATH` (for `.MOV`/`.MP4` video timestamps)

## Date Detection Priority

1. **Embedded metadata**
   - Images: EXIF `DateTimeOriginal` → `DateTimeDigitized` → `DateTime` (plus PNG text metadata fallback)
   - Videos: `com.apple.quicktime.creationdate` (keeps local wall-clock time) → format `creation_time` → stream `creation_time`
2. **Filename patterns** (`IMG_20250412_143005`, `PXL_...`, `VID_...`, `Screenshot_2025-01-19-09-15-22`, WhatsApp `IMG-20230704-WA0012`, `YYYY-MM-DD`, Unix timestamps)
3. **Filesystem timestamp** fallback (prefers an earlier valid creation time over a later transfer mtime)

Bogus/sentinel dates (`0000:00:00`, `1904-01-01`, `1970-01-01`, pre-1990, or far future) are rejected automatically.

## Commands

### 1. Inspect a folder (read-only audit)

```powershell
python sort_media.py inspect "D:\Photos\PhoneDump"
python sort_media.py inspect "D:\Photos\PhoneDump" --json
```

### 2. Rename contents in place (keeps existing folder tree untouched)

Dry-run preview (default):

```powershell
python sort_media.py run "D:\Photos\MyFolder" --mode rename-in-place --rename datetime --report preview.csv
```

Apply changes (saves a JSON undo manifest automatically under `manifests\`):

```powershell
python sort_media.py run "D:\Photos\MyFolder" --mode rename-in-place --rename datetime --apply
```

Rename styles:
- `datetime` (default): `2025-04-12_14-30-05.heic` (or `2025-04-12.jpg` when filename only has a date)
- `datetime-orig`: `2025-04-12_14-30-05_IMG_1234.heic` (avoids double-prefixing)
- `date-orig`: `2025-04-12_IMG_1234.heic` (avoids double-prefixing)
- `keep`: keep original filename

### 3. Sort into date folders (`YYYY\MM` default)

Dry-run preview (copy is default, non-destructive):

```powershell
python sort_media.py run "D:\Photos\PhoneDump" --dest "D:\Photos\Sorted" --layout YYYY/MM --report preview.csv
```

Apply copy or move:

```powershell
python sort_media.py run "D:\Photos\PhoneDump" --dest "D:\Photos\Sorted" --layout YYYY/MM --action copy --apply
python sort_media.py run "D:\Photos\PhoneDump" --dest "D:\Photos\Sorted" --layout YYYY/MM --action move --prune-empty-dirs --apply
```

### 4. Undo any completed run

```powershell
python sort_media.py undo "manifests\run_YYYYMMDD_HHMMSS_ffffff.json"
python sort_media.py undo "manifests\run_YYYYMMDD_HHMMSS_ffffff.json" --apply
```
