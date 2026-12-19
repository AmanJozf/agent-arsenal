"""CLI entry point for SubForge (Web UI launcher + Drag-and-Drop / batch subtitle generator)."""

from __future__ import annotations

import argparse
import sys
import threading
import time
import webbrowser
from pathlib import Path

from subforge.config import load_config
from subforge.media import (
    VIDEO_EXTENSIONS,
    default_srt_output_path,
    extract_embedded_subtitle,
    probe_video,
)
from subforge.online import download_subtitle, search_subtitles
from subforge.transcriber import generate_subtitles_local


def _print_progress(payload: dict) -> None:
    stage = payload.get("stage", "")
    pct = payload.get("progress", 0.0)
    if stage == "extracting_audio":
        print("  -> Extracting 16kHz audio track...", flush=True)
    elif stage == "loading_model":
        print(f"  -> Loading Whisper model '{payload.get('model_id')}' (CPU int8)...", flush=True)
    elif stage == "running":
        cur = payload.get("current_time")
        dur = payload.get("duration")
        if cur is not None and dur:
            print(f"\r  -> {pct:5.1f}%  [{_fmt_mmss(cur)} / {_fmt_mmss(dur)}]", end="", flush=True)
    elif stage == "done":
        print("\r  -> 100.0%  Done!                                  ", flush=True)


def _fmt_mmss(seconds: float) -> str:
    s = max(0, int(seconds))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h:d}:{m:02d}:{sec:02d}" if h else f"{m:02d}:{sec:02d}"


def process_file(
    video_path: Path,
    model_id: str | None = None,
    task: str = "transcribe",
    language: str = "auto",
    prefer_extract: bool = True,
    try_online: bool = False,
) -> None:
    cfg = load_config()
    if not video_path.exists():
        print(f"[SKIP] Not found: {video_path}")
        return
    if video_path.suffix.lower() not in VIDEO_EXTENSIONS:
        print(f"[SKIP] Not a supported video file: {video_path.name}")
        return

    info = probe_video(video_path)
    out_path = default_srt_output_path(video_path)
    print(f"\n[SubForge] {video_path.name}")
    print(f"  Detected title: {info['query']}" + (f" ({info['year']})" if info["year"] else ""))

    # Step 1: Instant embedded English text subtitle extraction (<1s)
    if prefer_extract and info.get("recommended_extract_index") is not None:
        stream_idx = info["recommended_extract_index"]
        print(f"  -> Found embedded English text track (stream #{stream_idx}). Extracting...")
        extract_embedded_subtitle(video_path, stream_idx, out_path)
        print(f"  [OK] Saved: {out_path.name}")
        return

    # Step 2: Optional online lookup before running CPU AI
    if try_online:
        print("  -> Checking online subtitle providers...")
        search = search_subtitles(video_path, info["query"], info["year"], cfg)
        if search["results"]:
            best = search["results"][0]
            try:
                download_subtitle(best, out_path, cfg)
                print(f"  [OK] Downloaded from {best['provider']}: {out_path.name}")
                return
            except Exception as exc:
                print(f"  -> Online download failed ({exc}); falling back to local AI.")

    # Step 3: Local AI Whisper (CPU int8 + Silero VAD)
    chosen_model = model_id
    if not chosen_model:
        chosen_model = cfg["default_translate_model"] if task == "translate" else cfg["default_en_model"]

    print(f"  -> Running local faster-whisper ({chosen_model}, task={task}, lang={language}, threads={cfg['cpu_threads']})")
    result = generate_subtitles_local(
        video_path=video_path,
        output_path=out_path,
        model_id=chosen_model,
        task=task,
        language=language,
        cpu_threads=int(cfg.get("cpu_threads", 4)),
        progress_cb=_print_progress,
    )
    print(f"  [OK] Saved {result['segment_count']} cues ({result['detected_language']}) -> {out_path.name}")


def launch_ui(host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True) -> None:
    import uvicorn

    url = f"http://{host}:{port}"
    print(f"SubForge Web UI running at {url}")
    if open_browser:
        threading.Thread(
            target=lambda: (time.sleep(0.9), webbrowser.open(url)),
            daemon=True,
        ).start()
    uvicorn.run("subforge.server:app", host=host, port=port, log_level="warning")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="subforge",
        description="Local-first English subtitle creator and manager powered by faster-whisper & FFmpeg",
    )
    parser.add_argument("files", nargs="*", help="Video file(s) or folder(s) to generate subtitles for")
    parser.add_argument("--ui", action="store_true", help="Launch the local SubForge Web UI")
    parser.add_argument("--host", default="127.0.0.1", help="Web UI host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Web UI port (default: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser with --ui")
    parser.add_argument("--model", default=None, help="Whisper model id (e.g. distil-small.en, small, medium)")
    parser.add_argument("--task", choices=["transcribe", "translate"], default="transcribe", help="transcribe or translate to English")
    parser.add_argument("--lang", default="auto", help="Audio language code (e.g. auto, en, ml, hi, ta)")
    parser.add_argument("--online", action="store_true", help="Try online subtitle lookup before local AI")
    parser.add_argument("--no-extract", action="store_true", help="Skip embedded subtitle extraction and force AI/online")

    args = parser.parse_args(argv)

    if args.ui or not args.files:
        launch_ui(host=args.host, port=args.port, open_browser=not args.no_browser)
        return 0

    targets: list[Path] = []
    for raw in args.files:
        p = Path(raw)
        if p.is_dir():
            targets.extend(sorted(f for f in p.iterdir() if f.is_file() and f.suffix.lower() in VIDEO_EXTENSIONS))
        else:
            targets.append(p)

    for target in targets:
        try:
            process_file(
                target,
                model_id=args.model,
                task=args.task,
                language=args.lang,
                prefer_extract=not args.no_extract,
                try_online=args.online,
            )
        except Exception as exc:
            print(f"  [ERROR] {target.name}: {exc}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
