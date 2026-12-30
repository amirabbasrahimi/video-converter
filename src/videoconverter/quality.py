"""Sample-based perceptual quality search for FFmpeg encoders.

The optimizer measures five representative source segments with SSIM and
selects the highest CRF (smallest expected file) that meets a caller-provided
minimum SSIM threshold on every segment. It then validates the complete output
and re-encodes at higher quality if necessary. SSIM is a structural metric,
not a perfect perceptual guarantee.
"""

from __future__ import annotations

import math
import re
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .core import EncodeSettings

SSIM_PATTERN = re.compile(r"All:([0-9]+(?:\.[0-9]+)?)")

# Search the encoder's full practical CRF range. Narrow upper bounds can leave
# substantial compression unused for forgiving footage; narrow lower bounds can
# prevent high-detail sources from meeting the strictest quality profile.
CRF_BOUNDS = {
    "h264": (8, 51),
    "h265": (8, 51),
    "vp9": (8, 63),
    "av1": (8, 63),
}
ENCODERS = {
    "h264": "libx264",
    "h265": "libx265",
    "vp9": "libvpx-vp9",
    "av1": "libsvtav1",
}
AV1_PRESETS = {
    "ultrafast": 10,
    "veryfast": 9,
    "fast": 8,
    "medium": 6,
    "slow": 5,
    "slower": 4,
}


class QualityOptimizationCancelled(RuntimeError):
    """Raised when a user cancels the sample analysis."""


@dataclass(frozen=True)
class QualityAnalysis:
    selected_crf: int
    threshold: float
    minimum_sample_ssim: float
    sample_ssim: tuple[float, ...]
    sample_starts: tuple[float, ...]
    candidates_tested: int


def sample_positions(duration: float, sample_duration: float = 1.0) -> tuple[tuple[float, float], ...]:
    """Return five spread-out, non-overlapping samples within the clip."""
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Video duration must be finite and positive.")
    segment = min(sample_duration, duration / 10)
    if segment < 0.25:
        raise ValueError("Video is too short for reliable sample-based quality analysis; use manual quality mode.")
    available = duration - segment
    starts = (available * 0.02, available * 0.25, available * 0.50,
              available * 0.75, available * 0.98)
    return tuple((max(0.0, start), segment) for start in starts)


def _run_checked(
    command: list[str], *, cancel_requested: Callable[[], bool], timeout: float = 180.0,
) -> str:
    if cancel_requested():
        raise QualityOptimizationCancelled("Quality analysis cancelled.")
    process = subprocess.Popen(
        command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
        encoding="utf-8", errors="replace",
    )
    try:
        deadline = time.monotonic() + timeout
        while process.poll() is None:
            if cancel_requested():
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                raise QualityOptimizationCancelled("Quality analysis cancelled.")
            if time.monotonic() >= deadline:
                process.kill()
                process.wait()
                raise RuntimeError("Quality analysis timed out while running FFmpeg.")
            time.sleep(0.1)
        stderr = process.stderr.read() if process.stderr else ""
        if process.returncode:
            raise RuntimeError(
                f"FFmpeg quality analysis failed ({process.returncode}): {stderr[-1200:]}"
            )
        return stderr
    finally:
        if process.stderr:
            process.stderr.close()


def _extract_reference_sample(
    ffmpeg: str, source: Path, destination: Path, start: float, duration: float,
    cancel_requested: Callable[[], bool],
) -> None:
    """Extract a lossless reference clip so all candidates compare identical frames."""
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
        "-ss", f"{start:.3f}", "-t", f"{duration:.3f}", "-i", str(source),
        "-map", "0:v:0", "-an", "-sn", "-dn", "-c:v", "ffv1",
        "-f", "matroska", str(destination),
    ]
    _run_checked(command, cancel_requested=cancel_requested)
    if not destination.is_file() or destination.stat().st_size <= 0:
        raise RuntimeError("FFmpeg did not create a valid lossless reference sample.")


def _encode_sample(
    ffmpeg: str, reference: Path, destination: Path, codec: str, crf: int,
    preset: str, pixel_format: str, cancel_requested: Callable[[], bool],
) -> None:
    encoder = ENCODERS[codec]
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
        "-i", str(reference), "-map", "0:v:0", "-an", "-sn", "-dn",
        "-c:v", encoder,
    ]
    if codec == "av1":
        command.extend(["-preset", str(AV1_PRESETS[preset]), "-crf", str(crf)])
    elif codec == "vp9":
        speed = {"ultrafast": "8", "veryfast": "6", "fast": "5", "medium": "4",
                 "slow": "2", "slower": "1"}[preset]
        command.extend(["-deadline", "good", "-cpu-used", speed, "-b:v", "0", "-crf", str(crf)])
    else:
        command.extend(["-preset", preset, "-crf", str(crf)])
    command.extend(["-pix_fmt", pixel_format, "-f", "matroska", str(destination)])
    _run_checked(command, cancel_requested=cancel_requested)
    if not destination.is_file() or destination.stat().st_size <= 0:
        raise RuntimeError("FFmpeg did not create a valid quality-analysis sample.")


def _measure_ssim(
    ffmpeg: str, reference: Path, encoded: Path,
    cancel_requested: Callable[[], bool], frame_rate: float,
) -> float:
    filter_graph = (
        f"[0:v:0]settb=AVTB,setpts=N/({frame_rate:.9f}*TB)[reference];"
        f"[1:v:0]settb=AVTB,setpts=N/({frame_rate:.9f}*TB)[distorted];"
        "[reference][distorted]ssim"
    )
    command = [
        ffmpeg, "-hide_banner", "-nostats", "-nostdin", "-i", str(reference),
        "-i", str(encoded), "-lavfi", filter_graph, "-f", "null", "-",
    ]
    output = _run_checked(command, cancel_requested=cancel_requested)
    matches = SSIM_PATTERN.findall(output)
    if not matches:
        raise RuntimeError("FFmpeg did not return an SSIM quality score for a sample.")
    score = float(matches[-1])
    if not 0.0 <= score <= 1.0:
        raise RuntimeError("FFmpeg returned an invalid SSIM score.")
    return score


