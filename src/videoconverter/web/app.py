from __future__ import annotations

import argparse
import asyncio
import json
import logging
import math
import os
import platform
import shutil
import string
import subprocess
import tempfile
import time
import uuid
import webbrowser
from dataclasses import replace
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .. import __version__
from ..core import (
    VIDEO_EXTENSIONS,
    EncodeSettings,
    build_ffmpeg_command,
    build_two_pass_commands,
    estimate_output_size_range,
    find_binary,
    output_path_for,
    probe_duration,
    probe_encoder_pixel_formats,
    probe_video_frame_rate,
    probe_video_pixel_format,
    select_pixel_format,
    target_video_bitrate,
)
from ..quality import analyze_quality, measure_output_ssim


def _user_data_directory(kind: str) -> Path:
    if os.name == "nt":
        base = Path(os.environ.get(
            "LOCALAPPDATA" if kind == "cache" else "APPDATA",
            Path.home() / "AppData" / ("Local" if kind == "cache" else "Roaming"),
        ))
        return base / "VideoConverter" / ("Cache" if kind == "cache" else "State")
    if platform.system() == "Darwin":
        base = Path.home() / "Library" / ("Caches" if kind == "cache" else "Application Support")
        return base / "VideoConverter"
    variable = "XDG_CACHE_HOME" if kind == "cache" else "XDG_STATE_HOME"
    default = Path.home() / (".cache" if kind == "cache" else ".local/state")
    return Path(os.environ.get(variable, default)).expanduser() / "video-converter"


