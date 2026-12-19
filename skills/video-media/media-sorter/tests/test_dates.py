"""Tests for multi-source date extraction (EXIF, HEIC, video, filename, mtime)."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from media_sorter.dates import (
    HEIF_ENABLED,
    extract_date,
    parse_filename_date,
    parse_video_probe_data,
)
from media_sorter.types import DateSource


def _make_jpeg(path: Path, dto: str | None = None, modify: str | None = None, subsec: str | None = None) -> None:
    img = Image.new("RGB", (8, 8), color=(120, 140, 160))
    exif = img.getexif()
    if modify is not None:
        exif[306] = modify
    if dto is not None or subsec is not None:
        exif_ifd = exif.get_ifd(0x8769)
        if dto is not None:
            exif_ifd[36867] = dto
        if subsec is not None:
            exif_ifd[37521] = subsec
    img.save(path, format="JPEG", exif=exif.tobytes())


def _make_heic(path: Path, dto: str) -> None:
    import pillow_heif

    pillow_heif.register_heif_opener()
    img = Image.new("RGB", (16, 16), color=(20, 80, 200))
    exif = img.getexif()
    exif_ifd = exif.get_ifd(0x8769)
    exif_ifd[36867] = dto
    exif_ifd[37521] = "42"
    img.save(path, format="HEIF", exif=exif.tobytes())


def _make_video(path: Path, creation_time: str) -> None:
    proc = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=blue:s=32x32:d=0.2",
            "-metadata",
            f"creation_time={creation_time}",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {proc.stderr}")


class TestDates(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_jpeg_prefers_datetime_original_over_modify(self) -> None:
        p = self.root / "IMG_1234.JPG"
        _make_jpeg(p, dto="2024:05:10 13:45:22", modify="2026:01:02 09:00:00", subsec="789")
        res = extract_date(p, "photo")
        self.assertEqual(res.source, DateSource.EXIF_ORIGINAL)
        self.assertEqual(res.dt, datetime(2024, 5, 10, 13, 45, 22))
        self.assertEqual(res.subsec, "789")
        self.assertTrue(res.has_time)

    def test_corrupt_and_sentinel_exif_rejected_and_falls_back(self) -> None:
        cases = [
            ("IMG_20230615_083010.jpg", "0000:00:00 00:00:00", datetime(2023, 6, 15, 8, 30, 10), DateSource.FILENAME_DATETIME),
            ("IMG_20220304_190500.jpg", "1970:01:01 00:00:00", datetime(2022, 3, 4, 19, 5, 0), DateSource.FILENAME_DATETIME),
            ("DSC00123.jpg", "2099:05:05 12:00:00", None, DateSource.FILE_MTIME),
        ]
        for fname, bad_dto, expected_dt, expected_source in cases:
            p = self.root / fname
            _make_jpeg(p, dto=bad_dto, modify=bad_dto)
            res = extract_date(p, "photo")
            self.assertEqual(res.source, expected_source, f"Failed for {fname}")
            if expected_dt is not None:
                self.assertEqual(res.dt, expected_dt)

    def test_heic_exif_datetime_original(self) -> None:
        self.assertTrue(HEIF_ENABLED, "pillow-heif must be enabled")
        p = self.root / "IMG_5555.HEIC"
        _make_heic(p, "2025:02:14 18:22:33")
        res = extract_date(p, "photo")
        self.assertEqual(res.source, DateSource.EXIF_ORIGINAL)
        self.assertEqual(res.dt, datetime(2025, 2, 14, 18, 22, 33))
        self.assertEqual(res.subsec, "42")

    def test_video_ffprobe_mp4_and_mov(self) -> None:
        target_utc = "2024-08-20T12:15:30.000000Z"
        expected_local = datetime.fromisoformat("2024-08-20T12:15:30+00:00").astimezone().replace(tzinfo=None)
        for ext in (".mp4", ".mov"):
            p = self.root / f"clip{ext}"
            _make_video(p, target_utc)
            res = extract_date(p, "video")
            self.assertEqual(res.source, DateSource.VIDEO_CREATION_TIME)
            self.assertEqual(res.dt, expected_local)

    def test_video_apple_quicktime_keeps_wall_clock_and_rejects_1904(self) -> None:
        data_apple = {
            "format": {
                "tags": {
                    "com.apple.quicktime.creationdate": "2025-07-04T21:15:09+05:30",
                    "creation_time": "2025-07-04T15:45:09.000000Z",
                }
            }
        }
        res = parse_video_probe_data(data_apple)
        self.assertIsNotNone(res)
        assert res is not None
        self.assertEqual(res.source, DateSource.VIDEO_APPLE_DATE)
        self.assertEqual(res.dt, datetime(2025, 7, 4, 21, 15, 9))

        data_sentinel = {
            "format": {
                "tags": {
                    "com.apple.quicktime.creationdate": "1904-01-01T00:00:00+00:00",
                    "creation_time": "1904-01-01T00:00:00.000000Z",
                }
            },
            "streams": [
                {"tags": {"creation_time": "1904-01-01T00:00:00.000000Z"}},
            ],
        }
        self.assertIsNone(parse_video_probe_data(data_sentinel))

    def test_filename_date_patterns_and_negatives(self) -> None:
        positives = [
            ("IMG_20250412_143005.jpg", datetime(2025, 4, 12, 14, 30, 5), True, DateSource.FILENAME_DATETIME),
            ("PXL_20240815_123456789.jpg", datetime(2024, 8, 15, 12, 34, 56), True, DateSource.FILENAME_DATETIME),
            ("IMG-20230704-WA0012.jpg", datetime(2023, 7, 4, 0, 0, 0), False, DateSource.FILENAME_DATE),
            ("VID-20230704-WA0005.mp4", datetime(2023, 7, 4, 0, 0, 0), False, DateSource.FILENAME_DATE),
            ("Screenshot_2025-01-19-09-15-22.png", datetime(2025, 1, 19, 9, 15, 22), True, DateSource.FILENAME_DATETIME),
            ("2024-06-01 18.22.10.mov", datetime(2024, 6, 1, 18, 22, 10), True, DateSource.FILENAME_DATETIME),
        ]
        for fname, expected_dt, has_time, expected_source in positives:
            res = parse_filename_date(fname)
            self.assertIsNotNone(res, f"Should parse {fname}")
            assert res is not None
            self.assertEqual(res.dt, expected_dt, fname)
            self.assertEqual(res.has_time, has_time, fname)
            self.assertEqual(res.source, expected_source, fname)

        fb = parse_filename_date("FB_IMG_1712932205123.jpg")
        self.assertIsNotNone(fb)
        assert fb is not None
        self.assertEqual(fb.source, DateSource.FILENAME_DATETIME)
        self.assertEqual(fb.dt, datetime.fromtimestamp(1712932205.123).replace(microsecond=0))

        for neg in ("IMG_1234.HEIC", "DSC09876.JPG", "vacation_photo.jpg"):
            self.assertIsNone(parse_filename_date(neg), f"Should NOT parse {neg}")

    def test_file_mtime_fallback(self) -> None:
        p = self.root / "mystery.png"
        Image.new("RGB", (4, 4), color=(1, 2, 3)).save(p, format="PNG")
        target = datetime(2021, 11, 5, 10, 20, 30)
        ts = target.timestamp()
        os.utime(p, (ts, ts))
        res = extract_date(p, "photo")
        self.assertEqual(res.source, DateSource.FILE_MTIME)
        self.assertEqual(res.dt, target)


if __name__ == "__main__":
    unittest.main()
