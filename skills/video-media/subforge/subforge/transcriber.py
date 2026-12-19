"""faster-whisper CPU int8 + Silero VAD transcription/translation engine, plus optional Groq Whisper cloud mode."""

from __future__ import annotations

import math
import subprocess
import tempfile
import threading
import time
import wave
from pathlib import Path
from typing import Any, Callable

import httpx
import numpy as np

from subforge.media import extract_audio_wav
from subforge.polish import polish_srt_with_groq
from subforge.srt_utils import segments_to_srt

# NOTE: large-v3-turbo is intentionally excluded from translate models because its pruned 4-layer
# decoder drifts back to the source language on translation tasks (e.g., Malayalam -> English).
MODEL_CATALOG: list[dict[str, Any]] = [
    {
        "id": "distil-small.en",
        "repo": "Systran/faster-distil-whisper-small.en",
        "label": "Distil Small EN (Fast CPU)",
        "tasks": ["transcribe"],
        "english_only": True,
        "provider": "local",
        "speed_hint": "Fastest on i5 CPU (~2.5-4x realtime with int8)",
        "download_mb": 340,
        "recommended_for": "transcribe",
    },
    {
        "id": "small.en",
        "repo": "Systran/faster-whisper-small.en",
        "label": "Small EN (Balanced CPU)",
        "tasks": ["transcribe"],
        "english_only": True,
        "provider": "local",
        "speed_hint": "Good accuracy (~1.5-2.5x realtime on i5 CPU)",
        "download_mb": 480,
        "recommended_for": None,
    },
    {
        "id": "medium.en",
        "repo": "Systran/faster-whisper-medium.en",
        "label": "Medium EN (High Accuracy)",
        "tasks": ["transcribe"],
        "english_only": True,
        "provider": "local",
        "speed_hint": "Slow on CPU (~0.4-0.7x realtime); great for accents",
        "download_mb": 1500,
        "recommended_for": None,
    },
    {
        "id": "small",
        "repo": "Systran/faster-whisper-small",
        "label": "Small Multilingual (Fast Translate)",
        "tasks": ["transcribe", "translate"],
        "english_only": False,
        "provider": "local",
        "speed_hint": "Faster on CPU (~1-2x realtime); decent translation",
        "download_mb": 480,
        "recommended_for": None,
    },
    {
        "id": "medium",
        "repo": "Systran/faster-whisper-medium",
        "label": "Medium Multilingual (Best CPU Translate)",
        "tasks": ["transcribe", "translate"],
        "english_only": False,
        "provider": "local",
        "speed_hint": "Full decoder for Malayalam/Hindi/Tamil -> English (slower on CPU)",
        "download_mb": 1500,
        "recommended_for": "translate",
    },
    {
        "id": "large-v3",
        "repo": "Systran/faster-whisper-large-v3",
        "label": "Large v3 (Max Accuracy)",
        "tasks": ["transcribe", "translate"],
        "english_only": False,
        "provider": "local",
        "speed_hint": "Highest translation quality; very slow on CPU (overnight)",
        "download_mb": 3000,
        "recommended_for": None,
    },
    {
        "id": "groq-large-v3",
        "repo": "whisper-large-v3",
        "label": "Groq Cloud Large v3 (Ultra-Fast)",
        "tasks": ["transcribe", "translate"],
        "english_only": False,
        "provider": "groq",
        "speed_hint": "Full 2h movie in ~1-2 minutes (requires free Groq API key)",
        "download_mb": 0,
        "recommended_for": None,
    },
]

_MODELS_BY_ID = {m["id"]: m for m in MODEL_CATALOG}
_MODEL_CACHE: dict[tuple[str, int], Any] = {}
_CACHE_LOCK = threading.Lock()


class JobCancelledError(RuntimeError):
    """Raised when a user cancels an active transcription job."""


def resolve_model_spec(model_id: str, task: str) -> dict[str, Any]:
    """Resolve model spec and guarantee translate/auto tasks never use .en-only or turbo models."""
    spec = _MODELS_BY_ID.get(model_id)
    if spec is None:
        spec = _MODELS_BY_ID["medium" if task in {"translate", "auto"} else "distil-small.en"]
    if task in {"translate", "auto"} and (spec["english_only"] or "turbo" in spec["id"].lower()):
        spec = _MODELS_BY_ID["medium"]
    return spec


