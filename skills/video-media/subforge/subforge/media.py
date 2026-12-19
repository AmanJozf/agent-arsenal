"""FFprobe library scanning, Telegram filename parsing, subtitle extraction, audio extraction, MKV muxing, and OpenSubtitles hash."""

from __future__ import annotations

import json
import os
import re
import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v"}
TEXT_SUB_CODECS = {"subrip", "ass", "ssa", "webvtt", "mov_text", "srt", "text"}
IMAGE_SUB_CODECS = {"hdmv_pgs_subtitle", "dvd_subtitle", "pgssub", "vobsub", "dvb_subtitle"}
ENGLISH_LANG_TAGS = {"eng", "en", "english"}

# Release / technical tokens that mark where the movie title ends
_STOP_TOKENS_RE = re.compile(
    r"^(?:"
    r"2160p|1080p|720p|480p|360p|4k|uhd|fhd|hd|"
    r"bluray|blu-ray|bdrip|brrip|webrip|web-dl|webdl|hdrip|dvdrip|hdts|camrip|hdtv|remux|"
    r"remastered|extended|unrated|directors?|proper|repack|internal|synced|"
    r"x264|x265|h264|h265|hevc|av1|xvid|divx|10bit|8bit|hdr|hdr10|dv|dovi|"
    r"aac|aac5|ac3|eac3|ddp|ddp5|dd5|dts|flac|opus|mp3|atmos|truehd|6ch|8ch|2ch|5\.1|2\.0|"
    r"yts|yify|psa|galaxyrg|bone|rarbg|eztv|fgt|ntg|sparks|geckos|dav1nci|avk|mubi|"
    r"hindi|tamil|malayalam|telugu|kannada|english|japanese|korean|spanish|french|german|multi\d*|dual|"
    r"hq|esub|esubs|sub|subs|dub|dubbed"
    r")$",
    re.IGNORECASE,
)

_URL_RE = re.compile(
    r"\b(?:www\.[a-z0-9-]+\.[a-z]{2,}|[a-z0-9-]+\.(?:insure|to|ws|cx|io|cc))\b",
    re.IGNORECASE,
)
_BRACKET_TAG_RE = re.compile(r"\[[^\]]*\]")
_AT_TAG_RE = re.compile(r"@[A-Za-z0-9_]+")
_YEAR_RE = re.compile(r"(?:^|[\s._\-\(\[])(19\d{2}|20[0-3]\d)(?=$|[\s._\-\)\]])")
_PAREN_YEAR_RE = re.compile(r"\((19\d{2}|20[0-3]\d)\)")


def parse_media_filename(filename: str) -> dict[str, Any]:
    """Clean Telegram/scene movie filenames into a searchable title + optional year."""
    stem = Path(filename).name
    # Strip trailing video extension only (preserve dots inside title)
    ext = Path(stem).suffix.lower()
    if ext in VIDEO_EXTENSIONS:
        stem = stem[: -len(ext)]
    raw_stem = stem

    cleaned = stem
    # Remove bracketed channel/group prefixes like [CC], [@Anime_RTX], [4K], [Sub]
    cleaned = _BRACKET_TAG_RE.sub(" ", cleaned)
    # Remove Telegram handles like @CC, @cinema_company
    cleaned = _AT_TAG_RE.sub(" ", cleaned)
    # Remove domain tags like www.1TamilMV.insure
    cleaned = _URL_RE.sub(" ", cleaned)

    # Extract year from parentheses first, else standalone year
    year: int | None = None
    m_paren = _PAREN_YEAR_RE.search(cleaned)
    if m_paren:
        year = int(m_paren.group(1))
        cleaned = cleaned[: m_paren.start()] + " " + cleaned[m_paren.end() :]
    else:
        # Look for all candidate years and pick the last one not at position 0 (handles "1917 2019", "2001 A Space Odyssey 1968")
        years = list(_YEAR_RE.finditer(cleaned))
        if years:
            # Prefer a year after index 2 if multiple exist
            chosen = years[-1] if len(years) > 1 or years[0].start() > 0 else years[0]
            # Wait: for "2012.2009.1080p", chosen is 2009; if only "2012.1080p", check if followed by tech token
            if chosen.start(1) == 0 and len(years) == 1:
                year = None
            else:
                year = int(chosen.group(1))
                # Truncate everything from the year onward when it's clearly a release year
                cleaned = cleaned[: chosen.start(1)]

    # Remove leftover empty parentheses and replace separators with spaces
    cleaned = re.sub(r"[()]", " ", cleaned)
    cleaned = cleaned.replace(".", " ").replace("_", " ").replace("-", " ")
    tokens = [t for t in cleaned.split() if t]

    title_tokens: list[str] = []
    for tok in tokens:
        if _STOP_TOKENS_RE.match(tok):
            break
        # Strip trailing lone punctuation/numbers attached to nothing after removing release info
        if re.match(r"^\d+bit$", tok, re.IGNORECASE):
            break
        title_tokens.append(tok)

    query = " ".join(title_tokens).strip()
    if not query:
        # Fallback: take cleaned string collapsed
        query = re.sub(r"\s+", " ", cleaned).strip() or raw_stem

    return {
        "query": query,
        "year": year,
        "raw_stem": raw_stem,
    }


