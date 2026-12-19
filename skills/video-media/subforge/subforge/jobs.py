"""Thread-safe background job manager for SubForge AI transcription/translation."""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from subforge.config import load_config
from subforge.media import default_srt_output_path, probe_video
from subforge.transcriber import (
    JobCancelledError,
    generate_subtitles_groq,
    generate_subtitles_local,
    resolve_model_spec,
)


@dataclass
class Job:
    id: str
    video_path: str
    video_name: str
    output_path: str
    kind: str
    model_id: str
    task: str
    language: str
    audio_stream_index: int | None
    status: str = "queued"
    progress: float = 0.0
    current_time: float = 0.0
    duration: float = 0.0
    eta_seconds: float | None = None
    detected_language: str = ""
    preview_lines: list[str] = field(default_factory=list)
    error: str | None = None
    segment_count: int = 0
    created_at: float = field(default_factory=time.time)
    started_at: float | None = None
    finished_at: float | None = None
    cancel_event: threading.Event = field(default_factory=threading.Event, repr=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "video_path": self.video_path,
            "video_name": self.video_name,
            "output_path": self.output_path,
            "kind": self.kind,
            "model_id": self.model_id,
            "task": self.task,
            "language": self.language,
            "status": self.status,
            "progress": self.progress,
            "current_time": round(self.current_time, 1),
            "duration": round(self.duration, 1),
            "eta_seconds": round(self.eta_seconds, 0) if self.eta_seconds is not None else None,
            "detected_language": self.detected_language,
            "preview_lines": list(self.preview_lines),
            "error": self.error,
            "segment_count": self.segment_count,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
        }


class JobManager:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        # Serialize local CPU Whisper jobs so two jobs never thrash the 4 cores simultaneously
        self._cpu_lock = threading.Lock()

    def create_generate_job(
        self,
        video_path: Path,
        model_id: str,
        task: str = "transcribe",
        language: str = "auto",
        audio_stream_index: int | None = None,
    ) -> Job:
        video_path = Path(video_path)
        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")
        spec = resolve_model_spec(model_id, task)
        kind = "ai_groq" if spec["provider"] == "groq" else "ai_local"
        output_path = default_srt_output_path(video_path)
        job_id = uuid.uuid4().hex[:10]
        job = Job(
            id=job_id,
            video_path=str(video_path),
            video_name=video_path.name,
            output_path=str(output_path),
            kind=kind,
            model_id=spec["id"],
            task=task,
            language=language,
            audio_stream_index=audio_stream_index,
        )
        with self._lock:
            self._jobs[job_id] = job

        thread = threading.Thread(target=self._run_job, args=(job,), daemon=True)
        thread.start()
        return job

    def _run_job(self, job: Job) -> None:
        cfg = load_config()
        video_path = Path(job.video_path)
        output_path = Path(job.output_path)

        # Acquire CPU lock for local jobs so cores aren't oversubscribed
        lock_ctx = self._cpu_lock if job.kind == "ai_local" else _NoopLock()
        with lock_ctx:
            if job.cancel_event.is_set():
                with self._lock:
                    job.status = "cancelled"
                    job.finished_at = time.time()
                return

            run_started = time.time()
            with self._lock:
                job.started_at = run_started
                job.status = "extracting_audio" if job.kind == "ai_local" else "running"

            def on_progress(payload: dict[str, Any]) -> None:
                with self._lock:
                    stage = payload.get("stage")
                    if stage in {"extracting_audio", "loading_model", "running", "done"}:
                        job.status = stage
                    if "progress" in payload:
                        job.progress = float(payload["progress"])
                    if "current_time" in payload:
                        job.current_time = float(payload["current_time"])
                    if "duration" in payload and payload["duration"]:
                        job.duration = float(payload["duration"])
                    if "detected_language" in payload and payload["detected_language"]:
                        job.detected_language = str(payload["detected_language"])
                    latest = payload.get("latest_line")
                    if latest:
                        job.preview_lines.append(latest)
                        if len(job.preview_lines) > 6:
                            job.preview_lines = job.preview_lines[-6:]
                    # Estimate ETA once we have real transcription progress
                    if job.status == "running" and job.current_time > 2.0 and job.duration > job.current_time:
                        elapsed = max(0.5, time.time() - run_started)
                        rate = job.current_time / elapsed
                        if rate > 0.01:
                            job.eta_seconds = (job.duration - job.current_time) / rate

            try:
                if job.kind == "ai_groq":
                    info = probe_video(video_path)
                    res = generate_subtitles_groq(
                        video_path=video_path,
                        output_path=output_path,
                        api_key=cfg.get("groq_api_key", ""),
                        total_duration=info.get("duration") or 0.0,
                        task=job.task,
                        language=job.language,
                        audio_stream_index=job.audio_stream_index,
                        progress_cb=on_progress,
                        cancel_event=job.cancel_event,
                    )
                else:
                    res = generate_subtitles_local(
                        video_path=video_path,
                        output_path=output_path,
                        model_id=job.model_id,
                        task=job.task,
                        language=job.language,
                        audio_stream_index=job.audio_stream_index,
                        cpu_threads=int(cfg.get("cpu_threads", 4)),
                        progress_cb=on_progress,
                        cancel_event=job.cancel_event,
                    )
                with self._lock:
                    job.status = "done"
                    job.progress = 100.0
                    job.eta_seconds = 0.0
                    job.segment_count = int(res.get("segment_count", 0))
                    job.detected_language = str(res.get("detected_language") or job.detected_language)
                    job.finished_at = time.time()
            except JobCancelledError:
                with self._lock:
                    job.status = "cancelled"
                    job.eta_seconds = None
                    job.finished_at = time.time()
            except Exception as exc:
                with self._lock:
                    job.status = "error"
                    job.error = str(exc)
                    job.eta_seconds = None
                    job.finished_at = time.time()

    def list_jobs(self) -> list[dict[str, Any]]:
        with self._lock:
            jobs = sorted(self._jobs.values(), key=lambda j: j.created_at, reverse=True)
            return [j.to_dict() for j in jobs[:25]]

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return job.to_dict() if job else None

    def cancel_job(self, job_id: str) -> bool:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return False
            job.cancel_event.set()
            if job.status == "queued":
                job.status = "cancelled"
                job.finished_at = time.time()
            return True


class _NoopLock:
    def __enter__(self) -> None:
        return None

    def __exit__(self, *args: Any) -> None:
        return None


job_manager = JobManager()