def _load_wav_float32(wav_path: Path) -> np.ndarray:
    """Load a 16kHz mono 16-bit PCM WAV directly into float32 numpy array (bypasses PyAV version quirks)."""
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.readframes(wf.getnframes())
    audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    return audio


def _get_whisper_model(repo: str, cpu_threads: int) -> Any:
    key = (repo, cpu_threads)
    with _CACHE_LOCK:
        cached = _MODEL_CACHE.get(key)
        if cached is not None:
            return cached
        from faster_whisper import WhisperModel

        model = WhisperModel(
            repo,
            device="cpu",
            compute_type="int8",
            cpu_threads=cpu_threads,
        )
        # Keep only the latest loaded model in memory to avoid bloating laptop RAM
        _MODEL_CACHE.clear()
        _MODEL_CACHE[key] = model
        return model


ProgressCallback = Callable[[dict[str, Any]], None]


def generate_subtitles_local(
    video_path: Path,
    output_path: Path,
    model_id: str = "distil-small.en",
    task: str = "transcribe",
    language: str = "auto",
    audio_stream_index: int | None = None,
    cpu_threads: int = 4,
    progress_cb: ProgressCallback | None = None,
    cancel_event: threading.Event | None = None,
    input_is_wav: bool = False,
) -> dict[str, Any]:
    """Run local faster-whisper CPU int8 + Silero VAD and write clean `.en.srt`."""
    video_path = Path(video_path)
    output_path = Path(output_path)
    spec = resolve_model_spec(model_id, task)

    def emit(payload: dict[str, Any]) -> None:
        if progress_cb:
            progress_cb(payload)

    def check_cancel() -> None:
        if cancel_event and cancel_event.is_set():
            raise JobCancelledError("Cancelled by user.")

    with tempfile.TemporaryDirectory(prefix="subforge_") as tmp_dir:
        check_cancel()
        if input_is_wav and video_path.suffix.lower() == ".wav":
            wav_path = video_path
        else:
            emit({"stage": "extracting_audio", "progress": 2.0})
            wav_path = Path(tmp_dir) / "audio_16k.wav"
            extract_audio_wav(video_path, wav_path, audio_stream_index=audio_stream_index)

        check_cancel()
        emit({"stage": "loading_model", "progress": 5.0, "model_id": spec["id"]})
        model = _get_whisper_model(spec["repo"], cpu_threads=cpu_threads)

        check_cancel()
        lang_arg = None if (not language or language == "auto") else language
        effective_task = task
        if spec["english_only"]:
            lang_arg = "en"
            effective_task = "transcribe"
        elif task == "auto":
            # Detect language from first chunk via Whisper info; switch to translate for non-English
            effective_task = "transcribe" if lang_arg == "en" else "translate"

        audio_array = _load_wav_float32(wav_path)
        segments_gen, info = model.transcribe(
            audio_array,
            task=effective_task,
            language=lang_arg,
            beam_size=5,
            vad_filter=True,
            vad_parameters={
                "min_silence_duration_ms": 500,
                "speech_pad_ms": 250,
            },
            condition_on_previous_text=False,
        )

        total_duration = float(getattr(info, "duration", 0.0) or 0.0)
        detected_lang = str(getattr(info, "language", "") or lang_arg or "")
        emit(
            {
                "stage": "running",
                "progress": 6.0,
                "duration": total_duration,
                "detected_language": detected_lang,
            }
        )

        collected: list[dict[str, Any]] = []
        for seg in segments_gen:
            check_cancel()
            text = (seg.text or "").strip()
            if text:
                collected.append(
                    {
                        "start": float(seg.start),
                        "end": float(seg.end),
                        "text": text,
                    }
                )
            pct = 6.0
            if total_duration > 0:
                pct = min(99.0, 6.0 + (float(seg.end) / total_duration) * 93.0)
            emit(
                {
                    "stage": "running",
                    "progress": round(pct, 1),
                    "current_time": float(seg.end),
                    "duration": total_duration,
                    "detected_language": detected_lang,
                    "latest_line": text,
                }
            )

    srt_content = segments_to_srt(collected)
    if srt_content and api_key:
        emit({"stage": "running", "progress": 98.0, "latest_line": "Polishing punctuation..."})
        srt_content, _ = polish_srt_with_groq(srt_content, api_key)
    output_path.write_text(srt_content, encoding="utf-8")
    emit({"stage": "done", "progress": 100.0, "detected_language": detected_lang})
    return {
        "output_path": str(output_path),
        "segment_count": len(collected),
        "detected_language": detected_lang,
        "duration": total_duration,
        "model_id": spec["id"],
    }


