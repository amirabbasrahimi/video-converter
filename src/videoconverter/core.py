from __future__ import annotations

import json
import math
import os
import re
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
    container: str = "mp4"
    trim_start: float = 0.0
    trim_end: float | None = None
    target_video_bitrate: int | None = None
    pixel_format: str = "yuv420p"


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
    if sys.platform == "darwin":
        candidates.extend((
            Path("/opt/homebrew/bin") / executable,
            Path("/usr/local/bin") / executable,
            Path("/opt/local/bin") / executable,
        ))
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


def probe_video_frame_rate(path: Path, ffprobe: str | None = None) -> float:
    """Return a usable average video frame rate for frame-index quality comparison."""
    from fractions import Fraction

    probe = ffprobe or find_binary("ffprobe")
    result = subprocess.run(
        [probe, "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=avg_frame_rate,r_frame_rate", "-of", "json", str(path)],
        capture_output=True, text=True, check=True, timeout=60,
    )
    streams = json.loads(result.stdout).get("streams", [])
    if not streams:
        raise ValueError("The input does not contain a video stream.")
    for key in ("avg_frame_rate", "r_frame_rate"):
        raw = streams[0].get(key)
        try:
            rate = float(Fraction(raw))
        except (TypeError, ValueError, ZeroDivisionError):
            continue
        if math.isfinite(rate) and 0.1 <= rate <= 1000:
            return rate
    raise ValueError("Could not determine a valid video frame rate.")


def probe_video_pixel_format(path: Path, ffprobe: str | None = None) -> str:
    """Return the first video stream pixel format, defaulting safely to 8-bit 4:2:0."""
    probe = ffprobe or find_binary("ffprobe")
    result = subprocess.run(
        [probe, "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=pix_fmt", "-of", "json", str(path)],
        capture_output=True, text=True, check=True, timeout=60,
    )
    streams = json.loads(result.stdout).get("streams", [])
    pixel_format = streams[0].get("pix_fmt") if streams else None
    return pixel_format if isinstance(pixel_format, str) and pixel_format else "yuv420p"


def probe_encoder_pixel_formats(ffmpeg: str, codec: str) -> set[str]:
    """Read the selected FFmpeg encoder's actual pixel-format capabilities."""
    encoders = {"h264": "libx264", "h265": "libx265", "vp9": "libvpx-vp9", "av1": "libsvtav1"}
    if codec not in encoders:
        raise ValueError("Unsupported codec for pixel-format probing.")
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-h", f"encoder={encoders[codec]}"],
        capture_output=True, text=True, check=True, timeout=30,
    )
    output = result.stdout + "\n" + result.stderr
    match = re.search(r"Supported pixel formats:\s*([^\r\n]+)", output)
    if not match:
        raise RuntimeError(f"FFmpeg did not report supported pixel formats for {encoders[codec]}.")
    formats = set(match.group(1).split())
    if not formats:
        raise RuntimeError(f"No supported pixel formats were reported for {encoders[codec]}.")
    return formats


def select_pixel_format(
    source_format: str, codec: str, supported_formats: set[str] | None = None,
) -> str:
    """Preserve source bit depth/chroma format when the installed encoder supports it."""
    if supported_formats is None:
        supported_formats = {
            "h264": {"yuv420p", "yuv422p", "yuv444p", "yuv420p10le", "yuv422p10le", "yuv444p10le"},
            "h265": {"yuv420p", "yuv422p", "yuv444p", "yuv420p10le", "yuv422p10le", "yuv444p10le",
                     "yuv420p12le", "yuv422p12le", "yuv444p12le"},
            "vp9": {"yuv420p", "yuv422p", "yuv444p", "yuv420p10le", "yuv422p10le", "yuv444p10le",
                    "yuv420p12le", "yuv422p12le", "yuv444p12le"},
            "av1": {"yuv420p", "yuv420p10le"},
        }.get(codec, set())
    if not supported_formats:
        raise ValueError("No compatible pixel formats are available for this encoder.")
    if source_format in supported_formats:
        return source_format
    if "12" in source_format:
        candidates = ("yuv420p12le", "yuv422p12le", "yuv444p12le",
                     "yuv420p10le", "yuv422p10le", "yuv444p10le")
    elif "10" in source_format:
        candidates = ("yuv420p10le", "yuv422p10le", "yuv444p10le")
    else:
        candidates = ("yuv420p", "yuv422p", "yuv444p")
    for candidate in candidates:
        if candidate in supported_formats:
            return candidate
    raise ValueError(
        f"Encoder {codec} cannot preserve the source pixel format {source_format} "
        "at a compatible bit depth."
    )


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
    extension: str = "mp4",
) -> Path:
    extension = extension.lower().lstrip(".")
    if extension not in {"mp4", "mkv", "mov", "webm", "avi"}:
        raise ValueError("Unsupported output container.")
    fallback = f"{source.stem}_compressed"
    stem = safe_output_stem(output_name, fallback)
    reserved_paths = {path.resolve() for path in (reserved or set())}
    candidate = output_dir / f"{stem}.{extension}"
    index = 2
    while candidate.exists() or candidate.resolve() in reserved_paths or candidate.resolve() == source.resolve():
        candidate = output_dir / f"{stem}_{index}.{extension}"
        index += 1
    return candidate