logger = logging.getLogger("videoconverter.web")
LOG_DIR = Path(os.environ.get(
    "VIDEO_CONVERTER_LOG_DIR",
    _user_data_directory("state") / "logs",
)).expanduser()
LOG_DIR.mkdir(parents=True, exist_ok=True)
if not logger.handlers:
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler = RotatingFileHandler(
        LOG_DIR / "application.log",
        maxBytes=2 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
STATIC_DIR = Path(__file__).parent / "static"
JOB_ROOT = Path(os.environ.get(
    "VIDEO_CONVERTER_WEB_JOB_DIR",
    _user_data_directory("cache") / "web-jobs",
)).expanduser()
MAX_UPLOAD_BYTES = int(os.environ.get("VIDEO_CONVERTER_MAX_UPLOAD_BYTES", str(50 * 1024**3)))
MAX_TOTAL_UPLOAD_BYTES = int(os.environ.get("VIDEO_CONVERTER_MAX_TOTAL_UPLOAD_BYTES", str(100 * 1024**3)))
MAX_FILES_PER_JOB = 100
JOBS: dict[str, dict] = {}
TASKS: dict[str, asyncio.Task] = {}
PROCESSES: dict[str, asyncio.subprocess.Process] = {}
MAX_STORED_JOBS = 30
TRIM_PREVIEW_ROOT = JOB_ROOT / "trim-previews"
TRIM_PREVIEWS: dict[str, dict] = {}
MAX_TRIM_PREVIEW_BYTES = int(os.environ.get(
    "VIDEO_CONVERTER_MAX_TRIM_PREVIEW_BYTES",
    str(min(MAX_UPLOAD_BYTES, 5 * 1024**3)),
))
MAX_ACTIVE_TRIM_PREVIEWS = 3
TRIM_PREVIEW_TTL_SECONDS = 30 * 60
TRIM_PREVIEW_TIMEOUT_SECONDS = 180

app = FastAPI(
    title="VideoConverter Local Web",
    version=__version__,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def is_containerized() -> bool:
    return os.environ.get("VIDEO_CONVERTER_DOCKER", "").lower() in {"1", "true", "yes"}


def allowed_roots() -> list[Path]:
    candidates = [Path.home()]
    configured_roots = os.environ.get("VIDEO_CONVERTER_ALLOWED_ROOTS", "")
    candidates.extend(Path(value).expanduser() for value in configured_roots.split(os.pathsep) if value.strip())
    if os.name == "nt":
        import string
        candidates.extend(Path(letter + ":\\") for letter in string.ascii_uppercase)
    elif platform.system() == "Darwin":
        candidates.append(Path("/Volumes"))
    else:
        candidates.extend([
            Path("/media"),
            Path("/mnt"),
            Path("/run/media") / (os.environ.get("USER") or Path.home().name),
        ])
    roots: list[Path] = []
    for candidate in candidates:
        try:
            resolved = candidate.resolve(strict=True)
        except OSError:
            continue
        if resolved.is_dir() and resolved not in roots:
            roots.append(resolved)
    return roots


def output_roots() -> list[Path]:
    """Return browse roots; native mode checks write permission on the final folder."""
    if is_containerized():
        configured = os.environ.get("VIDEO_CONVERTER_OUTPUT_ROOTS", "/output")
        candidates = [
            Path(value).expanduser()
            for value in configured.split(os.pathsep)
            if value.strip()
        ]
    elif os.name == "nt":
        candidates = [Path(letter + ":\\") for letter in string.ascii_uppercase]
    else:
        # Native local mode may browse the complete filesystem. Selection and
        # conversion still require write+execute permission on the final folder.
        candidates = [Path("/")]

    roots: list[Path] = []
    for candidate in candidates:
        try:
            resolved = candidate.resolve(strict=True)
        except OSError:
            continue
        if not resolved.is_dir() or resolved in roots:
            continue
        if is_containerized() and not os.access(resolved, os.W_OK | os.X_OK):
            continue
        roots.append(resolved)
    return roots


def path_is_allowed(path: Path, roots: list[Path] | None = None) -> bool:
    for root in roots if roots is not None else allowed_roots():
        try:
            path.relative_to(root)
            return True
        except ValueError:
            continue
    return False


def validate_output_directory(raw_path: str) -> Path:
    if not raw_path.strip():
        raise ValueError("Choose an output folder.")
    try:
        path = Path(raw_path).expanduser().resolve(strict=True)
    except OSError as exc:
        raise ValueError(f"Output folder does not exist: {raw_path}") from exc
    if not path.is_dir():
        raise ValueError("The output path must be a directory.")
    roots = output_roots()
    if not path_is_allowed(path, roots):
        if is_containerized():
            raise ValueError("Choose a writable folder inside a mounted Docker output directory (normally /output).")
        raise ValueError("Choose a folder inside your home directory or a mounted media/data volume.")
    if not os.access(path, os.W_OK | os.X_OK):
        raise ValueError("The selected output folder is not writable by VideoConverter.")
    return path


def public_job(job: dict) -> dict:
    result = {
        key: value
        for key, value in job.items()
        if key not in {"work_dir", "output_dir", "cancel_requested"}
    }
    result["files"] = [
        {key: value for key, value in item.items() if key != "source"}
        for item in job["files"]
    ]
    if job.get("started_at"):
        elapsed = time.monotonic() - job["started_at"]
        result["elapsed_seconds"] = round(elapsed, 1)
        if job.get("progress", 0) >= 5 and job.get("progress", 0) < 100:
            result["eta_seconds"] = round(elapsed * (100 - job["progress"]) / job["progress"], 1)
        else:
            result["eta_seconds"] = None
    return result


@app.middleware("http")
async def local_only_guard(request: Request, call_next):
    started = time.perf_counter()
    request_id = uuid.uuid4().hex[:12]
    hostname = (request.url.hostname or "").lower()
    response = None

    if hostname not in {"127.0.0.1", "localhost", "::1"}:
        response = FileResponse(STATIC_DIR / "error.html", status_code=403)
    elif request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")
        if origin:
            try:
                parsed = urlsplit(origin)
                origin_host = (parsed.hostname or "").lower()
                origin_port = parsed.port or (443 if parsed.scheme == "https" else 80)
                request_port = request.url.port or (443 if request.url.scheme == "https" else 80)
            except ValueError:
                response = FileResponse(STATIC_DIR / "error.html", status_code=403)
            else:
                if origin_host not in {"127.0.0.1", "localhost", "::1"} or origin_port != request_port:
                    response = FileResponse(STATIC_DIR / "error.html", status_code=403)
        if response is None and request.headers.get("sec-fetch-site") == "cross-site":
            response = FileResponse(STATIC_DIR / "error.html", status_code=403)

    if response is None:
        try:
            response = await call_next(request)
        except Exception:
            logger.exception(
                "Unhandled request exception request_id=%s method=%s path=%s",
                request_id,
                request.method,
                request.url.path,
            )
            raise

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; media-src 'self' blob:; connect-src 'self'; "
        "frame-ancestors 'none'; base-uri 'none'"
    )
    response.headers["X-Request-ID"] = request_id

    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    if response.status_code >= 500:
        logger.error(
            "HTTP %s %s status=%d duration_ms=%s request_id=%s",
            request.method, request.url.path, response.status_code, elapsed_ms, request_id,
        )
    elif response.status_code >= 400:
        logger.warning(
            "HTTP %s %s status=%d duration_ms=%s request_id=%s",
            request.method, request.url.path, response.status_code, elapsed_ms, request_id,
        )
    elif request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        logger.info(
            "HTTP %s %s status=%d duration_ms=%s request_id=%s",
            request.method, request.url.path, response.status_code, elapsed_ms, request_id,
        )
    return response

@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health():
    containerized = os.environ.get("VIDEO_CONVERTER_DOCKER", "").lower() in {"1", "true", "yes"}
    available = {}
    for executable in ("ffmpeg", "ffprobe"):
        try:
            find_binary(executable)
            available[executable + "_available"] = True
        except RuntimeError:
            available[executable + "_available"] = False
    encoder_support = {
        "h264_available": False, "h265_available": False,
        "vp9_available": False, "av1_available": False,
    }
    if available.get("ffmpeg_available"):
        try:
            encoders = await asyncio.to_thread(
                subprocess.run,
                [find_binary("ffmpeg"), "-hide_banner", "-encoders"],
                capture_output=True, text=True, timeout=15, check=True,
            )
            encoders = encoders.stdout
            encoder_support["h264_available"] = "libx264" in encoders
            encoder_support["av1_available"] = "libsvtav1" in encoders
            encoder_support["h265_available"] = "libx265" in encoders
            encoder_support["vp9_available"] = "libvpx-vp9" in encoders
        except (OSError, subprocess.SubprocessError):
            logger.warning("Could not detect optional FFmpeg encoder capabilities.")
    return {
        "status": "ok",
        "version": __version__,
        "local_only": True,
        "containerized": containerized,
        **available,
        **encoder_support,
    }


def _remove_trim_preview(preview_id: str) -> None:
    entry = TRIM_PREVIEWS.pop(preview_id, None)
    if entry:
        shutil.rmtree(entry["directory"], ignore_errors=True)


def _expire_trim_previews() -> None:
    now = time.monotonic()
    expired = [
        preview_id for preview_id, entry in TRIM_PREVIEWS.items()
        if now - entry["created_at"] > TRIM_PREVIEW_TTL_SECONDS
    ]
    for preview_id in expired:
        _remove_trim_preview(preview_id)


@app.post("/api/trim-preview")
async def create_trim_preview(file: Annotated[UploadFile, File()]):
    original_name = Path((file.filename or "video").replace(chr(92), "/")).name
    suffix = Path(original_name).suffix.lower()
    if suffix not in VIDEO_EXTENSIONS:
        await file.close()
        raise HTTPException(400, "Unsupported video file type.")

    _expire_trim_previews()
    while len(TRIM_PREVIEWS) >= MAX_ACTIVE_TRIM_PREVIEWS:
        oldest = min(TRIM_PREVIEWS, key=lambda key: TRIM_PREVIEWS[key]["created_at"])
        _remove_trim_preview(oldest)

    preview_id = uuid.uuid4().hex
    directory = TRIM_PREVIEW_ROOT / preview_id
    source = directory / ("source" + suffix)
    preview = directory / "preview.webm"
    size = 0
    directory.mkdir(parents=True, exist_ok=False)
    try:
        with source.open("wb") as output:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_TRIM_PREVIEW_BYTES:
                    raise HTTPException(
                        413,
                        f"Preview upload exceeds the {MAX_TRIM_PREVIEW_BYTES // 1024**3} GB preview limit.",
                    )
                output.write(chunk)
        if size == 0:
            raise HTTPException(400, "The selected video is empty.")

        ffprobe = find_binary("ffprobe")
        probe = await asyncio.to_thread(
            subprocess.run,
            [
                ffprobe, "-v", "error", "-show_entries", "format=duration",
                "-of", "json", str(source),
            ],
            capture_output=True, text=True, timeout=30, check=True,
        )
        duration = float(json.loads(probe.stdout)["format"]["duration"])
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("The video duration is unavailable.")

        ffmpeg = find_binary("ffmpeg")
        await asyncio.to_thread(
            subprocess.run,
            [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                "-i", str(source), "-map", "0:v:0", "-map", "0:a:0?",
                "-vf", "scale='min(960,iw)':-2:force_original_aspect_ratio=decrease",
                "-c:v", "libvpx", "-deadline", "realtime", "-cpu-used", "8",
                "-crf", "35", "-b:v", "0", "-g", "30", "-pix_fmt", "yuv420p",
                "-c:a", "libopus", "-b:a", "64k", "-f", "webm", str(preview),
            ],
            capture_output=True, text=True, timeout=TRIM_PREVIEW_TIMEOUT_SECONDS, check=True,
        )
        if not preview.is_file() or preview.stat().st_size == 0:
            raise RuntimeError("FFmpeg did not create a preview.")
        source.unlink(missing_ok=True)
        TRIM_PREVIEWS[preview_id] = {
            "directory": directory,
            "preview": preview,
            "duration": duration,
            "created_at": time.monotonic(),
        }
        logger.info(
            "Created trim preview id=%s source=%s source_bytes=%d duration=%.3fs preview_bytes=%d",
            preview_id, original_name, size, duration, preview.stat().st_size,
        )
        return {
            "id": preview_id,
            "duration": duration,
            "preview_url": f"/api/trim-preview/{preview_id}",
        }
    except HTTPException:
        shutil.rmtree(directory, ignore_errors=True)
        raise
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, ValueError, KeyError, json.JSONDecodeError) as exc:
        diagnostic = getattr(exc, "stderr", None) or getattr(exc, "stdout", None) or str(exc)
        logger.warning(
            "Could not prepare trim preview source=%s diagnostics=%s",
            original_name, str(diagnostic)[-2000:],
        )
        shutil.rmtree(directory, ignore_errors=True)
        raise HTTPException(
            422,
            "This video could not be prepared for preview. Check that it is a valid video and try again.",
        ) from None
    except Exception:
        shutil.rmtree(directory, ignore_errors=True)
        logger.exception("Unexpected trim preview failure source=%s", original_name)
        raise HTTPException(500, "The video preview could not be created.") from None
    finally:
        await file.close()