def _extract_mp3_chunk(
    video_path: Path,
    out_mp3: Path,
    start_s: float,
    chunk_s: float,
    audio_stream_index: int | None,
) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-ss",
        f"{start_s:.3f}",
        "-i",
        str(video_path),
        "-t",
        f"{chunk_s:.3f}",
    ]
    if audio_stream_index is not None:
        cmd += ["-map", f"0:{int(audio_stream_index)}"]
    else:
        cmd += ["-map", "0:a:0"]
    cmd += ["-vn", "-ac", "1", "-ar", "16000", "-b:a", "48k", str(out_mp3)]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if res.returncode != 0 or not out_mp3.exists():
        raise RuntimeError(f"FFmpeg chunk extraction failed: {(res.stderr or '').strip()[:250]}")


def _detect_audio_language_groq(
    video_path: Path,
    tmp_dir: str,
    api_key: str,
    total_duration: float,
    audio_stream_index: int | None,
    client: httpx.Client,
) -> str:
    """Sample a 25-second audio clip to detect the actual spoken language via Groq Whisper."""
    sample_start = min(300.0, max(0.0, (total_duration or 0.0) * 0.15))
    sample_path = Path(tmp_dir) / "lang_probe.mp3"
    _extract_mp3_chunk(video_path, sample_path, sample_start, 25.0, audio_stream_index)
    if not sample_path.exists() or sample_path.stat().st_size < 1024:
        return ""
    with sample_path.open("rb") as f:
        resp = client.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {api_key}"},
            data={"model": "whisper-large-v3", "response_format": "verbose_json"},
            files={"file": (sample_path.name, f, "audio/mpeg")},
        )
    resp.raise_for_status()
    return str(resp.json().get("language") or "").strip().lower()