def target_video_bitrate(target_size_mb: float, duration_seconds: float,
                         audio_bitrate_kbps: int = 192, overhead_ratio: float = 0.04) -> int:
    if target_size_mb <= 0 or duration_seconds <= 0:
        raise ValueError("Target size and duration must be positive.")
    if not 0 <= overhead_ratio < 0.25:
        raise ValueError("Invalid container overhead ratio.")
    total_bits_per_second = target_size_mb * 1024 * 1024 * 8 / duration_seconds
    video_bitrate = int(total_bits_per_second * (1 - overhead_ratio) - audio_bitrate_kbps * 1000)
    if video_bitrate < 80_000:
        raise ValueError("Target size is too small for this duration and audio bitrate.")
    if video_bitrate > 100_000_000:
        raise ValueError("Target size is unrealistically large for this duration.")
    return video_bitrate


def estimate_output_size_range(
    input_size: int,
    source_duration: float,
    codec: str,
    trim_start: float = 0.0,
    trim_end: float | None = None,
    quality: int | None = None,
    preset: str = "medium",
) -> tuple[int, int]:
    """Return a deliberately broad, CRF-aware estimate (not a size guarantee).

    CRF is logarithmic: a six-point change is modelled as roughly a 2x
    bitrate change. Source content and encoder behavior vary substantially,
    so the output is a range rather than a single predicted byte count.
    """
    if input_size <= 0 or source_duration <= 0:
        raise ValueError("Input size and source duration must be positive.")
    if not math.isfinite(source_duration) or not math.isfinite(trim_start):
        raise ValueError("Duration and trim start must be finite.")
    if trim_end is not None and not math.isfinite(trim_end):
        raise ValueError("Trim end must be finite.")
    duration = source_duration - trim_start if trim_end is None else trim_end - trim_start
    if trim_start < 0 or duration <= 0 or duration > source_duration:
        raise ValueError("Invalid trim range.")
    ratios = {"h264": (0.45, 0.95), "h265": (0.30, 0.80), "vp9": (0.30, 0.85), "av1": (0.22, 0.72)}
    reference_quality = {"h264": 23, "h265": 28, "vp9": 32, "av1": 35}
    if codec not in ratios:
        raise ValueError("Unsupported video codec.")
    if preset not in {"ultrafast", "veryfast", "fast", "medium", "slow", "slower"}:
        raise ValueError("Unsupported encoder preset.")
    selected_quality = reference_quality[codec] if quality is None else quality
    maximum = 70 if codec == "av1" else 63 if codec == "vp9" else 51
    if not 0 <= selected_quality <= maximum:
        raise ValueError("Quality value is outside the supported range for this codec.")
    preset_factor = {
        "ultrafast": 1.35,
        "veryfast": 1.20,
        "fast": 1.10,
        "medium": 1.00,
        "slow": 0.94,
        "slower": 0.90,
    }[preset]
    crf_factor = 2 ** ((reference_quality[codec] - selected_quality) / 6)
    duration_ratio = duration / source_duration
    estimated_source_bytes = input_size * duration_ratio
    low, high = ratios[codec]
    scale = crf_factor * preset_factor
    return int(estimated_source_bytes * low * scale), int(estimated_source_bytes * high * scale)


