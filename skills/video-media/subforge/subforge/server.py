"""FastAPI backend server for SubForge."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from subforge.config import PROJECT_ROOT, load_config, public_config, save_config
from subforge.jobs import job_manager
from subforge.media import (
    VIDEO_EXTENSIONS,
    default_srt_output_path,
    extract_embedded_subtitle,
    mux_subtitle_to_mkv,
    probe_video,
    scan_directory,
)
from subforge.online import download_subtitle, search_subtitles
from subforge.polish import polish_srt_with_groq
from subforge.srt_utils import normalize_subtitle_bytes, shift_srt
from subforge.transcriber import MODEL_CATALOG

WEB_DIR = PROJECT_ROOT / "web"
SUBTITLE_EXTENSIONS = {".srt", ".vtt"}

app = FastAPI(title="SubForge", version="1.0.0")


class ConfigUpdate(BaseModel):
    watch_dir: str | None = None
    cpu_threads: int | None = None
    default_en_model: str | None = None
    default_translate_model: str | None = None
    subdl_api_key: str | None = None
    opensubtitles_api_key: str | None = None
    groq_api_key: str | None = None


class ExtractRequest(BaseModel):
    video_path: str
    stream_index: int


class OnlineSearchRequest(BaseModel):
    video_path: str | None = None
    query: str
    year: int | None = None


class OnlineDownloadRequest(BaseModel):
    video_path: str
    result: dict[str, Any]


class GenerateRequest(BaseModel):
    video_path: str
    model_id: str = "distil-small.en"
    task: str = Field(default="auto", pattern="^(auto|transcribe|translate)$")
    language: str = "auto"
    audio_stream_index: int | None = None


class SubtitleSaveRequest(BaseModel):
    srt_path: str
    content: str


class SubtitleShiftRequest(BaseModel):
    srt_path: str
    offset_seconds: float


class SubtitlePolishRequest(BaseModel):
    srt_path: str


class MuxRequest(BaseModel):
    video_path: str
    srt_path: str


def _validate_video_path(raw: str) -> Path:
    path = Path(raw).resolve()
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail=f"Video file not found: {raw}")
    if path.suffix.lower() not in VIDEO_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Unsupported video file extension.")
    return path


def _validate_srt_path(raw: str, must_exist: bool = True) -> Path:
    path = Path(raw).resolve()
    if path.suffix.lower() not in SUBTITLE_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only .srt or .vtt subtitle files are allowed.")
    if must_exist and (not path.exists() or not path.is_file()):
        raise HTTPException(status_code=404, detail=f"Subtitle file not found: {raw}")
    return path


@app.get("/api/config")
def api_get_config() -> dict[str, Any]:
    return public_config()


@app.post("/api/config")
def api_save_config(body: ConfigUpdate) -> dict[str, Any]:
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    updated = save_config(updates)
    return public_config(updated)


@app.get("/api/models")
def api_get_models() -> dict[str, Any]:
    cfg = load_config()
    has_groq = bool(cfg.get("groq_api_key"))
    models = []
    for m in MODEL_CATALOG:
        entry = dict(m)
        entry["available"] = True if m["provider"] == "local" else has_groq
        models.append(entry)
    return {
        "models": models,
        "default_en_model": cfg.get("default_en_model", "distil-small.en"),
        "default_translate_model": cfg.get("default_translate_model", "medium"),
        "has_groq_key": has_groq,
    }


@app.get("/api/scan")
def api_scan(folder: str | None = Query(default=None)) -> dict[str, Any]:
    cfg = load_config()
    target_str = (folder or cfg.get("watch_dir") or "").strip()
    target = Path(target_str)
    if not target.exists() or not target.is_dir():
        raise HTTPException(status_code=404, detail=f"Folder not found: {target_str}")
    items = scan_directory(target)
    counts = {
        "total": len(items),
        "missing": sum(1 for x in items if x["status"] == "missing"),
        "embedded_image": sum(1 for x in items if x["status"] == "embedded_image"),
        "embedded_text": sum(1 for x in items if x["status"] == "embedded_text"),
        "ready": sum(1 for x in items if x["status"] == "ready"),
    }
    return {
        "folder": str(target),
        "counts": counts,
        "videos": items,
    }


@app.post("/api/extract")
def api_extract(body: ExtractRequest) -> dict[str, Any]:
    video_path = _validate_video_path(body.video_path)
    out_path = default_srt_output_path(video_path)
    try:
        extract_embedded_subtitle(video_path, body.stream_index, out_path)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return {
        "ok": True,
        "output_path": str(out_path),
        "video": probe_video(video_path),
    }


@app.post("/api/online/search")
def api_online_search(body: OnlineSearchRequest) -> dict[str, Any]:
    cfg = load_config()
    vpath = Path(body.video_path) if body.video_path else None
    if vpath is not None and not vpath.exists():
        vpath = None
    return search_subtitles(vpath, body.query.strip(), body.year, cfg)


@app.post("/api/online/download")
def api_online_download(body: OnlineDownloadRequest) -> dict[str, Any]:
    video_path = _validate_video_path(body.video_path)
    out_path = default_srt_output_path(video_path)
    cfg = load_config()
    try:
        download_subtitle(body.result, out_path, cfg)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return {
        "ok": True,
        "output_path": str(out_path),
        "video": probe_video(video_path),
    }


@app.post("/api/jobs/generate")
def api_generate(body: GenerateRequest) -> dict[str, Any]:
    video_path = _validate_video_path(body.video_path)
    cfg = load_config()
    if body.model_id == "groq-large-v3" and not cfg.get("groq_api_key"):
        raise HTTPException(status_code=400, detail="Add your free Groq API key in Settings to use Groq Cloud.")
    job = job_manager.create_generate_job(
        video_path=video_path,
        model_id=body.model_id,
        task=body.task,
        language=body.language,
        audio_stream_index=body.audio_stream_index,
    )
    return job.to_dict()


@app.get("/api/jobs")
def api_list_jobs() -> dict[str, Any]:
    return {"jobs": job_manager.list_jobs()}


@app.get("/api/jobs/{job_id}")
def api_get_job(job_id: str) -> dict[str, Any]:
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


@app.post("/api/jobs/{job_id}/cancel")
def api_cancel_job(job_id: str) -> dict[str, Any]:
    ok = job_manager.cancel_job(job_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Job not found.")
    return {"ok": True, "job": job_manager.get_job(job_id)}


@app.get("/api/subtitle")
def api_get_subtitle(path: str = Query(...)) -> dict[str, Any]:
    srt_path = _validate_srt_path(path, must_exist=True)
    content = normalize_subtitle_bytes(srt_path.read_bytes())
    return {"path": str(srt_path), "name": srt_path.name, "content": content}


@app.post("/api/subtitle/save")
def api_save_subtitle(body: SubtitleSaveRequest) -> dict[str, Any]:
    srt_path = _validate_srt_path(body.srt_path, must_exist=False)
    if not srt_path.parent.exists():
        raise HTTPException(status_code=404, detail="Parent directory does not exist.")
    normalized = body.content.replace("\r\n", "\n").replace("\r", "\n").strip() + "\n"
    srt_path.write_text(normalized, encoding="utf-8")
    return {"ok": True, "path": str(srt_path)}


@app.post("/api/subtitle/shift")
def api_shift_subtitle(body: SubtitleShiftRequest) -> dict[str, Any]:
    srt_path = _validate_srt_path(body.srt_path, must_exist=True)
    raw = normalize_subtitle_bytes(srt_path.read_bytes())
    shifted = shift_srt(raw, body.offset_seconds)
    srt_path.write_text(shifted, encoding="utf-8")
    return {"ok": True, "path": str(srt_path), "content": shifted}


@app.post("/api/subtitle/polish")
def api_polish_subtitle(body: SubtitlePolishRequest) -> dict[str, Any]:
    cfg = load_config()
    api_key = (cfg.get("groq_api_key") or "").strip()
    if not api_key:
        raise HTTPException(status_code=400, detail="Add your free Groq API key in Settings to polish punctuation.")
    srt_path = _validate_srt_path(body.srt_path, must_exist=True)
    raw = normalize_subtitle_bytes(srt_path.read_bytes())
    polished, updated = polish_srt_with_groq(raw, api_key)
    srt_path.write_text(polished, encoding="utf-8")
    return {"ok": True, "path": str(srt_path), "updated_cues": updated, "content": polished}


@app.post("/api/mux")
def api_mux(body: MuxRequest) -> dict[str, Any]:
    video_path = _validate_video_path(body.video_path)
    srt_path = _validate_srt_path(body.srt_path, must_exist=True)
    out_mkv = video_path.with_name(f"{video_path.stem}.subbed.mkv")
    try:
        mux_subtitle_to_mkv(video_path, srt_path, out_mkv)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return {"ok": True, "output_path": str(out_mkv)}


if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/")
def serve_index() -> FileResponse:
    index_file = WEB_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Web UI index.html not found.")
    return FileResponse(index_file)