@app.get("/api/trim-preview/{preview_id}")
async def get_trim_preview(preview_id: str):
    entry = TRIM_PREVIEWS.get(preview_id)
    if not entry or not entry["preview"].is_file():
        raise HTTPException(404, "Video preview has expired. Open Trim again.")
    if time.monotonic() - entry["created_at"] > TRIM_PREVIEW_TTL_SECONDS:
        _remove_trim_preview(preview_id)
        raise HTTPException(404, "Video preview has expired. Open Trim again.")
    return FileResponse(
        entry["preview"],
        media_type="video/webm",
        headers={"Cache-Control": "no-store"},
    )


@app.delete("/api/trim-preview/{preview_id}")
async def delete_trim_preview(preview_id: str):
    _remove_trim_preview(preview_id)
    return {"status": "deleted"}


def _log_files() -> list[Path]:
    rotated = [
        path for path in LOG_DIR.glob("application.log.*")
        if path.is_file()
    ]
    rotated.sort(
        key=lambda path: int(path.name.rsplit(".", 1)[-1])
        if path.name.rsplit(".", 1)[-1].isdigit() else 0,
        reverse=True,
    )
    active = LOG_DIR / "application.log"
    return rotated + ([active] if active.is_file() else [])


def _read_all_log_lines() -> list[str]:
    lines: list[str] = []
    for path in _log_files():
        try:
            lines.extend(path.read_text(encoding="utf-8", errors="replace").splitlines())
        except OSError:
            logger.exception("Could not read log file %s", path.name)
    return lines