def build_ffmpeg_command(
    ffmpeg: str, source: Path, destination: Path, settings: EncodeSettings,
) -> list[str]:
    codecs = {"h264": "libx264", "h265": "libx265", "vp9": "libvpx-vp9", "av1": "libsvtav1"}
    if settings.codec not in codecs:
        raise ValueError("Unsupported video codec.")
    minimum_quality = 1 if settings.codec == "av1" else 0
    if not minimum_quality <= settings.quality <= (70 if settings.codec == "av1" else 63 if settings.codec == "vp9" else 51):
        raise ValueError("Quality value is outside the supported range for this codec.")
    if settings.preset not in {"ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower", "veryslow"}:
        raise ValueError("Unsupported encoder preset.")
    if settings.container not in {"mp4", "mkv", "mov", "webm", "avi"}:
        raise ValueError("Unsupported output container.")
    if settings.container == "webm" and settings.codec != "vp9":
        raise ValueError("WebM output requires the VP9 codec.")
    if settings.codec == "av1" and settings.container not in {"mp4", "mkv"}:
        raise ValueError("AV1 output is supported in MP4 and MKV containers.")
    if settings.codec == "vp9" and settings.container != "webm":
        raise ValueError("VP9 output requires the WebM container.")
    if settings.trim_start < 0 or (settings.trim_end is not None and settings.trim_end <= settings.trim_start):
        raise ValueError("Trim end must be greater than trim start.")
    if settings.codec == "av1" and settings.target_video_bitrate is not None:
        raise ValueError("AV1 target-bitrate mode is not supported by this encoder adapter yet.")
    if settings.target_video_bitrate is not None and settings.target_video_bitrate < 80_000:
        raise ValueError("Target video bitrate is too low.")
    audio_codec = "libopus" if settings.container == "webm" else "libmp3lame" if settings.container == "avi" else "aac"
    command = [ffmpeg, "-hide_banner", "-nostdin", "-y"]
    if settings.trim_start:
        command.extend(["-ss", f"{settings.trim_start:.3f}"])
    command.extend(["-i", str(source)])
    if settings.trim_end is not None:
        command.extend(["-t", f"{settings.trim_end - settings.trim_start:.3f}"])
    command.extend(["-map", "0:v:0", "-map", "0:a?", "-map_metadata", "0",
                    "-c:v", codecs[settings.codec]])
    if settings.codec == "av1":
        av1_preset = {"ultrafast": "10", "superfast": "9", "veryfast": "9", "faster": "8", "fast": "8", "medium": "6", "slow": "5", "slower": "4", "veryslow": "3"}[settings.preset]
        command.extend(["-preset", av1_preset, "-crf", str(settings.quality)])
    elif settings.codec == "vp9":
        speed = {"ultrafast": "8", "veryfast": "6", "fast": "5", "medium": "4",
                 "slow": "2", "slower": "1"}.get(settings.preset, "4")
        command.extend(["-deadline", "good", "-cpu-used", speed])
    else:
        command.extend(["-preset", settings.preset])
    if settings.target_video_bitrate is None and settings.codec == "av1":
        pass  # SVT-AV1 uses CRF without a separate zero-bitrate flag.
    elif settings.target_video_bitrate is None and settings.codec == "vp9":
        command.extend(["-b:v", "0", "-crf", str(settings.quality)])
    elif settings.target_video_bitrate is None:
        command.extend(["-crf", str(settings.quality)])
    else:
        command.extend(["-b:v", str(settings.target_video_bitrate),
                        "-maxrate", str(int(settings.target_video_bitrate * 1.15)),
                        "-bufsize", str(settings.target_video_bitrate * 2)])
    command.extend(["-pix_fmt", settings.pixel_format])
    command.extend(["-c:a", audio_codec, "-b:a", settings.audio_bitrate])
    if settings.container in {"mp4", "mov"}:
        command.extend(["-movflags", "+faststart"])
    command.extend(["-progress", "pipe:1", "-nostats", str(destination)])
    return command


def build_two_pass_commands(
    ffmpeg: str, source: Path, destination: Path, settings: EncodeSettings, passlog: Path,
) -> tuple[list[str], list[str]]:
    if settings.target_video_bitrate is None:
        raise ValueError("Two-pass encoding requires a target video bitrate.")
    codecs = {"h264": "libx264", "h265": "libx265", "vp9": "libvpx-vp9"}
    if settings.codec not in codecs:
        raise ValueError("Unsupported video codec.")
    common = [ffmpeg, "-hide_banner", "-nostdin", "-y"]
    if settings.trim_start:
        common.extend(["-ss", f"{settings.trim_start:.3f}"])
    common.extend(["-i", str(source)])
    if settings.trim_end is not None:
        common.extend(["-t", f"{settings.trim_end - settings.trim_start:.3f}"])
    common.extend(["-map", "0:v:0", "-c:v", codecs[settings.codec],
                   "-b:v", str(settings.target_video_bitrate),
                   "-maxrate", str(int(settings.target_video_bitrate * 1.15)),
                   "-bufsize", str(settings.target_video_bitrate * 2),
                   "-passlogfile", str(passlog)])
    if settings.codec == "vp9":
        speed = {"ultrafast": "8", "veryfast": "6", "fast": "5", "medium": "4",
                 "slow": "2", "slower": "1"}.get(settings.preset, "4")
        common.extend(["-deadline", "good", "-cpu-used", speed])
    else:
        common.extend(["-preset", settings.preset])
    common.extend(["-pix_fmt", settings.pixel_format])
    first = common + ["-an", "-pass", "1", "-f", "null", os.devnull]
    second = build_ffmpeg_command(ffmpeg, source, destination, settings)
    progress_index = second.index("-progress")
    second[progress_index:progress_index] = ["-pass", "2", "-passlogfile", str(passlog)]
    return first, second


def format_bytes(value: int) -> str:
    size = float(value)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"
