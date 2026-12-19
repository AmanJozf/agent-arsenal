"""Online English subtitle search and download (SubDL API v1, OpenSubtitles.com REST API, zero-key YIFY/YTS-Subs fallback)."""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus, urljoin

import httpx

from subforge.media import compute_opensubtitles_hash
from subforge.srt_utils import normalize_subtitle_bytes

USER_AGENT = "SubForge v1.0"
SUBDL_API_URL = "https://api.subdl.com/api/v1/subtitles"
SUBDL_DL_BASE = "https://dl.subdl.com"
OPENSUBTITLES_API_URL = "https://api.opensubtitles.com/api/v1"


def _search_subdl(
    query: str,
    year: int | None,
    api_key: str,
    client: httpx.Client,
) -> tuple[list[dict[str, Any]], str | None]:
    params: dict[str, Any] = {
        "api_key": api_key,
        "film_name": query,
        "languages": "EN",
        "subs_per_page": 15,
        "comment": 1,
    }
    if year:
        params["year"] = year
    try:
        resp = client.get(SUBDL_API_URL, params=params, timeout=12.0)
        resp.raise_for_status()
        data = resp.json()
        if not data.get("status"):
            return [], f"SubDL returned: {data.get('error') or 'no match'}"
        items: list[dict[str, Any]] = []
        for sub in data.get("subtitles") or []:
            rel_url = sub.get("url") or ""
            if not rel_url:
                continue
            dl_url = rel_url if rel_url.startswith("http") else f"{SUBDL_DL_BASE}{rel_url}"
            items.append(
                {
                    "provider": "SubDL",
                    "id": str(sub.get("sd_id") or sub.get("name") or rel_url),
                    "title": sub.get("release_name") or sub.get("name") or query,
                    "author": sub.get("author") or "",
                    "language": "EN",
                    "hi": bool(sub.get("hi")),
                    "download_url": dl_url,
                    "file_id": None,
                    "format": "zip",
                }
            )
        return items, None
    except Exception as exc:
        return [], f"SubDL error: {exc}"


