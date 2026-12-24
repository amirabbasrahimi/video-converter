from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from .core import (
    VIDEO_EXTENSIONS,
    EncodeSettings,
    build_ffmpeg_command,
    find_binary,
    output_path_for,
    probe_duration,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compress videos to MP4 with FFmpeg.")
    parser.add_argument("--input", "-i", action="append", required=True, help="Input video path; repeat for batch conversion.")
    parser.add_argument("--output-dir", "-o", default="/output", help="Output directory (default: /output).")
    parser.add_argument("--name", action="append", default=[], help="Output filename stem; applies to matching input order.")
    parser.add_argument("--codec", choices=("h264", "h265"), default="h264")
    parser.add_argument("--quality", type=int, default=23, help="CRF quality (lower is better).")
    parser.add_argument("--preset", default="medium", choices=("ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower", "veryslow"))
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        ffmpeg = find_binary("ffmpeg")
        ffprobe = find_binary("ffprobe")
        output_dir = Path(args.output_dir).expanduser().resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        reserved: set[Path] = set()
        for index, raw in enumerate(args.input):
            source = Path(raw).expanduser().resolve()
            if source.suffix.lower() not in VIDEO_EXTENSIONS:
                print(f"Warning: {source.name} has an uncommon extension; FFmpeg will attempt to read it.", file=sys.stderr)
            duration = probe_duration(source, ffprobe)
            name = args.name[index] if index < len(args.name) else ""
            destination = output_path_for(source, output_dir, name, reserved)
            reserved.add(destination.resolve())
            temporary = destination.with_name(f".{destination.stem}.partial.mp4")
            settings = EncodeSettings(args.codec, args.quality, args.preset)
            print(f"Converting: {source.name} ({duration:.1f}s) -> {destination.name}")
            try:
                subprocess.run(build_ffmpeg_command(ffmpeg, source, temporary, settings), check=True)
                if not temporary.is_file() or temporary.stat().st_size == 0:
                    raise RuntimeError("FFmpeg did not produce a valid MP4 file.")
                temporary.replace(destination)
            finally:
                if temporary.exists():
                    temporary.unlink()
            print(f"Saved: {destination} ({destination.stat().st_size:,} bytes)")
        return 0
    except (OSError, ValueError, RuntimeError, KeyError, subprocess.SubprocessError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
