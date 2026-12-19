"""Unit and FastAPI integration tests for SubForge."""

from __future__ import annotations

import struct
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from subforge.media import compute_opensubtitles_hash, parse_media_filename
from subforge.polish import is_suspect_cue_text, polish_srt_with_groq
from subforge.server import app
from subforge.srt_utils import (
    format_timestamp,
    normalize_subtitle_bytes,
    parse_srt,
    segments_to_srt,
    shift_srt,
    wrap_subtitle_text,
)
from subforge.transcriber import resolve_model_spec


class TestFilenameParser:
    @pytest.mark.parametrize(
        ("filename", "expected_query", "expected_year"),
        [
            ("@CC Amrutham Gamaya 1987 @cinema_company.mp4", "Amrutham Gamaya", 1987),
            ("[CC].Kal.Ho.Naa.Ho.2003.Hindi.1080p.BRRip.HEVC.mkv", "Kal Ho Naa Ho", 2003),
            ("[CC].The.Colony.2013.1080p.BluRay.x264.YIFY.mp4", "The Colony", 2013),
            (
                "Ticket_to_Paradise_2022_2160p_WEBRip_3500MB_DDP5_1_x264_GalaxyRG.mkv",
                "Ticket to Paradise",
                2022,
            ),
            ("Ghost.In.The.Cell.2026.1080p.WEBRip.x264.AAC5.1-YTS YTS.mp4", "Ghost In The Cell", 2026),
            ("Dunkirk (2017) 2160p 10bit HDR BluRay 6CH x265 HEVC-PSA.mkv", "Dunkirk", 2017),
            ("10_Cloverfield_Lane_2016_1080p_Bluray_AV1_Opus_Multi4_dAV1nci.mkv", "10 Cloverfield Lane", 2016),
            ("Meesaya Murukku 2 2026 Tamil HQ HDRip - 1080p - x264 - D.mkv", "Meesaya Murukku 2", 2026),
        ],
    )
    def test_real_telegram_filenames(self, filename: str, expected_query: str, expected_year: int) -> None:
        parsed = parse_media_filename(filename)
        assert parsed["query"] == expected_query
        assert parsed["year"] == expected_year


class TestSrtUtils:
    def test_format_timestamp_clamps_negative(self) -> None:
        assert format_timestamp(-3.2) == "00:00:00,000"
        assert format_timestamp(3723.456) == "01:02:03,456"

    def test_wrap_subtitle_text_two_lines_balanced(self) -> None:
        text = "We have to leave the station before the storm hits the main road."
        wrapped = wrap_subtitle_text(text, max_chars=42, max_lines=2)
        lines = wrapped.split("\n")
        assert len(lines) == 2
        assert all(len(line) <= 42 for line in lines)

    def test_segments_to_srt_prevents_overlap_and_wraps(self) -> None:
        segs = [
            {"start": 1.0, "end": 3.5, "text": "Hello there, how are you doing today my friend?"},
            {"start": 3.2, "end": 4.0, "text": "Doing great!"},
            {"start": 5.0, "end": 5.2, "text": "Nice."},
            {"start": 6.0, "end": 7.0, "text": "   "},
        ]
        srt = segments_to_srt(segs)
        cues = parse_srt(srt)
        assert len(cues) == 3
        assert cues[1]["start"] > cues[0]["end"]
        assert cues[2]["end"] - cues[2]["start"] >= 0.79

    def test_segments_to_srt_clamps_stretched_silence_cue(self) -> None:
        # Regression test: "Get down!" stretched across 12.8s of silence before the line is spoken
        segs = [{"start": 388.607, "end": 401.437, "text": "Get down!"}]
        srt = segments_to_srt(segs)
        cues = parse_srt(srt)
        assert len(cues) == 1
        assert abs(cues[0]["end"] - 401.437) < 0.002
        assert cues[0]["end"] - cues[0]["start"] <= 3.51
        assert cues[0]["start"] > 397.9

    def test_shift_srt_positive_and_negative_clamp(self) -> None:
        raw = "1\n00:00:01,000 --> 00:00:03,000\nFirst line\n\n2\n00:00:10,500 --> 00:00:12,000\nSecond line\n"
        shifted_pos = parse_srt(shift_srt(raw, 2.5))
        assert abs(shifted_pos[0]["start"] - 3.5) < 0.002
        assert abs(shifted_pos[1]["end"] - 14.5) < 0.002

        shifted_neg = parse_srt(shift_srt(raw, -5.0))
        assert shifted_neg[0]["start"] == 0.0
        assert abs(shifted_neg[1]["start"] - 5.5) < 0.002

    def test_normalize_cp1252_bytes(self) -> None:
        raw = "Café — “yes”".encode("cp1252")
        assert "Café" in normalize_subtitle_bytes(raw)


