from __future__ import annotations

import subprocess
import threading
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from .core import (
    ConversionJob,
    EncodeSettings,
    build_ffmpeg_command,
    find_binary,
    output_path_for,
    probe_duration,
)


def parse_progress_seconds(value: str) -> float | None:
    """Parse FFmpeg's out_time_us progress value; FFmpeg may emit N/A early on."""
    try:
        microseconds = int(value)
    except (TypeError, ValueError):
        return None
    if microseconds < 0:
        return None
    return microseconds / 1_000_000


class ConversionWorker(QThread):
    file_started = Signal(int, str)
    progress_changed = Signal(int, int)
    file_finished = Signal(int, str, int, int)
    file_failed = Signal(int, str)
    batch_finished = Signal(bool)

    def __init__(
        self, jobs: list[ConversionJob], output_dir: Path, settings: EncodeSettings,
    ) -> None:
        super().__init__()
        self.jobs = jobs
        self.output_dir = output_dir
        self.settings = settings
        self._cancel = threading.Event()
        self._process: subprocess.Popen[str] | None = None

    def cancel(self) -> None:
        self._cancel.set()
        process = self._process
        if process and process.poll() is None:
            process.terminate()

    def run(self) -> None:
        cancelled = False
        reserved: set[Path] = set()
        try:
            ffmpeg = find_binary("ffmpeg")
            ffprobe = find_binary("ffprobe")
            for index, job in enumerate(self.jobs):
                if self._cancel.is_set():
                    cancelled = True
                    break
                destination: Path | None = None
                temporary: Path | None = None
                try:
                    if not job.source.is_file():
                        raise FileNotFoundError(job.source)
                    duration = probe_duration(job.source, ffprobe)
                    destination = output_path_for(job.source, self.output_dir, job.output_name, reserved)
                    reserved.add(destination.resolve())
                    temporary = destination.with_name(f".{destination.stem}.partial.mp4")
                    if temporary.exists():
                        temporary.unlink()
                    self.file_started.emit(index, destination.name)
                    command = build_ffmpeg_command(ffmpeg, job.source, temporary, self.settings)
                    before = job.source.stat().st_size
                    process = subprocess.Popen(
                        command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, bufsize=1,
                    )
                    self._process = process
                    messages: list[str] = []
                    assert process.stdout is not None
                    try:
                        for line in process.stdout:
                            if self._cancel.is_set():
                                process.terminate()
                                break
                            if "=" not in line:
                                if line.strip():
                                    messages = (messages + [line.strip()])[-8:]
                                continue
                            key, value = line.strip().split("=", 1)
                            if key == "out_time_us":
                                seconds = parse_progress_seconds(value)
                                if seconds is None:
                                    continue
                                percent = min(100, round(seconds / duration * 100))
                                self.progress_changed.emit(index, percent)
                    finally:
                        process.stdout.close()
                    return_code = process.wait()
                    self._process = None
                    if self._cancel.is_set():
                        cancelled = True
                        break
                    if return_code:
                        detail = "\n".join(messages[-4:])
                        raise RuntimeError(f"FFmpeg exited with code {return_code}. {detail}".strip())
                    if not temporary.is_file() or temporary.stat().st_size == 0:
                        raise RuntimeError("FFmpeg did not produce a valid MP4 file.")
                    after = temporary.stat().st_size
                    temporary.replace(destination)
                    self.file_finished.emit(index, str(destination), before, after)
                except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyError) as exc:
                    process = self._process
                    if process and process.poll() is None:
                        process.terminate()
                        try:
                            process.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait()
                    if process and process.stdout and not process.stdout.closed:
                        process.stdout.close()
                    self._process = None
                    if temporary and temporary.exists():
                        temporary.unlink()
                    if self._cancel.is_set():
                        cancelled = True
                        break
                    self.file_failed.emit(index, str(exc))
        except (OSError, RuntimeError) as exc:
            self.file_failed.emit(-1, str(exc))
        finally:
            self._process = None
            self.batch_finished.emit(cancelled)