@app.get("/api/logs")
async def read_logs():
    return {"lines": _read_all_log_lines()[-500:]}


@app.get("/api/logs/download")
async def download_logs():
    lines = _read_all_log_lines()
    if not lines:
        raise HTTPException(404, "No application log is available yet.")
    return PlainTextResponse(
        "\n".join(lines) + "\n",
        headers={"Content-Disposition": 'attachment; filename="video-converter-logs.txt"'},
    )


class ClientLogPayload(BaseModel):
    level: str = "error"
    message: str = Field(min_length=1, max_length=1000)
    stack: str | None = Field(default=None, max_length=2500)
    source: str | None = Field(default=None, max_length=300)


@app.post("/api/logs/client")
async def record_client_log(payload: ClientLogPayload):
    level = payload.level.lower()
    if level not in {"warning", "error"}:
        raise HTTPException(400, "Client log level must be warning or error.")
    message = " ".join(payload.message.replace("\r", " ").replace("\n", " ").split())[:1000]
    stack = " | ".join(payload.stack.replace("\r", " ").splitlines())[:2500] if payload.stack else ""
    source = " ".join((payload.source or "browser").replace("\r", " ").replace("\n", " ").split())[:300]
    log_method = logger.warning if level == "warning" else logger.error
    log_method("Browser %s source=%s message=%s stack=%s", level, source, message, stack)
    return {"status": "recorded"}


@app.get("/api/directories")
async def browse_directories(path: str | None = None):
    roots = output_roots()
    if not roots:
        logger.error("No writable output roots are available.")
        raise HTTPException(500, "No writable output folders are available. Check the Docker output mount permissions.")
    if path is None or not path.strip():
        preferred = Path.home().resolve()
        current = preferred if path_is_allowed(preferred, roots) else roots[0]
    else:
        try:
            current = Path(path).expanduser().resolve(strict=True)
        except OSError:
            raise HTTPException(400, "Directory does not exist.") from None
    if not current.is_dir() or not path_is_allowed(current, roots):
        raise HTTPException(403, "Choose a directory inside one of the writable output locations.")

    directories = []
    try:
        for entry in current.iterdir():
            try:
                if entry.is_dir() and not entry.is_symlink():
                    resolved = entry.resolve(strict=True)
                    if (
                        path_is_allowed(resolved, roots)
                        and os.access(resolved, os.R_OK | os.X_OK)
                    ):
                        directories.append({
                            "name": entry.name,
                            "path": str(resolved),
                            "writable": os.access(resolved, os.W_OK | os.X_OK),
                        })
            except OSError:
                continue
    except PermissionError:
        raise HTTPException(403, "Permission denied while reading this directory.") from None

    directories.sort(key=lambda item: item["name"].casefold())
    parent = current.parent if current.parent != current and path_is_allowed(current.parent, roots) else None
    return {
        "current": str(current),
        "parent": str(parent) if parent else None,
        "roots": [{"name": root.name or str(root), "path": str(root)} for root in roots],
        "directories": directories,
        "writable": os.access(current, os.W_OK | os.X_OK),
    }

