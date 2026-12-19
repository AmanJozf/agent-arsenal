"""Optional fast Groq LLM punctuation & formatting polish pass for SRT subtitles.

Targets only suspect cues (missing sentence-ending punctuation or merged multi-sentence
runs with mid-line capitals) and strictly preserves cue indices and timestamps 1:1.
"""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from subforge.srt_utils import format_timestamp, parse_srt, wrap_subtitle_text

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_POLISH_MODEL = "openai/gpt-oss-20b"

# Matches a lowercase word/letter followed by whitespace and a capital-started word (excluding "I" / "I'...")
_MID_SENTENCE_RUN_RE = re.compile(r"[a-z0-9]\s+(?!(?:I|I'[a-z]+)\b)[A-Z][a-z]")
_ENDS_WITH_PUNCT_RE = re.compile(r'[.?!…"\')\]\-—]\s*$')


def is_suspect_cue_text(text: str) -> bool:
    """Return True if a cue likely needs missing punctuation or sentence boundary cleanup."""
    flat = re.sub(r"\s+", " ", (text or "").strip())
    if not flat or flat in {".", "..", "..."}:
        return False
    words = flat.split(" ")
    if len(words) < 4:
        return False
    # Missing sentence-ending punctuation on a full phrase
    if len(words) >= 6 and not _ENDS_WITH_PUNCT_RE.search(flat):
        return True
    # Run-on merged sentences (e.g., "...like it You a real patent Hello sir This...")
    if len(words) >= 7 and _MID_SENTENCE_RUN_RE.search(flat) and not re.search(r"[.?!]", flat):
        return True
    return False


def _polish_batch(
    batch: list[dict[str, Any]],
    api_key: str,
    client: httpx.Client,
    model: str = DEFAULT_POLISH_MODEL,
) -> dict[int, str]:
    payload_items = [{"id": item["pos"], "text": item["text"]} for item in batch]
    system_prompt = (
        "You are a subtitle punctuation proofreader. "
        "For each JSON item, restore natural English punctuation (periods, commas, question marks, "
        "exclamation marks, apostrophes) and capitalization. "
        "When a single cue clearly merges multiple short sentences or speaker turns, "
        "punctuate each sentence properly (you may use a single newline between two distinct speakers). "
        "Do NOT invent dialogue, omit words, censor, or change the meaning. "
        "Return strictly a JSON object: {\"items\": [{\"id\": <int>, \"text\": \"<string>\"}, ...]}."
    )
    resp = client.post(
        GROQ_CHAT_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps({"items": payload_items}, ensure_ascii=False)},
            ],
        },
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    parsed = json.loads(content)
    out: dict[int, str] = {}
    for entry in parsed.get("items") or []:
        if not isinstance(entry, dict):
            continue
        eid = entry.get("id")
        etext = entry.get("text")
        if isinstance(eid, int) and isinstance(etext, str) and etext.strip():
            out[eid] = etext.strip()
    return out


def polish_srt_with_groq(
    srt_content: str,
    api_key: str,
    model: str = DEFAULT_POLISH_MODEL,
    batch_size: int = 35,
    client: httpx.Client | None = None,
) -> tuple[str, int]:
    """Polish punctuation in suspect cues only, strictly preserving all indices and timestamps.

    Returns (polished_srt, updated_cue_count). Never raises on API failure; falls back to original text.
    """
    if not api_key or not srt_content.strip():
        return srt_content, 0

    cues = parse_srt(srt_content)
    if not cues:
        return srt_content, 0

    suspects = [
        {"pos": pos, "text": cue["text"]}
        for pos, cue in enumerate(cues)
        if is_suspect_cue_text(cue["text"])
    ]
    if not suspects:
        return srt_content, 0

    replacements: dict[int, str] = {}
    owns_client = client is None
    http = client if client is not None else httpx.Client(timeout=45.0)
    try:
        for i in range(0, len(suspects), batch_size):
            batch = suspects[i : i + batch_size]
            try:
                replacements.update(_polish_batch(batch, api_key, http, model=model))
            except Exception:
                # Fail soft per batch so original timestamps/subtitles are always preserved
                continue
    finally:
        if owns_client:
            http.close()

    if not replacements:
        return srt_content, 0

    updated = 0
    out_blocks: list[str] = []
    for pos, cue in enumerate(cues):
        idx = cue["index"] if cue.get("index") else pos + 1
        text = cue["text"]
        if pos in replacements:
            candidate = replacements[pos].replace("\r\n", "\n").replace("\r", "\n").strip()
            if "\n" not in candidate:
                candidate = wrap_subtitle_text(candidate, max_chars=42, max_lines=2)
            if candidate != text:
                updated += 1
            text = candidate
        out_blocks.append(f"{idx}\n{format_timestamp(cue['start'])} --> {format_timestamp(cue['end'])}\n{text}")

    return ("\n\n".join(out_blocks) + "\n"), updated