def _find_external_subtitles(video_path: Path) -> list[dict[str, str]]:
    """Find external subtitle files sitting next to the video."""
    parent = video_path.parent
    stem = video_path.stem
    candidates = [
        parent / f"{stem}.en.srt",
        parent / f"{stem}.srt",
        parent / f"{stem}.eng.srt",
        parent / f"{stem}.en.vtt",
        parent / f"{stem}.vtt",
    ]
    found: list[dict[str, str]] = []
    seen: set[str] = set()
    for cand in candidates:
        key = str(cand).lower()
        if key not in seen and cand.exists() and cand.is_file():
            seen.add(key)
            found.append({"name": cand.name, "path": str(cand)})
    return found


def _is_english_track(track: dict[str, Any]) -> bool:
    lang = (track.get("language") or "").strip().lower()
    title = (track.get("title") or "").strip().lower()
    if lang in ENGLISH_LANG_TAGS:
        return True
    if not lang or lang == "und":
        if re.search(r"\b(?:eng|english)\b", title):
            return True
    return False


def _run_subprocess(cmd: list[str], timeout: int = 30) -> subprocess.CompletedProcess[str]:
    kwargs: dict[str, Any] = {
        "capture_output": True,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "timeout": timeout,
    }
    if os.name == "nt":
        # Avoid flashing console windows when launched from GUI/server
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(cmd, **kwargs)


def probe_video(path: Path) -> dict[str, Any]:
    """Probe a single video file with ffprobe and classify subtitle status."""
    path = Path(path)
    parsed = parse_media_filename(path.name)
    stat = path.stat()

    info: dict[str, Any] = {
        "path": str(path),
        "name": path.name,
        "stem": path.stem,
        "size_bytes": stat.st_size,
        "modified_ts": stat.st_mtime,
        "duration": 0.0,
        "query": parsed["query"],
        "year": parsed["year"],
        "audio_tracks": [],
        "subtitle_tracks": [],
        "external_subtitles": [],
        "primary_srt": None,
        "status": "missing",
        "recommended_extract_index": None,
        "has_pgs": False,
        "probe_error": None,
    }

    external = _find_external_subtitles(path)
    info["external_subtitles"] = external
    if external:
        info["primary_srt"] = external[0]["path"]

    try:
        res = _run_subprocess(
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
            timeout=25,
        )
        if res.returncode == 0 and res.stdout.strip():
            data = json.loads(res.stdout)
            fmt = data.get("format") or {}
            try:
                info["duration"] = float(fmt.get("duration") or 0.0)
            except (TypeError, ValueError):
                info["duration"] = 0.0

            for stream in data.get("streams") or []:
                stype = stream.get("codec_type")
                tags = stream.get("tags") or {}
                lang = str(tags.get("language") or "und").lower()
                title = str(tags.get("title") or "")
                codec = str(stream.get("codec_name") or "").lower()
                idx = stream.get("index")
                if stype == "audio":
                    info["audio_tracks"].append(
                        {
                            "index": idx,
                            "codec": codec,
                            "language": lang,
                            "title": title,
                            "channels": stream.get("channels"),
                        }
                    )
                elif stype == "subtitle":
                    is_text = codec in TEXT_SUB_CODECS
                    is_image = codec in IMAGE_SUB_CODECS
                    info["subtitle_tracks"].append(
                        {
                            "index": idx,
                            "codec": codec,
                            "language": lang,
                            "title": title,
                            "is_text": is_text,
                            "is_image": is_image,
                            "is_english": _is_english_track({"language": lang, "title": title}),
                        }
                    )
        else:
            info["probe_error"] = (res.stderr or "ffprobe failed").strip()[:200]
    except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError) as exc:
        info["probe_error"] = str(exc)

    # Determine status and best English text track for 1-click extraction
    en_text_tracks = [t for t in info["subtitle_tracks"] if t["is_text"] and t["is_english"]]
    any_text_tracks = [t for t in info["subtitle_tracks"] if t["is_text"]]
    image_tracks = [t for t in info["subtitle_tracks"] if t["is_image"]]
    info["has_pgs"] = bool(image_tracks)

    # Prefer non-SDH English track if multiple exist
    if en_text_tracks:
        non_sdh = [t for t in en_text_tracks if "sdh" not in (t.get("title") or "").lower()]
        chosen = non_sdh[0] if non_sdh else en_text_tracks[0]
        info["recommended_extract_index"] = chosen["index"]
    elif any_text_tracks:
        info["recommended_extract_index"] = None

    if external:
        info["status"] = "ready"
    elif en_text_tracks:
        info["status"] = "embedded_text"
    elif image_tracks:
        info["status"] = "embedded_image"
    else:
        info["status"] = "missing"

    return info