@app.post("/api/jobs")
async def create_job(
    files: Annotated[list[UploadFile], File()],
    output_dir: Annotated[str, Form()],
    output_names: Annotated[str, Form()] = "[]",
    codec: Annotated[str, Form()] = "h264",
    quality: Annotated[int, Form()] = 23,
    preset: Annotated[str, Form()] = "medium",
    container: Annotated[str, Form()] = "mp4",
    trim_start: Annotated[float, Form()] = 0,
    trim_end: Annotated[float | None, Form()] = None,
    trim_ranges: Annotated[str | None, Form()] = None,
    mode: Annotated[str, Form()] = "quality",
    target_size_mb: Annotated[float | None, Form()] = None,
    quality_threshold: Annotated[float, Form()] = 0.995,
):
    if not files:
        raise HTTPException(400, "Add at least one video.")
    if len(files) > MAX_FILES_PER_JOB:
        raise HTTPException(413, f"A single queue can contain at most {MAX_FILES_PER_JOB} videos.")
    try:
        destination = validate_output_directory(output_dir)
        settings = EncodeSettings(
            codec=codec, quality=quality, preset=preset, container=container,
            trim_start=trim_start, trim_end=trim_end,
        )
        if mode not in {"smart", "quality", "target"}:
            raise ValueError("Choose smart quality, manual quality or target-size mode.")
        if not math.isfinite(quality_threshold) or not 0.95 <= quality_threshold <= 0.999:
            raise ValueError("Quality threshold must be between 0.950 and 0.999 SSIM.")
        if mode == "target" and codec == "av1":
            raise ValueError("AV1 is currently available in smart and manual quality modes, not target-size mode.")
        if mode == "target" and (target_size_mb is None or target_size_mb <= 0):
            raise ValueError("Enter a positive target output size in MB.")
        build_ffmpeg_command("ffmpeg", Path("input.mp4"), Path("output." + container), settings)
        names = json.loads(output_names)
        if not isinstance(names, list) or len(names) != len(files):
            raise ValueError("The output filename list does not match the uploaded videos.")
        if any(not isinstance(name, str) for name in names):
            raise ValueError("Output filenames must be text.")

        if trim_ranges:
            parsed_ranges = json.loads(trim_ranges)
            if not isinstance(parsed_ranges, list) or len(parsed_ranges) != len(files):
                raise ValueError("The trim selection list does not match the uploaded videos.")
            normalized_ranges = []
            for selection in parsed_ranges:
                if not isinstance(selection, dict):
                    raise TypeError("Each trim selection must contain start and end values.")
                try:
                    start_value = float(selection.get("start", 0))
                    end_raw = selection.get("end")
                    end_value = None if end_raw in (None, "") else float(end_raw)
                except (TypeError, ValueError) as exc:
                    raise ValueError("Trim start and end must be numeric seconds.") from exc
                if not math.isfinite(start_value) or start_value < 0:
                    raise ValueError("Trim start must be a finite non-negative time.")
                if end_value is not None and (
                    not math.isfinite(end_value) or end_value <= start_value
                ):
                    raise ValueError("Trim end must be later than trim start.")
                normalized_ranges.append({"start": start_value, "end": end_value})
        else:
            normalized_ranges = [
                {"start": trim_start, "end": trim_end} for _ in files
            ]
    except (ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(400, str(exc)) from exc

    terminal_states = {"completed", "completed_with_errors", "failed", "cancelled"}
    if len(JOBS) >= MAX_STORED_JOBS:
        finished = sorted(
            (job for job in JOBS.values() if job["status"] in terminal_states),
            key=lambda job: job["created_at"],
        )
        while len(JOBS) >= MAX_STORED_JOBS and finished:
            JOBS.pop(finished.pop(0)["id"], None)
        if len(JOBS) >= MAX_STORED_JOBS:
            raise HTTPException(429, "Too many active conversion jobs. Wait for a job to finish.")
    job_id = uuid.uuid4().hex
    JOB_ROOT.mkdir(parents=True, exist_ok=True)
    work_dir = Path(tempfile.mkdtemp(prefix=f"{job_id}-", dir=JOB_ROOT))
    uploaded_items = []
    total_bytes = 0
    try:
        for index, upload in enumerate(files):
            original_name = Path((upload.filename or "video").replace("\\", "/")).name
            suffix = Path(original_name).suffix.lower()
            if suffix not in VIDEO_EXTENSIONS:
                raise HTTPException(400, f"Unsupported video extension: {original_name}")
            safe_name = f"input_{index:04d}{suffix}"
            target = work_dir / safe_name
            size = 0
            with target.open("wb") as output:
                while chunk := await upload.read(1024 * 1024):
                    size += len(chunk)
                    total_bytes += len(chunk)
                    if total_bytes > MAX_TOTAL_UPLOAD_BYTES:
                        raise HTTPException(413, "The total upload exceeds the queue size limit.")
                    if size > MAX_UPLOAD_BYTES:
                        raise HTTPException(413, f"{original_name} exceeds the upload size limit.")
                    output.write(chunk)
            if size == 0:
                raise HTTPException(400, f"{original_name} is empty.")
            uploaded_items.append({
                "source": str(target),
                "input_name": original_name,
                "input_size": size,
                "output_name": names[index],
                "trim_start": normalized_ranges[index]["start"],
                "trim_end": normalized_ranges[index]["end"],
                "status": "queued",
                "progress": 0,
                "output_name_final": None,
                "output_size": None,
                "saved_percent": None,
                "error": None,
            })
            await upload.close()
    except Exception:
        shutil.rmtree(work_dir, ignore_errors=True)
        raise
    finally:
        for upload in files:
            await upload.close()

    JOBS[job_id] = {
        "id": job_id,
        "status": "queued",
        "progress": 0,
        "created_at": asyncio.get_running_loop().time(),
        "files": uploaded_items,
        "message": f"{len(uploaded_items)} video(s) queued.",
        "work_dir": str(work_dir),
        "output_dir": str(destination),
        "cancel_requested": False,
        "mode": mode,
        "quality_threshold": quality_threshold,
        "target_size_mb": target_size_mb,
        "started_at": None,
        "elapsed_seconds": 0,
        "eta_seconds": None,
    }
    logger.info(
        "Job %s queued files=%d mode=%s output_root=%s",
        job_id, len(uploaded_items), mode, destination,
    )
    TASKS[job_id] = asyncio.create_task(run_job(job_id, destination, settings))
    return public_job(JOBS[job_id])


async def _run_ffmpeg_command(
    job_id: str, command: list[str], job: dict, item: dict,
    duration: float, file_index: int, pass_index: int, pass_count: int,
) -> None:
    """Execute one FFmpeg pass while preserving cancellation and progress reporting."""
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    PROCESSES[job_id] = process
    logger.info("Job %s FFmpeg pass %d/%d started", job_id, pass_index + 1, pass_count)
    messages: list[str] = []
    assert process.stdout is not None
    while line := await process.stdout.readline():
        if job["cancel_requested"] and process.returncode is None:
            try:
                process.terminate()
            except ProcessLookupError:
                pass
        decoded = line.decode("utf-8", errors="replace").strip()
        if "=" not in decoded:
            if decoded:
                messages = (messages + [decoded])[-8:]
            continue
        key, value = decoded.split("=", 1)
        if key == "out_time_us":
            try:
                seconds = int(value) / 1_000_000
                fraction = min(1.0, seconds / duration)
                item["progress"] = round(((pass_index + fraction) / pass_count) * 100)
                job["progress"] = round(
                    (file_index * 100 + item["progress"]) / len(job["files"])
                )
            except (ValueError, ZeroDivisionError):
                pass
        elif key == "fps":
            item["fps"] = value
        elif key == "speed":
            item["speed"] = value
    return_code = await process.wait()
    PROCESSES.pop(job_id, None)
    if job["cancel_requested"]:
        item["status"] = "cancelled"
        return
    if return_code:
        detail = "\n".join(messages[-8:])
        logger.error(
            "Job %s FFmpeg pass %d failed exit_code=%d output_tail=%s",
            job_id, pass_index + 1, return_code, detail,
        )
        raise RuntimeError(
            f"FFmpeg pass {pass_index + 1} exited with code {return_code}. {detail}".strip()
        )


async def run_job(job_id: str, output_dir: Path, settings: EncodeSettings):
    job = JOBS[job_id]
    reserved: set[Path] = set()
    try:
        ffmpeg = find_binary("ffmpeg")
        ffprobe = find_binary("ffprobe")
        encoder_pixel_formats = await asyncio.to_thread(
            probe_encoder_pixel_formats, ffmpeg, settings.codec,
        )
        job["status"] = "converting"
        job["started_at"] = time.monotonic()
        logger.info("Job %s started with %d file(s)", job_id, len(job["files"]))
        for index, item in enumerate(job["files"]):
            if job["cancel_requested"]:
                item["status"] = "cancelled"
                continue
            source = Path(item["source"])
            temporary: Path | None = None
            try:
                source_duration = await asyncio.to_thread(probe_duration, source, ffprobe)
                source_pixel_format, frame_rate = await asyncio.gather(
                    asyncio.to_thread(probe_video_pixel_format, source, ffprobe),
                    asyncio.to_thread(probe_video_frame_rate, source, ffprobe),
                )
                file_settings = replace(
                    settings,
                    trim_start=float(item.get("trim_start", settings.trim_start)),
                    trim_end=item.get("trim_end", settings.trim_end),
                    pixel_format=select_pixel_format(
                        source_pixel_format, settings.codec, encoder_pixel_formats,
                    ),
                )
                trim_end = file_settings.trim_end if file_settings.trim_end is not None else source_duration
                if trim_end > source_duration and trim_end - source_duration <= 0.15:
                    trim_end = source_duration
                    file_settings = replace(file_settings, trim_end=trim_end)
                if file_settings.trim_start >= source_duration or trim_end > source_duration:
                    raise ValueError("Trim range exceeds the source video duration.")
                duration = trim_end - file_settings.trim_start
                if duration <= 0:
                    raise ValueError("Trim end must be greater than trim start.")
                low, high = estimate_output_size_range(
                    item["input_size"], source_duration, file_settings.codec,
                    file_settings.trim_start, trim_end, file_settings.quality,
                    file_settings.preset,
                )
                item["estimated_size_min"] = low
                item["estimated_size_max"] = high
                job_settings = file_settings
                if job["mode"] == "smart":
                    item["status"] = "analyzing"
                    item["progress"] = 0
                    job["message"] = f"Analyzing quality samples {index + 1}/{len(job['files'])}: {item['input_name']}"
                    analysis_steps = [0]

                    def report_analysis_progress(
                        candidate: int, total: int, sample_index: int, sample_count: int,
                        progress_item=item, progress_index=index, progress_steps=analysis_steps,
                        progress_job=job,
                    ) -> None:
                        progress_steps[0] += 1
                        progress_item["analysis_progress"] = min(
                            99, round(progress_steps[0] / (total * sample_count) * 100),
                        )
                        progress_item["progress"] = progress_item["analysis_progress"]
                        progress_item["analysis_candidate_crf"] = candidate
                        progress_job["progress"] = round(
                            (progress_index * 100 + progress_item["analysis_progress"])
                            / len(progress_job["files"])
                        )

                    analysis = await asyncio.to_thread(
                        analyze_quality,
                        ffmpeg,
                        source,
                        duration,
                        file_settings,
                        Path(job["work_dir"]),
                        threshold=job["quality_threshold"],
                        frame_rate=frame_rate,
                        cancel_requested=lambda: bool(job["cancel_requested"]),
                        progress=report_analysis_progress,
                    )
                    if job["cancel_requested"]:
                        item["status"] = "cancelled"
                        continue
                    job_settings = replace(file_settings, quality=analysis.selected_crf)
                    item["optimized_quality"] = analysis.selected_crf
                    item["quality_score"] = round(analysis.minimum_sample_ssim, 5)
                    item["quality_threshold"] = analysis.threshold
                    item["quality_sample_scores"] = [round(score, 5) for score in analysis.sample_ssim]
                    item["quality_candidates_tested"] = analysis.candidates_tested
                    logger.info(
                        "Job %s smart quality selected codec=%s crf=%d min_ssim=%.5f threshold=%.5f candidates=%d",
                        job_id, file_settings.codec, analysis.selected_crf,
                        analysis.minimum_sample_ssim, analysis.threshold, analysis.candidates_tested,
                    )
                logger.info(
                    "Job %s file %d/%d prepared duration=%.3fs trim=%.3f..%.3f codec=%s container=%s",
                    job_id, index + 1, len(job["files"]), duration,
                    file_settings.trim_start, trim_end, file_settings.codec, file_settings.container,
                )
                if job["mode"] == "target":
                    bitrate = target_video_bitrate(job["target_size_mb"], duration)
                    job_settings = replace(file_settings, target_video_bitrate=bitrate)
                    item["target_video_bitrate"] = bitrate
                destination = output_path_for(
                    source, output_dir, item["output_name"], reserved, extension=settings.container,
                )
                reserved.add(destination.resolve())
                temporary = destination.with_name(f".{destination.stem}.{job_id[:8]}.partial.{settings.container}")
                item["status"] = "converting"
                item["progress"] = 0
                item["output_name_final"] = destination.name
                item["started_at"] = time.monotonic()
                item["elapsed_seconds"] = 0
                job["message"] = f"Converting {index + 1}/{len(job['files'])}: {destination.name}"
                before = source.stat().st_size
                while True:
                    if job["mode"] == "target":
                        commands = build_two_pass_commands(
                            ffmpeg, source, temporary, job_settings,
                            Path(job["work_dir"]) / f"pass-{index}",
                        )
                    else:
                        commands = (build_ffmpeg_command(ffmpeg, source, temporary, job_settings),)
                    for pass_index, command in enumerate(commands):
                        await _run_ffmpeg_command(
                            job_id, command, job, item, duration,
                            index, pass_index, len(commands),
                        )
                        if job["cancel_requested"]:
                            break
                    if job["cancel_requested"] or job["mode"] != "smart":
                        break
                    if not temporary.is_file() or temporary.stat().st_size == 0:
                        raise RuntimeError("FFmpeg did not produce a valid output file for quality validation.")
                    item["status"] = "validating"
                    item["progress"] = 95
                    job["progress"] = round((index * 100 + 95) / len(job["files"]))
                    job["message"] = f"Validating full-video quality {index + 1}/{len(job['files'])}: {item['input_name']}"
                    full_score = await asyncio.to_thread(
                        measure_output_ssim,
                        ffmpeg, source, temporary, file_settings.trim_start, duration, frame_rate,
                        cancel_requested=lambda: bool(job["cancel_requested"]),
                    )
                    item["quality_full_score"] = round(full_score, 5)
                    item["quality_validation_attempts"] = item.get("quality_validation_attempts", 0) + 1
                    logger.info(
                        "Job %s full-output quality validation attempt=%d crf=%d ssim=%.5f threshold=%.5f",
                        job_id, item["quality_validation_attempts"], job_settings.quality,
                        full_score, job["quality_threshold"],
                    )
                    if full_score >= job["quality_threshold"]:
                        break
                    minimum_crf = {"h264": 8, "h265": 8, "vp9": 8, "av1": 8}[job_settings.codec]
                    if item["quality_validation_attempts"] >= 4 or job_settings.quality <= minimum_crf:
                        item["quality_warning"] = (
                            f"Full-video SSIM {full_score:.4f} is below the requested "
                            f"{job['quality_threshold']:.4f}. The safest tested output was kept; "
                            "inspect it before using it."
                        )
                        break
                    job_settings = replace(
                        job_settings, quality=max(minimum_crf, job_settings.quality - 4),
                    )
                    item["optimized_quality"] = job_settings.quality
                    item["status"] = "converting"
                    item["progress"] = 0
                    job["progress"] = round(index * 100 / len(job["files"]))
                    temporary.unlink(missing_ok=True)
                    job["message"] = (
                        f"Improving quality and re-encoding {index + 1}/{len(job['files'])}: "
                        f"{item['input_name']}"
                    )
                if job["cancel_requested"]:
                    if temporary.exists():
                        temporary.unlink()
                    continue
                if not temporary.is_file() or temporary.stat().st_size == 0:
                    raise RuntimeError("FFmpeg did not produce a valid output file.")
                after = temporary.stat().st_size
                if job["mode"] == "target":
                    target_bytes = int(job["target_size_mb"] * 1024 * 1024)
                    deviation = round((after - target_bytes) / target_bytes * 100, 1)
                    item["target_size_deviation_percent"] = deviation
                    if abs(deviation) > 10:
                        item["target_warning"] = (
                            f"Actual size differs from target by {abs(deviation):.1f}%; "
                            "this source may not reach the requested size at acceptable quality."
                        )
                        logger.warning("Job %s target-size deviation for %s: %.1f%%",
                                       job_id, item["input_name"], deviation)
                temporary.replace(destination)
                item["status"] = "completed"
                item["progress"] = 100
                item["output_size"] = after
                item["saved_percent"] = round((1 - after / before) * 100, 1) if before else 0
                job["progress"] = round((index + 1) / len(job["files"]) * 100)
                logger.info("Job %s converted %s (%d bytes)", job_id, item["input_name"], after)
            except Exception as exc:
                if temporary and temporary.exists():
                    temporary.unlink()
                if job["cancel_requested"]:
                    item["status"] = "cancelled"
                else:
                    item["status"] = "failed"
                    item["error"] = str(exc)[:1500]
                    diagnostic_output = getattr(exc, "stderr", None) or getattr(exc, "output", None)
                    if diagnostic_output:
                        if isinstance(diagnostic_output, bytes):
                            diagnostic_output = diagnostic_output.decode("utf-8", errors="replace")
                        logger.error(
                            "External tool diagnostics for %s: %s",
                            item["input_name"],
                            str(diagnostic_output)[-3000:],
                        )
                    logger.exception("Conversion failed for %s", item["input_name"])
            finally:
                PROCESSES.pop(job_id, None)
                if item.get("started_at"):
                    item["elapsed_seconds"] = round(time.monotonic() - item["started_at"], 1)
        statuses = [item["status"] for item in job["files"]]
        if job["cancel_requested"]:
            job["status"] = "cancelled"
            job["message"] = "Conversion cancelled. Completed outputs were kept."
        elif all(status == "completed" for status in statuses):
            job["status"] = "completed"
            job["progress"] = 100
            job["message"] = f"Finished: {len(statuses)} video(s) converted."
        else:
            job["status"] = "completed_with_errors"
            job["progress"] = 100
            job["message"] = "Finished with errors. Review the affected videos."
    except Exception as exc:
        job["status"] = "failed"
        job["message"] = str(exc)[:1500]
        logger.exception("Conversion job %s failed", job_id)
    finally:
        if job.get("started_at"):
            job["elapsed_seconds"] = round(time.monotonic() - job["started_at"], 1)
        PROCESSES.pop(job_id, None)
        TASKS.pop(job_id, None)
        shutil.rmtree(job["work_dir"], ignore_errors=True)


@app.on_event("shutdown")
async def shutdown_active_jobs():
    for job in JOBS.values():
        if job["status"] not in {"completed", "completed_with_errors", "failed", "cancelled"}:
            job["cancel_requested"] = True
    processes = list(PROCESSES.values())
    for process in processes:
        if process.returncode is None:
            try:
                process.terminate()
            except ProcessLookupError:
                pass
    tasks = list(TASKS.values())
    if tasks:
        _, pending = await asyncio.wait(tasks, timeout=10)
        for task in pending:
            task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
    for process in processes:
        if process.returncode is None:
            try:
                await asyncio.wait_for(process.wait(), timeout=2)
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
            except ProcessLookupError:
                pass


@app.get("/api/jobs/{job_id}")
async def get_job(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Conversion job not found.")
    return public_job(job)


@app.delete("/api/jobs/{job_id}")
async def cancel_job(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Conversion job not found.")
    if job["status"] in {"completed", "completed_with_errors", "failed", "cancelled"}:
        return public_job(job)
    job["cancel_requested"] = True
    process = PROCESSES.get(job_id)
    if process and process.returncode is None:
        try:
            process.terminate()
        except ProcessLookupError:
            pass
    job["message"] = "Cancellation requested…"
    return public_job(job)


class OpenOutputRequest(BaseModel):
    path: str


@app.post("/api/open-output")
async def open_output(payload: OpenOutputRequest):
    try:
        directory = validate_output_directory(payload.path)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    if os.environ.get("VIDEO_CONVERTER_DOCKER", "").lower() in {"1", "true", "yes"}:
        return {"status": "containerized", "path": str(directory)}
    try:
        if platform.system() == "Windows":
            os.startfile(str(directory))  # type: ignore[attr-defined]
        elif platform.system() == "Darwin":
            await asyncio.to_thread(
                subprocess.Popen, ["open", str(directory)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        else:
            await asyncio.to_thread(
                subprocess.Popen, ["xdg-open", str(directory)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
    except OSError as exc:
        raise HTTPException(500, f"Could not open the output folder: {exc}") from exc
    return {"status": "ok"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the VideoConverter local web interface.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address. Only loopback addresses are permitted.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="Do not open a browser automatically.")
    args = parser.parse_args()
    containerized = os.environ.get("VIDEO_CONVERTER_DOCKER", "").lower() in {"1", "true", "yes"}
    allowed_hosts = {"127.0.0.1", "localhost", "::1"}
    if containerized:
        allowed_hosts.add("0.0.0.0")
    if args.host not in allowed_hosts:
        parser.error("For security, bind to localhost (or 0.0.0.0 only in opt-in Docker mode).")
    if not 1 <= args.port <= 65535:
        parser.error("Port must be between 1 and 65535.")
    url = f"http://{args.host}:{args.port}/"
    print(f"VideoConverter Web is available at {url}")
    print("Local-only server. Keep this terminal open; press Ctrl+C to stop.")
    if not args.no_browser:
        import threading
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    import uvicorn
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