class TestMediaHashAndModels:
    def test_opensubtitles_hash_deterministic(self, tmp_path: Path) -> None:
        f = tmp_path / "sample.mkv"
        # Create 200KB deterministic file (> 128KB for full head+tail hash)
        f.write_bytes(struct.pack("<Q", 0x123456789ABCDEF0) * (200 * 1024 // 8))
        h1 = compute_opensubtitles_hash(f)
        h2 = compute_opensubtitles_hash(f)
        assert len(h1) == 16
        assert h1 == h2

    def test_translate_never_selects_en_only_or_turbo(self) -> None:
        spec_en = resolve_model_spec("distil-small.en", "translate")
        assert not spec_en["english_only"]
        assert "turbo" not in spec_en["id"].lower()
        assert spec_en["id"] == "medium"


class TestApiEndpoints:
    def test_config_and_models(self) -> None:
        client = TestClient(app)
        cfg_resp = client.get("/api/config")
        assert cfg_resp.status_code == 200
        assert "watch_dir" in cfg_resp.json()

        models_resp = client.get("/api/models")
        assert models_resp.status_code == 200
        ids = [m["id"] for m in models_resp.json()["models"]]
        assert "distil-small.en" in ids
        assert "medium" in ids
        assert all("turbo" not in mid for mid in ids)

    def test_scan_and_subtitle_shift_roundtrip(self, tmp_path: Path) -> None:
        # Empty video placeholder (scan handles probe gracefully)
        vid = tmp_path / "Example.Movie.2024.1080p.mkv"
        vid.write_bytes(b"")
        srt = tmp_path / "Example.Movie.2024.1080p.en.srt"
        srt.write_text("1\n00:00:02,000 --> 00:00:04,000\nHello world\n", encoding="utf-8")

        client = TestClient(app)
        scan = client.get("/api/scan", params={"folder": str(tmp_path)})
        assert scan.status_code == 200
        data = scan.json()
        assert data["counts"]["total"] == 1
        assert data["videos"][0]["status"] == "ready"
        assert data["videos"][0]["query"] == "Example Movie"

        shifted = client.post("/api/subtitle/shift", json={"srt_path": str(srt), "offset_seconds": 1.5})
        assert shifted.status_code == 200
        assert "00:00:03,500 --> 00:00:05,500" in shifted.json()["content"]


class TestPolish:
    def test_is_suspect_cue_text(self) -> None:
        assert is_suspect_cue_text(
            "I sure you like it You a real patent Hello sir This is the article Are you still holding it Come here now"
        )
        assert not is_suspect_cue_text("I'm glad you liked it.")
        assert not is_suspect_cue_text("Wait a second!")
        assert not is_suspect_cue_text("Hi")

    def test_polish_preserves_timestamps_and_updates_suspect_only(self, monkeypatch: pytest.MonkeyPatch) -> None:
        raw = (
            "1\n00:00:01,000 --> 00:00:03,000\nAlready good sentence.\n\n"
            "2\n00:00:04,500 --> 00:00:08,250\n"
            "Hello sir This is the article Are you still holding it\n"
        )

        def fake_batch(batch, api_key, client, model="openai/gpt-oss-20b"):
            assert len(batch) == 1
            assert batch[0]["pos"] == 1
            return {1: "Hello, sir. This is the article.\nAre you still holding it?"}

        monkeypatch.setattr("subforge.polish._polish_batch", fake_batch)
        polished, count = polish_srt_with_groq(raw, api_key="fake-key")
        assert count == 1
        cues = parse_srt(polished)
        assert len(cues) == 2
        assert cues[0]["start"] == 1.0 and cues[0]["end"] == 3.0
        assert cues[0]["text"] == "Already good sentence."
        assert cues[1]["start"] == 4.5 and cues[1]["end"] == 8.25
        assert "Hello, sir." in cues[1]["text"]
        assert "holding it?" in cues[1]["text"]

    def test_polish_fails_soft_on_api_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        raw = "1\n00:00:01,000 --> 00:00:04,000\nHello sir This is the article Are you still holding it\n"

        def boom(*args, **kwargs):
            raise RuntimeError("network timeout")

        monkeypatch.setattr("subforge.polish._polish_batch", boom)
        polished, count = polish_srt_with_groq(raw, api_key="fake-key")
        assert count == 0
        assert polished == raw