def _search_opensubtitles(
    video_path: Path | None,
    query: str,
    year: int | None,
    api_key: str,
    client: httpx.Client,
) -> tuple[list[dict[str, Any]], str | None]:
    headers = {
        "Api-Key": api_key,
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    params: dict[str, Any] = {
        "query": query,
        "languages": "en",
    }
    if year:
        params["year"] = year
    if video_path and video_path.exists():
        try:
            params["moviehash"] = compute_opensubtitles_hash(video_path)
        except OSError:
            pass
    try:
        resp = client.get(f"{OPENSUBTITLES_API_URL}/subtitles", params=params, headers=headers, timeout=12.0)
        resp.raise_for_status()
        data = resp.json()
        items: list[dict[str, Any]] = []
        for entry in data.get("data") or []:
            attrs = entry.get("attributes") or {}
            files = attrs.get("files") or []
            if not files:
                continue
            f0 = files[0]
            file_id = f0.get("file_id")
            if not file_id:
                continue
            release = attrs.get("release") or f0.get("file_name") or query
            items.append(
                {
                    "provider": "OpenSubtitles",
                    "id": str(file_id),
                    "title": release,
                    "author": str(attrs.get("uploader", {}).get("name") or ""),
                    "language": "EN",
                    "hi": bool(attrs.get("hearing_impaired")),
                    "hash_match": bool(attrs.get("moviehash_match")),
                    "downloads": attrs.get("download_count"),
                    "download_url": None,
                    "file_id": file_id,
                    "format": "srt",
                }
            )
        # Prioritize moviehash matches first
        items.sort(key=lambda x: (not x.get("hash_match", False), -(x.get("downloads") or 0)))
        return items[:15], None
    except Exception as exc:
        return [], f"OpenSubtitles error: {exc}"


def _search_yts_fallback(
    query: str,
    year: int | None,
    client: httpx.Client,
) -> tuple[list[dict[str, Any]], str | None]:
    """Best-effort zero-key YTS-Subs / YIFY subtitles search (gracefully degrades if unreachable)."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }
    q = f"{query} {year}".strip() if year else query
    results: list[dict[str, Any]] = []

    # Try yts-subs.com JSON API first
    try:
        api_url = f"https://yts-subs.com/api/search?q={quote_plus(query)}"
        resp = client.get(api_url, headers=headers, timeout=8.0, follow_redirects=True)
        if resp.status_code == 200 and "application/json" in resp.headers.get("content-type", ""):
            payload = resp.json()
            movies = payload if isinstance(payload, list) else payload.get("movies") or []
            if movies:
                chosen = movies[0]
                if year:
                    for m in movies:
                        if str(m.get("mov_year") or m.get("year") or "") == str(year):
                            chosen = m
                            break
                imdb = chosen.get("mov_imdb_code") or chosen.get("imdb_code")
                if imdb:
                    page_resp = client.get(
                        f"https://yts-subs.com/movie-imdb/{imdb}",
                        headers=headers,
                        timeout=8.0,
                        follow_redirects=True,
                    )
                    if page_resp.status_code == 200:
                        html = page_resp.text
                        # Parse English subtitle rows pointing to /subtitles/<slug>
                        row_matches = re.findall(
                            r'href="(/subtitles/[^"]+)"[^>]*>([^<]+)',
                            html,
                            flags=re.IGNORECASE,
                        )
                        seen: set[str] = set()
                        for href, label in row_matches:
                            if "english" not in href.lower() and "english" not in label.lower():
                                continue
                            if href in seen:
                                continue
                            seen.add(href)
                            slug_dl = href.replace("/subtitles/", "/subtitle/") + ".zip"
                            results.append(
                                {
                                    "provider": "YTS-Subs",
                                    "id": href,
                                    "title": re.sub(r"\s+", " ", label).strip() or query,
                                    "author": "",
                                    "language": "EN",
                                    "hi": "hi" in label.lower(),
                                    "download_url": urljoin("https://yts-subs.com", slug_dl),
                                    "file_id": None,
                                    "format": "zip",
                                }
                            )
                        if results:
                            return results[:12], None
    except Exception:
        pass

    # Secondary zero-key fallback: yifysubtitles.ch HTML search
    try:
        search_url = f"https://yifysubtitles.ch/search?q={quote_plus(q)}"
        resp = client.get(search_url, headers=headers, timeout=8.0, follow_redirects=True)
        if resp.status_code == 200:
            movie_links = re.findall(r'href="(/movie-imdb/tt\d+)"', resp.text)
            if movie_links:
                m_resp = client.get(
                    urljoin("https://yifysubtitles.ch", movie_links[0]),
                    headers=headers,
                    timeout=8.0,
                    follow_redirects=True,
                )
                if m_resp.status_code == 200:
                    sub_links = re.findall(
                        r'href="(/subtitles/[^"]+-english-[^"]+)"',
                        m_resp.text,
                        flags=re.IGNORECASE,
                    )
                    seen_ch: set[str] = set()
                    for href in sub_links:
                        if href in seen_ch:
                            continue
                        seen_ch.add(href)
                        nice_title = href.rsplit("/", 1)[-1].replace("-", " ").title()
                        dl_href = href.replace("/subtitles/", "/subtitle/") + ".zip"
                        results.append(
                            {
                                "provider": "YIFY",
                                "id": href,
                                "title": nice_title,
                                "author": "",
                                "language": "EN",
                                "hi": False,
                                "download_url": urljoin("https://yifysubtitles.ch", dl_href),
                                "file_id": None,
                                "format": "zip",
                            }
                        )
                    if results:
                        return results[:12], None
    except Exception as exc:
        return [], f"Zero-key YTS/YIFY fallback unavailable: {exc}"

    return [], "Zero-key YTS/YIFY fallback found no English matches."


def search_subtitles(
    video_path: Path | None,
    query: str,
    year: int | None,
    config: dict[str, Any],
) -> dict[str, Any]:
    """Search configured online subtitle providers and return unified results + notes."""
    results: list[dict[str, Any]] = []
    notes: list[str] = []

    subdl_key = (config.get("subdl_api_key") or "").strip()
    os_key = (config.get("opensubtitles_api_key") or "").strip()

    with httpx.Client(headers={"User-Agent": USER_AGENT}, follow_redirects=True) as client:
        if subdl_key:
            items, note = _search_subdl(query, year, subdl_key, client)
            results.extend(items)
            if note:
                notes.append(note)
        else:
            notes.append("SubDL key not set (optional free key in Settings gives best movie coverage).")

        if os_key:
            items, note = _search_opensubtitles(video_path, query, year, os_key, client)
            results.extend(items)
            if note:
                notes.append(note)
        else:
            notes.append("OpenSubtitles key not set (optional free key in Settings enables moviehash matching).")

        # Always try zero-key fallback if no keyed provider returned results (or as extra options)
        if not results:
            items, note = _search_yts_fallback(query, year, client)
            results.extend(items)
            if note and not items:
                notes.append(note)

    return {"results": results, "provider_notes": notes}


def _extract_best_srt_from_zip(raw_bytes: bytes) -> bytes:
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        srt_names = [
            name for name in zf.namelist()
            if name.lower().endswith(".srt") and not name.startswith("__MACOSX")
        ]
        if not srt_names:
            raise RuntimeError("Downloaded archive did not contain any .srt file.")
        # Prefer English-labeled file if multiple SRTs inside ZIP
        en_names = [n for n in srt_names if re.search(r"(?:^|[._\-\s])(en|eng|english)(?:$|[._\-\s])", n, re.I)]
        chosen = en_names[0] if en_names else srt_names[0]
        return zf.read(chosen)


def download_subtitle(
    result: dict[str, Any],
    output_path: Path,
    config: dict[str, Any],
) -> Path:
    """Download an online subtitle result, extract from ZIP if needed, normalize to UTF-8, and save."""
    output_path = Path(output_path)
    provider = (result.get("provider") or "").lower()

    with httpx.Client(
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
            )
        },
        follow_redirects=True,
        timeout=20.0,
    ) as client:
        dl_url = result.get("download_url")
        if provider == "opensubtitles" and result.get("file_id"):
            os_key = (config.get("opensubtitles_api_key") or "").strip()
            if not os_key:
                raise RuntimeError("OpenSubtitles API key is required to download this subtitle.")
            resp = client.post(
                f"{OPENSUBTITLES_API_URL}/download",
                json={"file_id": int(result["file_id"])},
                headers={"Api-Key": os_key, "User-Agent": USER_AGENT},
            )
            resp.raise_for_status()
            dl_url = resp.json().get("link")
            if not dl_url:
                raise RuntimeError("OpenSubtitles did not return a download link.")

        if not dl_url:
            raise RuntimeError("Subtitle entry has no download URL.")

        raw_resp = client.get(dl_url)
        raw_resp.raise_for_status()
        raw_bytes = raw_resp.content

    if raw_bytes[:2] == b"PK" or (result.get("format") == "zip" and zipfile.is_zipfile(io.BytesIO(raw_bytes))):
        raw_bytes = _extract_best_srt_from_zip(raw_bytes)

    text = normalize_subtitle_bytes(raw_bytes)
    if "-->" not in text:
        raise RuntimeError("Downloaded file does not look like a valid SRT subtitle.")

    output_path.write_text(text.strip() + "\n", encoding="utf-8")
    return output_path
