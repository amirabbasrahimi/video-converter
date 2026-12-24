# VideoConverter

A lightweight desktop video compressor for Linux, Windows and macOS. It converts FFmpeg-supported video inputs to MP4 using H.264 or H.265, with adjustable quality and encoding speed.

## Features

- Batch conversion of common video formats supported by FFmpeg.
- MP4 output with H.264 (compatibility) or H.265 (smaller files).
- CRF quality control and encoder preset selection.
- Progress reporting, cancellation and per-file error reporting.
- Preserves the first video stream, optional audio streams and container metadata.
- Avoids overwriting existing output files.

## Requirements

- Python 3.10+
- FFmpeg and FFprobe installed and available on PATH.
- Tkinter (usually included with standard Python installations; on some Linux distributions it is a separate OS package).

Ubuntu/Debian:

~~~bash
sudo apt update
sudo apt install ffmpeg python3-tk
~~~

Fedora:

~~~bash
sudo dnf install ffmpeg python3-tkinter
~~~

Windows: install an FFmpeg build and add its bin directory to PATH. Install Python with Tcl/Tk support.

macOS (Homebrew):

~~~bash
brew install ffmpeg python-tk
~~~

## Run

No Python packages are required:

~~~bash
python3 video_converter.py
~~~

Choose input videos, output folder, codec, quality and preset, then select **Start compression**.

## Quality guidance

CRF is a quality target, not a target file size. Lower values retain more detail and produce larger files; higher values produce smaller files with more visible degradation. A reasonable starting point is:

| Codec | Suggested CRF | Notes |
|---|---:|---|
| H.264 | 23 | Broad device compatibility |
| H.265 / HEVC | 28 | Often smaller, slower, less universally supported |

The medium preset balances speed and compression. slow or slower can reduce file size at the cost of longer encoding time. Actual output size depends on source content, resolution, frame rate and noise.

The app converts video and audio streams to H.264/H.265 and AAC. It does not promise visually lossless output. Compare the result before deleting the original. HDR, unusual multi-angle layouts, subtitles, attachments, chapters and uncommon audio layouts may not be preserved exactly.

## Tests

~~~bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q video_converter.py tests
~~~

## License

MIT. See LICENSE.
