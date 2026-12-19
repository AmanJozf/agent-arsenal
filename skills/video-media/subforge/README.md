# SubForge

Fast, local-first English subtitle creator and manager built for Windows laptops (CPU-optimized with `faster-whisper` `int8` + Silero VAD + FFmpeg).

## Quick Start

- **Web UI (recommended):** Double-click `Start_SubForge.bat` (opens `http://127.0.0.1:8765`).
- **Drag & Drop:** Drag one or more video files onto `Drop_Movie_Here.bat` to auto-extract embedded English subtitles, check online sources, or run local AI generation.
- **CLI:**
  ```powershell
  .venv\Scripts\python.exe -m subforge.cli --ui
  .venv\Scripts\python.exe -m subforge.cli "C:\path\to\movie.mkv" --online
  .venv\Scripts\python.exe -m subforge.cli "C:\path\to\malayalam_movie.mp4" --task translate --lang ml --model medium
  ```

## Features

1. **Instant 1-Click Extraction (<1s):** Detects embedded English text tracks (`subrip`, `ass`, `ssa`, `webvtt`) inside MKVs and exports clean `.en.srt` files with FFmpeg.
2. **Online Subtitle Lookup:**
   - Optional free **SubDL API v1** key (best coverage for English, Bollywood, Malayalam & Tamil releases)
   - Optional free **OpenSubtitles.com API** key (exact 64-bit `moviehash` matching)
   - Built-in zero-key YTS-Subs / YIFY fallback
3. **Local AI Subtitle Creator (`faster-whisper` CPU `int8` + Silero VAD):**
   - Tuned for 4-core CPUs (`cpu_threads=4`, `compute_type="int8"`).
   - **English audio (`transcribe`):** `distil-small.en` (fast default), `small.en`, `medium.en`.
   - **Non-English → English (`translate`):** `small`, `medium` (recommended full-decoder balance), `large-v3`. Deliberately avoids `large-v3-turbo` for translation because its pruned decoder drifts back to the source language.
   - Optional **Groq Cloud Whisper Large v3** (if you add a free Groq key in Settings) for ~1–2 minute full-movie subtitles.
4. **Cinema-Standard SRT Formatting & Timing Sync:** Balanced 42-char 2-line wrapping, non-overlapping timestamps, encoding normalization, inline editor, `-1.0s / -0.5s / +0.5s / +1.0s` / custom timestamp shifter, and lossless `.subbed.mkv` muxing.
