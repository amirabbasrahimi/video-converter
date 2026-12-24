from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import threading
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

APP_NAME = "VideoConverter"
DEFAULT_OUTPUT_DIR = Path.home() / "Videos" / APP_NAME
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


def find_binary(name: str) -> str:
    binary = shutil.which(name)
    if not binary:
        raise RuntimeError(f"{name} was not found. Install FFmpeg and ensure it is in PATH.")
    return binary


def probe_duration(path: Path, ffprobe: str = "ffprobe") -> float:
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=True, timeout=30,
    )
    duration = float(json.loads(result.stdout)["format"]["duration"])
    if duration <= 0:
        raise ValueError("The input video has an invalid duration.")
    return duration


def output_path_for(source: Path, output_dir: Path) -> Path:
    candidate = output_dir / f"{source.stem}_compressed.mp4"
    index = 2
    while candidate.exists():
        candidate = output_dir / f"{source.stem}_compressed_{index}.mp4"
        index += 1
    return candidate


def build_ffmpeg_command(
    ffmpeg: str, source: Path, destination: Path, settings: EncodeSettings
) -> list[str]:
    if settings.codec not in {"h264", "h265"}:
        raise ValueError("Unsupported video codec.")
    if not 0 <= settings.quality <= 51:
        raise ValueError("CRF must be between 0 and 51.")
    encoder = "libx264" if settings.codec == "h264" else "libx265"
    return [
        ffmpeg, "-hide_banner", "-nostdin", "-y", "-i", str(source),
        "-map", "0:v:0", "-map", "0:a?", "-map_metadata", "0",
        "-c:v", encoder, "-preset", settings.preset, "-crf", str(settings.quality),
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", settings.audio_bitrate,
        "-movflags", "+faststart", "-progress", "pipe:1", "-nostats",
        str(destination),
    ]


def format_bytes(value: int) -> str:
    size = float(value)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


class VideoConverterApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(f"{APP_NAME} — Video compression")
        self.root.geometry("820x650")
        self.root.minsize(700, 560)
        self.files: list[Path] = []
        self.events: queue.Queue[tuple] = queue.Queue()
        self.worker: threading.Thread | None = None
        self.cancel_event = threading.Event()
        self.current_process: subprocess.Popen[str] | None = None
        self.running = False
        self.output_dir = tk.StringVar(value=str(DEFAULT_OUTPUT_DIR))
        self.codec = tk.StringVar(value="H.264 (best compatibility)")
        self.quality = tk.DoubleVar(value=23)
        self.preset = tk.StringVar(value="medium")
        self.status = tk.StringVar(value="Add one or more video files to begin.")
        self.progress_text = tk.StringVar(value="Ready")
        self._build_ui()
        self.root.after(100, self._poll_events)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=16)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="VideoConverter", font=("TkDefaultFont", 20, "bold")).pack(anchor="w")
        ttk.Label(outer, text="Compress videos to MP4 with FFmpeg", foreground="#666").pack(anchor="w", pady=(0, 12))
        files_frame = ttk.LabelFrame(outer, text="Input videos", padding=10)
        files_frame.pack(fill="both", expand=True)
        buttons = ttk.Frame(files_frame)
        buttons.pack(fill="x", pady=(0, 8))
        ttk.Button(buttons, text="Add videos…", command=self.add_files).pack(side="left")
        ttk.Button(buttons, text="Remove selected", command=self.remove_selected).pack(side="left", padx=6)
        ttk.Button(buttons, text="Clear", command=self.clear_files).pack(side="left")
        self.file_list = tk.Listbox(files_frame, height=8, selectmode=tk.EXTENDED)
        self.file_list.pack(fill="both", expand=True)
        output = ttk.LabelFrame(outer, text="Output folder", padding=10)
        output.pack(fill="x", pady=10)
        ttk.Entry(output, textvariable=self.output_dir).pack(side="left", fill="x", expand=True)
        ttk.Button(output, text="Browse…", command=self.choose_output).pack(side="left", padx=(8, 0))
        settings = ttk.LabelFrame(outer, text="Compression settings", padding=10)
        settings.pack(fill="x")
        row1 = ttk.Frame(settings)
        row1.pack(fill="x")
        ttk.Label(row1, text="Codec:").pack(side="left")
        ttk.Combobox(row1, textvariable=self.codec, state="readonly", width=30,
                     values=("H.264 (best compatibility)", "H.265 (smaller files)")).pack(side="left", padx=(6, 18))
        ttk.Label(row1, text="Preset:").pack(side="left")
        ttk.Combobox(row1, textvariable=self.preset, state="readonly", width=12,
                     values=("ultrafast", "fast", "medium", "slow", "slower")).pack(side="left", padx=6)
        row2 = ttk.Frame(settings)
        row2.pack(fill="x", pady=(10, 0))
        ttk.Label(row2, text="Quality (CRF):").pack(side="left")
        ttk.Scale(row2, from_=18, to=30, variable=self.quality, orient="horizontal",
                  command=self._quality_changed, length=220).pack(side="left", padx=8)
        self.quality_label = ttk.Label(row2, text="23 (recommended)")
        self.quality_label.pack(side="left")
        ttk.Label(settings, text="Lower CRF = higher quality and larger files. H.264 default: 23.",
                  foreground="#666").pack(anchor="w", pady=(6, 0))
        progress = ttk.LabelFrame(outer, text="Progress", padding=10)
        progress.pack(fill="x", pady=10)
        self.progress = ttk.Progressbar(progress, maximum=100, mode="determinate")
        self.progress.pack(fill="x")
        ttk.Label(progress, textvariable=self.progress_text).pack(anchor="w", pady=(5, 0))
        ttk.Label(outer, textvariable=self.status, wraplength=760).pack(anchor="w")
        actions = ttk.Frame(outer)
        actions.pack(fill="x", pady=(12, 0))
        self.start_button = ttk.Button(actions, text="Start compression", command=self.start)
        self.start_button.pack(side="left")
        self.cancel_button = ttk.Button(actions, text="Cancel", command=self.cancel, state="disabled")
        self.cancel_button.pack(side="left", padx=8)
        ttk.Button(actions, text="Open output folder", command=self.open_output).pack(side="right")

    def _quality_changed(self, _value: str) -> None:
        value = self.quality.get()
        self.quality.set(value)
        self.quality_label.configure(text=f"{value}" + (" (recommended)" if value == 23 else ""))

    def add_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title="Select videos",
            filetypes=(("Video files", tuple(f"*{ext}" for ext in sorted(VIDEO_EXTENSIONS))),
                       ("All files", "*.*")),
        )
        for raw in paths:
            path = Path(raw)
            if path not in self.files:
                self.files.append(path)
                self.file_list.insert("end", f"{path.name}  —  {format_bytes(path.stat().st_size)}")
        if self.files:
            self.status.set(f"{len(self.files)} video(s) queued.")

    def remove_selected(self) -> None:
        for index in reversed(self.file_list.curselection()):
            self.file_list.delete(index)
            del self.files[index]

    def clear_files(self) -> None:
        if self.running:
            return
        self.files.clear()
        self.file_list.delete(0, "end")
        self.progress["value"] = 0
        self.progress_text.set("Ready")

    def choose_output(self) -> None:
        folder = filedialog.askdirectory(initialdir=self.output_dir.get() or str(Path.home()))
        if folder:
            self.output_dir.set(folder)

    def start(self) -> None:
        if self.running or not self.files:
            if not self.files:
                messagebox.showinfo(APP_NAME, "Add at least one video first.")
            return
        try:
            find_binary("ffmpeg")
            find_binary("ffprobe")
            output = Path(self.output_dir.get()).expanduser()
            output.mkdir(parents=True, exist_ok=True)
            if not output.is_dir():
                raise NotADirectoryError(output)
        except (OSError, RuntimeError) as exc:
            messagebox.showerror(APP_NAME, str(exc))
            return
        settings = EncodeSettings(
            codec="h265" if self.codec.get().startswith("H.265") else "h264",
            quality=int(round(self.quality.get())), preset=self.preset.get(),
        )
        files = list(self.files)
        self.cancel_event.clear()
        self.running = True
        self.start_button.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        self.events.put(("status", f"Starting {len(files)} conversion(s)…"))
        self.worker = threading.Thread(target=self._convert_batch, args=(files, output, settings), daemon=True)
        self.worker.start()

    def _convert_batch(self, files: list[Path], output: Path, settings: EncodeSettings) -> None:
        completed = 0
        results: list[tuple[Path, Path, int, int]] = []
        errors: list[str] = []
        ffmpeg, ffprobe = find_binary("ffmpeg"), find_binary("ffprobe")
        for index, source in enumerate(files, start=1):
            if self.cancel_event.is_set():
                break
            destination: Path | None = None
            try:
                if not source.is_file():
                    raise FileNotFoundError(source)
                duration = probe_duration(source, ffprobe)
                destination = output_path_for(source, output)
                command = build_ffmpeg_command(ffmpeg, source, destination, settings)
                before = source.stat().st_size
                self.events.put(("status", f"Converting {index}/{len(files)}: {source.name}"))
                self.events.put(("file_progress", index, len(files), 0.0, source.name))
                process = subprocess.Popen(
                    command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, bufsize=1,
                )
                self.current_process = process
                ffmpeg_messages: list[str] = []
                assert process.stdout is not None
                for line in process.stdout:
                    if self.cancel_event.is_set():
                        process.terminate()
                        break
                    if "=" not in line:
                        if line.strip():
                            ffmpeg_messages.append(line.strip())
                            ffmpeg_messages = ffmpeg_messages[-12:]
                        continue
                    key, value = line.strip().split("=", 1)
                    if key == "out_time_us":
                        seconds = int(value) / 1_000_000
                        self.events.put(("file_progress", index, len(files),
                                         min(100.0, seconds / duration * 100), source.name))
                return_code = process.wait()
                self.current_process = None
                if self.cancel_event.is_set():
                    if destination.exists():
                        destination.unlink()
                    break
                if return_code != 0:
                    detail = "\n".join(ffmpeg_messages[-6:])
                    message = f"FFmpeg exited with code {return_code}."
                    if detail:
                        message += f"\n{detail}"
                    raise RuntimeError(message)
                if not destination.exists() or destination.stat().st_size == 0:
                    raise RuntimeError("FFmpeg did not produce a valid output file.")
                after = destination.stat().st_size
                results.append((source, destination, before, after))
                completed += 1
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyError) as exc:
                if destination and destination.exists():
                    destination.unlink()
                errors.append(f"{source.name}: {exc}")
                self.events.put(("status", f"Failed: {source.name}"))
        self.events.put(("done", completed, len(files), results, errors, self.cancel_event.is_set()))

    def cancel(self) -> None:
        if not self.running:
            return
        self.cancel_event.set()
        process = self.current_process
        if process and process.poll() is None:
            process.terminate()
        self.cancel_button.configure(state="disabled")
        self.status.set("Cancellation requested…")

    def _poll_events(self) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "status":
                    self.status.set(event[1])
                elif kind == "file_progress":
                    index, total, percent, name = event[1:]
                    self.progress["value"] = ((index - 1) + percent / 100) / total * 100
                    self.progress_text.set(f"{index}/{total} — {name}: {percent:.1f}%")
                elif kind == "done":
                    completed, total, results, errors, cancelled = event[1:]
                    self.running = False
                    self.current_process = None
                    self.start_button.configure(state="normal")
                    self.cancel_button.configure(state="disabled")
                    lines = []
                    for src, dst, before, after in results:
                        change = (1 - after / before) * 100 if before else 0
                        lines.append(f"{src.name}: {format_bytes(before)} → {format_bytes(after)} ({change:+.1f}%)")
                    if completed == total:
                        self.progress["value"] = 100
                    self.progress_text.set(f"Finished {completed}/{total}")
                    status = f"Completed {completed} of {total} file(s)."
                    if cancelled:
                        status += " Cancelled by user."
                    if errors:
                        status += f" {len(errors)} failed."
                    self.status.set(status)
                    details = "\n".join(lines)
                    if errors:
                        details += "\n\nErrors:\n" + "\n".join(errors)
                    if details:
                        messagebox.showinfo(APP_NAME, details)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)

    def open_output(self) -> None:
        folder = Path(self.output_dir.get()).expanduser()
        folder.mkdir(parents=True, exist_ok=True)
        try:
            if os.name == "nt":
                os.startfile(folder)  # type: ignore[attr-defined]
            elif os.uname().sysname == "Darwin":
                subprocess.Popen(["open", str(folder)])
            else:
                subprocess.Popen(["xdg-open", str(folder)])
        except (OSError, subprocess.SubprocessError) as exc:
            messagebox.showerror(APP_NAME, f"Could not open folder: {exc}")

    def _on_close(self) -> None:
        if self.running:
            if not messagebox.askyesno(APP_NAME, "A conversion is running. Cancel and close?"):
                return
            self.cancel()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    VideoConverterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
