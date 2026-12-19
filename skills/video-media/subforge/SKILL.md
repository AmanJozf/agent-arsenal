---
name: subforge
description: Fast, local-first English subtitle creator and manager powered by faster-whisper, Groq Whisper Large v3, FFmpeg, and online subtitle lookup. Use when extracting embedded subtitles, searching online SRTs, generating or translating movie subtitles to English (including auto-detecting spoken audio language), syncing SRT timing, or losslessly muxing subtitles into MKV.
---

# SubForge — Local English Subtitle Studio

Fast, local-first English subtitle creator and manager built for Windows laptops (CPU-friendly `faster-whisper` `int8` + Silero VAD + FFmpeg), with optional ultra-fast **Groq Cloud Whisper Large v3** (~1–2 min for a full 2-hour movie).

## Capabilities

1. **Instant Embedded Extraction (`<1s`):** Detects embedded English text tracks (`subrip`, `ass`, `ssa`, `webvtt`) inside `.mkv`/`.mp4` and extracts them to `<Movie>.en.srt` via FFmpeg. Flags bitmap `PGS` tracks (`hdmv_pgs_subtitle`) as image-only.
2. **Smart Filename Cleaning:** Parses messy Telegram/scene filenames (`@CC`, `[CC]`, tracker domains, underscores, release tags) into clean search queries + release year, while ignoring split archives like `.mkv.001`.
3. **Online Subtitle Lookup:** Supports optional free **SubDL API v1** and **OpenSubtitles.com** (64-bit `moviehash` matching) keys in Settings, plus a built-in zero-key YTS-Subs / YIFY fallback.
4. **Auto-Language English AI Subtitles (`Always English`):**
   - **Groq Cloud Large v3 (recommended, ~1–2 min/movie):** Automatically samples a 25s audio clip to detect the spoken language. English → `/audio/transcriptions` (`language=en`); any other language (Indonesian, Malayalam, Hindi, Tamil, Japanese, Korean, etc.) → `/audio/translations` (always outputs English).
   - **Local CPU fallback (`faster-whisper` `int8` + Silero VAD):** Free and offline. Uses `distil-small.en` for English (~3.5× realtime on Intel i5-1135G7) and full-decoder `small`/`medium`/`large-v3` for translation (deliberately excludes `large-v3-turbo` for translation because its pruned 4-layer decoder drifts back to source language).
   - **PyAV Compatibility Note:** Decodes FFmpeg-extracted 16kHz mono PCM WAV directly into a `float32` NumPy array (`wave` + `numpy`) to bypass `av 19+` `metadata_errors` incompatibility with `faster-whisper 1.2.1`.
5. **Cinema-Standard SRT Studio:** Balanced 42-char 2-line wrapping, non-overlapping timestamps, inline editor, `-1.0s / -0.5s / +0.5s / +1.0s` / custom timestamp shifter, and lossless `.subbed.mkv` muxing.

## Setup (For Anyone Cloning This Repo)

Requires **FFmpeg** (with `ffprobe`) on `PATH` and **uv** (or Python 3.12).

```powershell
cd skills/video-media/subforge
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -e .
```

## Usage

### Web UI (Recommended)
Double-click `Start_SubForge.bat` or run:
```powershell
.venv\Scripts\python.exe -m subforge.cli --ui
```
Opens `http://127.0.0.1:8765`. Click **Settings** to paste optional free keys:
- **Groq API Key** (`console.groq.com`) — unlocks ~1–2 min full-movie English subtitles
- **SubDL API Key** (`subdl.com/panel/api`) — best online coverage for English & Indian/regional movies
- **OpenSubtitles API Key** (`opensubtitles.com`) — exact 64-bit `moviehash` matching

### Drag & Drop / CLI
- Drag video file(s) onto `Drop_Movie_Here.bat`, or run:
```powershell
.venv\Scripts\python.exe -m subforge.cli "C:\path\to\movie.mkv" --online
.venv\Scripts\python.exe -m subforge.cli "C:\path\to\movie.mp4" --task translate --lang ml --model medium
```

### Tests
```powershell
.venv\Scripts\pytest.exe -v tests/test_subforge.py
```

## Security
- API keys are stored strictly in a local, git-ignored `config.json` (never committed).
- No movie files or generated `.srt`/`.mkv` outputs are tracked in git.