def scan_directory(folder: Path) -> list[dict[str, Any]]:
    """Scan a directory for video files (non-recursive), ignoring split archives like .mkv.001."""
    folder = Path(folder)
    if not folder.exists() or not folder.is_dir():
        return []

    video_files = [
        entry
        for entry in folder.iterdir()
        if entry.is_file() and entry.suffix.lower() in VIDEO_EXTENSIONS
    ]
    if not video_files:
        return []

    with ThreadPoolExecutor(max_workers=4) as pool:
        items = list(pool.map(probe_video, video_files))

    status_rank = {
        "missing": 0,
        "embedded_image": 1,
        "embedded_text": 2,
        "ready": 3,
    }
    items.sort(key=lambda x: (status_rank.get(x["status"], 9), x["query"].lower()))
    return items


def default_srt_output_path(video_path: Path) -> Path:
    """Return canonical `<stem>.en.srt` path next to the video."""
    video_path = Path(video_path)
    return video_path.with_name(f"{video_path.stem}.en.srt")


def extract_embedded_subtitle(video_path: Path, stream_index: int, output_path: Path) -> Path:
    """Extract a text-based embedded subtitle track to SRT using FFmpeg (<1s)."""
    video_path = Path(video_path)
    output_path = Path(output_path)
    res = _run_subprocess(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(video_path),
            "-map",
            f"0:{int(stream_index)}",
            "-c:s",
            "srt",
            str(output_path),
        ],
        timeout=120,
    )
    if res.returncode != 0 or not output_path.exists() or output_path.stat().st_size == 0:
        raise RuntimeError(f"FFmpeg subtitle extraction failed: {(res.stderr or '').strip()[:300]}")
    return output_path


def extract_audio_wav(
    video_path: Path,
    output_wav: Path,
    audio_stream_index: int | None = None,
    start_seconds: float | None = None,
    duration_seconds: float | None = None,
) -> Path:
    """Extract 16kHz mono PCM WAV for Whisper inference."""
    video_path = Path(video_path)
    output_wav = Path(output_wav)
    cmd = ["ffmpeg", "-y", "-v", "error"]
    if start_seconds is not None and start_seconds > 0:
        cmd += ["-ss", f"{start_seconds:.3f}"]
    cmd += ["-i", str(video_path)]
    if duration_seconds is not None and duration_seconds > 0:
        cmd += ["-t", f"{duration_seconds:.3f}"]
    if audio_stream_index is not None:
        cmd += ["-map", f"0:{int(audio_stream_index)}"]
    else:
        cmd += ["-map", "0:a:0"]
    cmd += ["-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(output_wav)]
    res = _run_subprocess(cmd, timeout=900)
    if res.returncode != 0 or not output_wav.exists() or output_wav.stat().st_size == 0:
        raise RuntimeError(f"FFmpeg audio extraction failed: {(res.stderr or '').strip()[:300]}")
    return output_wav


def mux_subtitle_to_mkv(video_path: Path, srt_path: Path, output_path: Path) -> Path:
    """Losslessly mux an external SRT file into a new `.subbed.mkv` container."""
    video_path = Path(video_path)
    srt_path = Path(srt_path)
    output_path = Path(output_path)
    # Determine next subtitle stream index so metadata targets the newly added SRT
    info = probe_video(video_path)
    new_sub_idx = len(info.get("subtitle_tracks") or [])
    res = _run_subprocess(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(video_path),
            "-i",
            str(srt_path),
            "-map",
            "0",
            "-map",
            "1:0",
            "-c",
            "copy",
            "-c:s",
            "srt",
            f"-metadata:s:s:{new_sub_idx}",
            "language=eng",
            f"-metadata:s:s:{new_sub_idx}",
            "title=English (SubForge)",
            str(output_path),
        ],
        timeout=600,
    )
    if res.returncode != 0 or not output_path.exists():
        raise RuntimeError(f"FFmpeg mux failed: {(res.stderr or '').strip()[:300]}")
    return output_path


def compute_opensubtitles_hash(path: Path) -> str:
    """Compute the standard 64-bit OpenSubtitles hash (filesize + first 64KB + last 64KB)."""
    path = Path(path)
    longlongformat = "<q"
    bytesize = struct.calcsize(longlongformat)
    chunk_size = 65536
    filesize = path.stat().st_size
    if filesize < chunk_size * 2:
        # Fallback for tiny test files
        total = filesize
        with path.open("rb") as f:
            data = f.read()
        for i in range(0, len(data) - (len(data) % bytesize), bytesize):
            (val,) = struct.unpack(longlongformat, data[i : i + bytesize])
            total = (total + val) & 0xFFFFFFFFFFFFFFFF
        return f"{total:016x}"

    total = filesize
    with path.open("rb") as f:
        for _ in range(chunk_size // bytesize):
            (val,) = struct.unpack(longlongformat, f.read(bytesize))
            total = (total + val) & 0xFFFFFFFFFFFFFFFF
        f.seek(max(0, filesize - chunk_size), 0)
        for _ in range(chunk_size // bytesize):
            (val,) = struct.unpack(longlongformat, f.read(bytesize))
            total = (total + val) & 0xFFFFFFFFFFFFFFFF
    return f"{total:016x}"