def measure_output_ssim(
    ffmpeg: str, source: Path, output: Path, trim_start: float, duration: float,
    frame_rate: float, *, cancel_requested: Callable[[], bool] = lambda: False,
) -> float:
    """Measure full-output SSIM against the exact selected source interval."""
    filter_graph = (
        f"[0:v:0]trim=start={trim_start:.3f}:duration={duration:.3f},"
        f"settb=AVTB,setpts=N/({frame_rate:.9f}*TB)[reference];"
        f"[1:v:0]settb=AVTB,setpts=N/({frame_rate:.9f}*TB)[distorted];"
        "[reference][distorted]ssim"
    )
    command = [
        ffmpeg, "-hide_banner", "-nostats", "-nostdin", "-i", str(source),
        "-i", str(output), "-lavfi", filter_graph, "-f", "null", "-",
    ]
    output_text = _run_checked(command, cancel_requested=cancel_requested,
                               timeout=max(180.0, duration * 3))
    matches = SSIM_PATTERN.findall(output_text)
    if not matches:
        raise RuntimeError("FFmpeg did not return a full-output SSIM score.")
    score = float(matches[-1])
    if not 0.0 <= score <= 1.0:
        raise RuntimeError("FFmpeg returned an invalid full-output SSIM score.")
    return score


def analyze_quality(
    ffmpeg: str, source: Path, duration: float, settings: EncodeSettings,
    work_dir: Path, *, threshold: float = 0.995, frame_rate: float = 30.0,
    cancel_requested: Callable[[], bool] = lambda: False,
    progress: Callable[[int, int, int, int], None] =
        lambda candidate, total, sample, sample_count: None,
) -> QualityAnalysis:
    """Find the highest CRF meeting the minimum SSIM on five source samples."""
    if settings.codec not in ENCODERS:
        raise ValueError("Unsupported codec for smart quality analysis.")
    if settings.preset not in AV1_PRESETS:
        raise ValueError("Unsupported preset for smart quality analysis.")
    if not 0.95 <= threshold <= 0.999:
        raise ValueError("Quality threshold must be between 0.950 and 0.999 SSIM.")
    relative_positions = sample_positions(duration)
    positions = tuple((settings.trim_start + start, segment) for start, segment in relative_positions)
    minimum, maximum = CRF_BOUNDS[settings.codec]
    work_dir.mkdir(parents=True, exist_ok=True)
    reference_samples: list[tuple[Path, float, float]] = []
    try:
        for sample_index, (start, sample_duration) in enumerate(positions):
            reference = work_dir / f"quality-reference-{sample_index}.mkv"
            reference.unlink(missing_ok=True)
            _extract_reference_sample(
                ffmpeg, source, reference, start, sample_duration, cancel_requested,
            )
            reference_samples.append((reference, start, sample_duration))

        best_crf = minimum
        best_scores: tuple[float, ...] = ()
        tested = 0
        low, high = minimum, maximum
        total_candidates = math.ceil(math.log2(maximum - minimum + 1))

        while low <= high:
            if cancel_requested():
                raise QualityOptimizationCancelled("Quality analysis cancelled.")
            candidate = (low + high) // 2
            scores: list[float] = []
            for sample_index, (reference, _, _) in enumerate(reference_samples):
                sample_path = work_dir / f"quality-crf-{candidate}-sample-{sample_index}.mkv"
                sample_path.unlink(missing_ok=True)
                _encode_sample(
                    ffmpeg, reference, sample_path, settings.codec, candidate,
                    settings.preset, settings.pixel_format, cancel_requested,
                )
                score = _measure_ssim(ffmpeg, reference, sample_path, cancel_requested, frame_rate)
                scores.append(score)
                sample_path.unlink(missing_ok=True)
                progress(candidate, total_candidates, sample_index + 1, len(reference_samples))
            tested += 1
            minimum_score = min(scores)
            if minimum_score >= threshold:
                best_crf = candidate
                best_scores = tuple(scores)
                low = candidate + 1
            else:
                high = candidate - 1

        if not best_scores:
            # The threshold could not be reached even at the most conservative CRF.
            # Return the safest CRF and its measured score; the caller must surface a warning.
            best_crf = minimum
            scores = []
            for sample_index, (reference, _, _) in enumerate(reference_samples):
                sample_path = work_dir / f"quality-crf-{best_crf}-fallback-{sample_index}.mkv"
                sample_path.unlink(missing_ok=True)
                _encode_sample(
                    ffmpeg, reference, sample_path, settings.codec, best_crf,
                    settings.preset, settings.pixel_format, cancel_requested,
                )
                scores.append(_measure_ssim(ffmpeg, reference, sample_path, cancel_requested, frame_rate))
                sample_path.unlink(missing_ok=True)
            best_scores = tuple(scores)
    finally:
        for reference, _, _ in reference_samples:
            reference.unlink(missing_ok=True)

    return QualityAnalysis(
        selected_crf=best_crf,
        threshold=threshold,
        minimum_sample_ssim=min(best_scores),
        sample_ssim=best_scores,
        sample_starts=tuple(start for start, _ in positions),
        candidates_tested=tested,
    )
