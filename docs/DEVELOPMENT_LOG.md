# VideoConverter — Development Log

## Session: 2026-12-24

### Goal
Create a lightweight, open-source desktop application that accepts common video formats supported by FFmpeg and compresses them to MP4 without unnecessary visual quality loss.

### Environment
- Host: amirabbas-legion (Ubuntu/Linux)
- Project: /home/amirabbas/Documents/Projects/VideoConverter
- Python: 3.11.9
- FFmpeg / FFprobe: available on PATH
- Tkinter: 8.6
- Encoders confirmed: libx264 and libx265
- GitHub repository: https://github.com/amirabbasrahimi/video-converter
- Visibility: Public
- Default branch: main

### Implemented
- Tkinter desktop UI with batch file selection and output folder selection.
- FFmpeg-backed MP4 conversion.
- H.264 default (CRF 23) and optional H.265.
- CRF and encoding preset controls.
- AAC audio encoding, first video stream and optional audio streams mapped, container metadata copied.
- Per-file progress, batch status, cancellation and error reporting.
- Output collision protection; original source is not overwritten.
- README, MIT license, contributing and security guidance.
- GitHub Actions CI for Ruff lint, unit tests and Python compilation.
- Tests for FFmpeg command generation, codec/quality validation, output naming and byte formatting.

### Verification evidence
- Python unit tests: 5 passed.
- Python compileall: passed.
- Tkinter UI initialization smoke test: passed on the Linux desktop session.
- Synthetic 3-second MKV with video and audio converted to MP4 using H.264/AAC; FFprobe confirmed H.264 320x240 video and AAC audio. Temporary test media was stored outside the repository and removed with its temporary directory.
- GitHub Actions run 51640263092: passed (lint, tests, compile).
- GitHub Actions run 51640113198: initial failure due Ruff findings; fixed in commit bfb7407.
- GitHub Actions run 51640347391: passed after updating Actions versions to Node 24-compatible releases.
- GitHub Actions run 51640645100: failed on a Ruff integer-cast rule after the slider variable changed to DoubleVar; corrected in e86d65e.
- GitHub Actions run 51640742443: passed after the final quality-slider correction (Ruff, unit tests, compile).
- UI follow-up: changed the quality control to DoubleVar with integer snapping and supplied the file-dialog video filters as a Tcl pattern list.
- Local Ruff installation was not possible because the host package index connection failed; Ruff was executed successfully by GitHub Actions.
- Git status was clean after the final code push; documentation updates are being committed with this revision.

### Git history
- 58e3486 — feat: add desktop video compression app
- bfb7407 — fix: satisfy CI lint checks
- e630f24 — ci: update GitHub Actions to Node 24 releases
- 0b43397 — fix: handle quality slider and file filters correctly
- e86d65e — fix: satisfy slider lint rule

### Known limitations / follow-up
- CRF is quality-based, not a guaranteed target file size.
- H.265 may be slower and less compatible than H.264.
- Subtitles, attachments, chapters, HDR characteristics and unusual stream layouts are not guaranteed to survive conversion.
- Current UI has no target-size mode, drag-and-drop, thumbnail preview, hardware encoder selection or packaged installer.
- Real-world user media testing and visual comparison are still required.
- Local host could not install Ruff due network/proxy failure; hosted CI is the lint authority for this session.

### Next priorities
1. Test with representative user videos from different containers, resolutions, frame rates and audio layouts.
2. Compare H.264 and H.265 size/quality/time on the same samples.
3. Improve error presentation and add integration tests for cancellation and malformed inputs.
4. Consider packaging (PyInstaller) only after the behavior stabilizes.
