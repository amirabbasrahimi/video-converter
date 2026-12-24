from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

VIDEO_EXTENSIONS = {
    ".3g2", ".3gp", ".asf", ".avi", ".flv", ".m2ts", ".m4v", ".mkv",
    ".mov", ".mp4", ".mpeg", ".mpg", ".mts", ".ogv", ".ts", ".vob",
    ".webm", ".wmv",
}


@dataclass(frozen=True)
class EncodeSettings:
    codec: str = "h264"
    quality: int = 23
    preset: str = "medium"
    audio_bitrate: str = "192k"


@dataclass(frozen=True)
class ConversionJob:
    source: Path
    output_name: str = ""


def find_binary(name: str) -> str:
    executable = f"{name}.exe" if os.name == "nt" else name
    candidates: list[Path] = []
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
        candidates.extend((base / "bin" / executable, Path(getattr(sys, "_MEIPASS", base)) / "bin" / executable))
    candidates.append(Path(__file__).resolve().parents[2] / "bin" / executable)
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    binary = shutil.which(executable)
    if not binary:
        raise RuntimeError(f"{executable} was not found. Install FFmpeg or use a package containing it.")
    return binary


def probe_duration(path: Path, ffprobe: str | None = None) -> float:
    probe = ffprobe or find_binary("ffprobe")
    result = subprocess.run(
        [probe, "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, check=True, timeout=60,
    )
    duration = float(json.loads(result.stdout)["format"]["duration"])
    if duration <= 0:
        raise ValueError("The input video has an invalid duration.")
    return duration


def safe_output_stem(name: str, fallback: str) -> str:
    stem = Path(name.strip()).name if name.strip() else fallback
    if stem.lower().endswith(".mp4"):
        stem = stem[:-4]
    stem = stem.strip().rstrip(". ")
    if not stem or stem in {".", ".."}:
        stem = fallback
    invalid = '<>:"/\\|?*'
    stem = "".join("_" if char in invalid or ord(char) < 32 else char for char in stem)
    if not stem:
        stem = fallback
    reserved_names = {"CON", "PRN", "AUX", "NUL"}
    reserved_names.update(f"COM{index}" for index in range(1, 10))
    reserved_names.update(f"LPT{index}" for index in range(1, 10))
    if stem.upper() in reserved_names:
        stem = f"_{stem}"
    return stem[:180]


def output_path_for(
    source: Path, output_dir: Path, output_name: str = "", reserved: set[Path] | None = None,
) -> Path:
    fallback = f"{source.stem}_compressed"
    stem = safe_output_stem(output_name, fallback)
    reserved_paths = {path.resolve() for path in (reserved or set())}
    candidate = output_dir / f"{stem}.mp4"
    index = 2
    while candidate.exists() or candidate.resolve() in reserved_paths or candidate.resolve() == source.resolve():
        candidate = output_dir / f"{stem}_{index}.mp4"
        index += 1
    return candidate


def build_ffmpeg_command(
    ffmpeg: str, source: Path, destination: Path, settings: EncodeSettings,
) -> list[str]:
    if settings.codec not in {"h264", "h265"}:
        raise ValueError("Unsupported video codec.")
    if not 0 <= settings.quality <= 51:
        raise ValueError("CRF must be between 0 and 51.")
    if settings.preset not in {"ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower", "veryslow"}:
        raise ValueError("Unsupported encoder preset.")
    encoder = "libx264" if settings.codec == "h264" else "libx265"
    return [
        ffmpeg, "-hide_banner", "-nostdin", "-y", "-i", str(source),
        "-map", "0:v:0", "-map", "0:a?", "-map_metadata", "0",
        "-c:v", encoder, "-preset", settings.preset, "-crf", str(settings.quality),
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", settings.audio_bitrate,
        "-movflags", "+faststart", "-progress", "pipe:1", "-nostats", str(destination),
    ]


def format_bytes(value: int) -> str:
    size = float(value)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"