def generate_subtitles_groq(
    video_path: Path,
    output_path: Path,
    api_key: str,
    total_duration: float,
    task: str = "auto",
    language: str = "auto",
    audio_stream_index: int | None = None,
    progress_cb: ProgressCallback | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Chunk audio into 10-min 48kbps MP3s and process with Groq Whisper Large v3 (always English output)."""
    if not api_key:
        raise RuntimeError("Groq API key is not configured. Add it in Settings.")

    chunk_s = 300.0  # 5 min (~1.8 MB per chunk at 48kbps): sweet spot between accuracy and Groq free-tier RPM limits
    overlap_s = 4.0  # Small boundary overlap so lines aren't sliced between chunks
    num_chunks = max(1, int(math.ceil((total_duration or chunk_s) / chunk_s)))

    def emit(payload: dict[str, Any]) -> None:
        if progress_cb:
            progress_cb(payload)

    def check_cancel() -> None:
        if cancel_event and cancel_event.is_set():
            raise JobCancelledError("Cancelled by user.")

    collected: list[dict[str, Any]] = []
    detected_lang = ""

    with tempfile.TemporaryDirectory(prefix="subforge_groq_") as tmp_dir, httpx.Client(timeout=180.0) as client:
        effective_task = task
        if task == "auto":
            if language and language != "auto":
                effective_task = "transcribe" if language == "en" else "translate"
                detected_lang = language
            else:
                emit({"stage": "running", "progress": 1.0, "duration": total_duration})
                try:
                    detected_lang = _detect_audio_language_groq(
                        video_path, tmp_dir, api_key, total_duration, audio_stream_index, client
                    )
                except Exception:
                    detected_lang = ""
                effective_task = "transcribe" if detected_lang in {"en", "english"} else "translate"

        endpoint = (
            "https://api.groq.com/openai/v1/audio/translations"
            if effective_task == "translate"
            else "https://api.groq.com/openai/v1/audio/transcriptions"
        )
        for idx in range(num_chunks):
            check_cancel()
            start_s = idx * chunk_s
            emit(
                {
                    "stage": "running",
                    "progress": round((idx / num_chunks) * 95.0, 1),
                    "current_time": start_s,
                    "duration": total_duration,
                    "detected_language": detected_lang,
                }
            )
            chunk_path = Path(tmp_dir) / f"chunk_{idx:03d}.mp3"
            extract_dur = chunk_s + (overlap_s if idx < num_chunks - 1 else 0.0)
            _extract_mp3_chunk(video_path, chunk_path, start_s, extract_dur, audio_stream_index)
            if chunk_path.stat().st_size < 1024:
                continue

            data: dict[str, str] = {
                "model": "whisper-large-v3",
                "response_format": "verbose_json",
            }
            if effective_task == "transcribe" and (language == "en" or detected_lang in {"en", "english"}):
                data["language"] = "en"
            elif effective_task == "transcribe" and language and language != "auto":
                data["language"] = language

            resp: httpx.Response | None = None
            for attempt in range(5):
                check_cancel()
                with chunk_path.open("rb") as f:
                    resp = client.post(
                        endpoint,
                        headers={"Authorization": f"Bearer {api_key}"},
                        data=data,
                        files={"file": (chunk_path.name, f, "audio/mpeg")},
                    )
                if resp.status_code != 429:
                    break
                retry_after = resp.headers.get("retry-after")
                try:
                    wait_s = max(2.0, min(90.0, float(retry_after))) if retry_after else float(min(60, 8 * (attempt + 1)))
                except ValueError:
                    wait_s = float(min(60, 8 * (attempt + 1)))
                emit(
                    {
                        "stage": "running",
                        "progress": round((idx / num_chunks) * 95.0, 1),
                        "current_time": start_s,
                        "duration": total_duration,
                        "detected_language": detected_lang,
                        "latest_line": f"Groq rate limit — waiting {int(wait_s)}s to continue...",
                    }
                )
                time.sleep(wait_s)
            assert resp is not None
            resp.raise_for_status()
            if idx < num_chunks - 1:
                time.sleep(0.8)
            payload = resp.json()
            if not detected_lang:
                detected_lang = str(payload.get("language") or "")

            latest_line = ""
            window_start = start_s
            window_end = start_s + chunk_s
            for seg in payload.get("segments") or []:
                text = (seg.get("text") or "").strip()
                if not text:
                    continue
                abs_start = start_s + float(seg.get("start", 0.0))
                abs_end = start_s + float(seg.get("end", 0.0))
                midpoint = (abs_start + abs_end) * 0.5
                # Keep segments whose midpoint belongs to this chunk's non-overlapping core window
                if idx > 0 and midpoint < window_start:
                    continue
                if idx < num_chunks - 1 and midpoint >= window_end:
                    continue
                collected.append(
                    {
                        "start": abs_start,
                        "end": abs_end,
                        "text": text,
                    }
                )
                latest_line = text

            emit(
                {
                    "stage": "running",
                    "progress": round(((idx + 1) / num_chunks) * 96.0, 1),
                    "current_time": min(total_duration or (start_s + chunk_s), start_s + chunk_s),
                    "duration": total_duration,
                    "detected_language": detected_lang,
                    "latest_line": latest_line,
                }
            )

    srt_content = segments_to_srt(collected)
    if srt_content and api_key:
        emit({"stage": "running", "progress": 98.0, "latest_line": "Polishing punctuation..."})
        srt_content, _ = polish_srt_with_groq(srt_content, api_key)
    output_path.write_text(srt_content, encoding="utf-8")
    emit({"stage": "done", "progress": 100.0, "detected_language": detected_lang})
    return {
        "output_path": str(output_path),
        "segment_count": len(collected),
        "detected_language": detected_lang,
        "duration": total_duration,
        "model_id": "groq-large-v3",
    }
