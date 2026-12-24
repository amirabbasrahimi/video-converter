# VideoConverter — Handoff

Date: 2026-12-24

## Current state
The initial MVP is implemented in:
 /home/amirabbas/Documents/Projects/VideoConverter

Public GitHub repository:
https://github.com/amirabbasrahimi/video-converter

Branch: main

Latest known implementation commit before this handoff document: e630f24.

## Run
Requirements: Python 3.10+, Tkinter, FFmpeg and FFprobe on PATH.

~~~bash
cd /home/amirabbas/Documents/Projects/VideoConverter
python3 video_converter.py
~~~

## Verify
~~~bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q video_converter.py tests
~~~

GitHub Actions runs Ruff, unit tests and compileall on pushes and pull requests to main.

## Implemented behavior
- Batch input selection and MP4 output.
- H.264 default and optional H.265.
- CRF quality and encoder preset selection.
- AAC audio encoding, progress reporting and cancellation.
- No overwrite of original inputs; collision-safe output filenames.
- MIT license and contributor/security documentation.

## Important boundaries
- FFmpeg-supported input containers/codecs are accepted; the UI's extension filter is only a convenience, and All files can be selected.
- H.264 is the compatibility default. H.265 can reduce size but may take longer and may not play on all devices.
- CRF does not guarantee a specific output size or imperceptible quality loss.
- Subtitles, chapters, attachments, HDR metadata and unusual stream layouts are not guaranteed to be preserved.
- Do not delete source videos automatically.

## Next action
Test the app on several real videos, inspect output quality and compatibility, then address any reproducible defects before adding installers or advanced features.

See docs/DEVELOPMENT_LOG.md for the detailed session record.
