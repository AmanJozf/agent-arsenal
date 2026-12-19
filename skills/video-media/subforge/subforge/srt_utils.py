"""Cinema-standard SRT formatting, wrapping, parsing, time-shifting, and encoding normalization."""

from __future__ import annotations

import re
from typing import Any

_TS_RE = re.compile(
    r"^\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})"
)


def format_timestamp(seconds: float) -> str:
    """Format seconds as SRT timestamp HH:MM:SS,mmm, clamped >= 0."""
    clamped = max(0.0, float(seconds))
    total_ms = int(round(clamped * 1000.0))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _parse_ts_parts(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")[:3]) / 1000.0


def wrap_subtitle_text(text: str, max_chars: int = 42, max_lines: int = 2) -> str:
    """Balance subtitle text cleanly across at most `max_lines` lines of `max_chars`."""
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if not cleaned:
        return ""
    if len(cleaned) <= max_chars or max_lines <= 1:
        return cleaned

    words = cleaned.split(" ")
    if max_lines == 2:
        # Pick split point yielding the most balanced two lines <= max_chars when possible
        best_split = None
        best_score = float("inf")
        for i in range(1, len(words)):
            left = " ".join(words[:i])
            right = " ".join(words[i:])
            overflow = max(0, len(left) - max_chars) + max(0, len(right) - max_chars)
            diff = abs(len(left) - len(right))
            # Slightly penalize overflow heavily so we fit within max_chars first
            score = overflow * 1000 + diff
            if score < best_score:
                best_score = score
                best_split = (left, right)
        if best_split:
            return f"{best_split[0]}\n{best_split[1]}"

    # Fallback greedy wrapping for max_lines > 2
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and len(candidate) > max_chars and len(lines) < max_lines - 1:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return "\n".join(lines)


def segments_to_srt(
    segments: list[dict[str, Any]],
    max_chars: int = 42,
    max_lines: int = 2,
    min_duration: float = 0.8,
) -> str:
    """Convert [{start, end, text}, ...] into clean, non-overlapping UTF-8 SRT."""
    # Filter empty and sort chronologically
    valid: list[dict[str, Any]] = []
    for seg in segments:
        text = re.sub(r"\s+", " ", str(seg.get("text", "")).strip())
        if not text:
            continue
        start = max(0.0, float(seg.get("start", 0.0)))
        end = max(start + 0.1, float(seg.get("end", start + min_duration)))
        valid.append({"start": start, "end": end, "text": text})

    valid.sort(key=lambda s: (s["start"], s["end"]))

    cues: list[str] = []
    prev_end = -1.0
    for idx, seg in enumerate(valid, start=1):
        start = seg["start"]
        end = seg["end"]
        if prev_end >= 0.0 and start <= prev_end:
            start = prev_end + 0.01
        # Prevent Whisper silence-stretch bugs where a short cue starts during a quiet walk
        # long before the line is actually spoken (keep `end` anchored, pull `start` forward).
        max_natural_dur = max(3.5, min(7.0, 1.2 + len(seg["text"]) * 0.08))
        if end - start > max_natural_dur:
            start = end - max_natural_dur
        if end - start < min_duration:
            desired_end = start + min_duration
            if idx < len(valid):
                next_start = valid[idx]["start"]
                if next_start > start + 0.1:
                    end = min(desired_end, next_start - 0.01)
                else:
                    end = max(end, start + 0.2)
            else:
                end = desired_end
        if end <= start:
            end = start + 0.2
        prev_end = end

        wrapped = wrap_subtitle_text(seg["text"], max_chars=max_chars, max_lines=max_lines)
        cues.append(f"{idx}\n{format_timestamp(start)} --> {format_timestamp(end)}\n{wrapped}")

    return ("\n\n".join(cues) + "\n") if cues else ""


def parse_srt(content: str) -> list[dict[str, Any]]:
    """Parse SRT text into a list of {index, start, end, text} dicts."""
    normalized = content.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    blocks = re.split(r"\n{2,}", normalized.strip())
    cues: list[dict[str, Any]] = []
    for block in blocks:
        lines = block.split("\n")
        if len(lines) < 2:
            continue
        ts_line_idx = 0
        cue_index: int | str = len(cues) + 1
        if _TS_RE.match(lines[0]):
            ts_line_idx = 0
        elif len(lines) >= 2 and _TS_RE.match(lines[1]):
            ts_line_idx = 1
            raw_idx = lines[0].strip()
            cue_index = int(raw_idx) if raw_idx.isdigit() else raw_idx
        else:
            continue

        match = _TS_RE.match(lines[ts_line_idx])
        if not match:
            continue
        start = _parse_ts_parts(*match.groups()[:4])
        end = _parse_ts_parts(*match.groups()[4:])
        text = "\n".join(lines[ts_line_idx + 1 :]).strip()
        cues.append({"index": cue_index, "start": start, "end": end, "text": text})
    return cues


def shift_srt(content: str, offset_seconds: float) -> str:
    """Shift all cue timestamps by offset_seconds (clamping to 0.0), preserving indices & text."""
    cues = parse_srt(content)
    out: list[str] = []
    for i, cue in enumerate(cues, start=1):
        new_start = max(0.0, cue["start"] + offset_seconds)
        new_end = max(new_start + 0.05, cue["end"] + offset_seconds)
        idx = cue["index"] if cue.get("index") else i
        out.append(f"{idx}\n{format_timestamp(new_start)} --> {format_timestamp(new_end)}\n{cue['text']}")
    return ("\n\n".join(out) + "\n") if out else ""


def normalize_subtitle_bytes(raw: bytes) -> str:
    """Decode subtitle bytes safely across UTF-8-SIG, UTF-8, Windows-1252, and Latin-1."""
    if not raw:
        return ""
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = raw.decode(encoding)
            return text.replace("\r\n", "\n").replace("\r", "\n")
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
