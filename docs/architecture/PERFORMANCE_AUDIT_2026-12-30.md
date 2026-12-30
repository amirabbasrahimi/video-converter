# VideoConverter Performance and Packaging Audit

**Date:** 2026-12-30  
**Baseline:** v0.5.2 / Linux amd64 package  
**Repository base:** `origin/main` at `cce134f54ecaf47842ea932fc672447498d4029b`  
**Scope:** static architecture, package composition and available local toolchain. This is not a full runtime benchmark.

## Executive findings

1. The Linux desktop package is 147,948,946 bytes compressed and declares 433,092 KiB installed size.
2. The single largest bundled object is Qt WebEngine Core at 204,730,336 bytes. ICU data and WebEngine resource packs are also material.
3. FFmpeg and FFprobe are system dependencies, so replacing Python orchestration with Rust/C++ would not remove the main package payload or inherently accelerate encoding.
4. Python's desktop worker and Web worker launch native FFmpeg processes. The encode/decode work is performed by FFmpeg's native codecs; the Python layer manages jobs, arguments, progress, cancellation and filesystem operations.
5. Desktop and Web share the frontend and core command/probe functions, but have separate process lifecycle adapters. This is a more immediate maintainability target than a wholesale language rewrite.
6. Tauri is worth a controlled prototype because its system-WebView model can avoid bundling Qt WebEngine. It is not automatically a parity win: Windows WebView2, macOS WKWebView and Linux WebKitGTK differ and must be tested.
7. No reliable CPU/RAM/startup/conversion benchmark data was present in the inspected project artifacts. Performance percentage targets must not be claimed until measured.

## Package measurements

| Component | Measured size | Interpretation |
|---|---:|---|
| DEB archive | 147,948,946 bytes | About 141 MiB compressed |
| Debian Installed-Size | 433,092 KiB | About 423 MiB installed |
| Qt WebEngine Core | 204,730,336 bytes | Dominant single payload |
| ICU shared data | 32,035,480 bytes | Required internationalization data |
| `icudtl.dat` | 10,467,680 bytes | Chromium/ICU runtime data |
| WebEngine DevTools resources | 11,698,477 bytes | Candidate for investigation, not safe to delete without runtime proof |
| Qt GUI library | 11,830,936 bytes | Core UI dependency |
| Python shared runtime | 5,837,024 bytes | Small relative to WebEngine |
| Main executable | 5,687,360 bytes | Small relative to WebEngine |

The extracted `/opt/video-converter/_internal` directory is approximately 417 MiB. The package already has a custom PyInstaller hook and pruning script to remove unused optional Qt modules/plugins; therefore a generic “remove unused Qt modules” recommendation is insufficient. Every further removal must be dependency- and smoke-test-driven.

## Code-path observations

- `src/videoconverter/core.py` builds FFmpeg commands and invokes FFprobe for duration metadata.
- `src/videoconverter/worker.py` uses a Qt `QThread` and `subprocess.Popen` for desktop jobs; it reads FFmpeg progress and supports cancellation.
- `src/videoconverter/web/app.py` uses asyncio tasks/subprocesses for Web jobs and shares the core command/probe helpers.
- `src/videoconverter/desktop.py` embeds the shared frontend in `QWebEngineView` and runs the local API in a loopback-only process.
- The package declares system `ffmpeg` as a dependency; FFmpeg is not the largest bundled component.

This means Rust/C++ could improve orchestration only if measurements show meaningful overhead in the Python job/API layer. It cannot make the selected FFmpeg encoder faster merely by changing the language that launches the FFmpeg process.

## Initial FFmpeg pipeline benchmark

A deterministic synthetic 1280x720, 30 fps, 12-second H.264/AAC source was generated locally (11,418,818 bytes). The existing `build_ffmpeg_command` function from `src/videoconverter/core.py` was used with H.264/libx264, CRF 23, preset `medium`, and trim range 2.0–10.0 seconds. Three sequential conversions produced the same 8.000-second output (3,106,917 bytes each). Wall times were 1.780 s, 1.831 s and 1.552 s; median 1.780 s.

This validates that the existing shared command builder and FFmpeg path can perform the tested trim/encode operation on this host. It is not a Rust-vs-Python comparison, not a GUI/preview benchmark, and not a representative real-world quality benchmark. The synthetic input and output were temporary and removed after the run.

Host: Intel Core i7-10750H (6 cores / 12 threads), x86_64; FFmpeg 6.1.1. FFmpeg listed `libx264`, `h264_nvenc`, `h264_qsv` and `h264_vaapi`; encoder presence alone does not establish that the corresponding GPU/driver path works. Hardware-acceleration testing remains open.

## Current limitations of this audit

- Rust/Cargo are not installed on the workstation; no Rust prototype was built.
- `pytest` is unavailable in `.venv`, `.venv-web` and `.venv-desktop`; the automated test suite could not be rerun in this audit. No dependency was installed as part of the read-only audit.
- No controlled cold/warm startup, idle RSS, peak RSS, CPU utilization, encode wall-time or output-quality benchmark was executed.
- Local build folders and virtual environments are large (`build` 467M, `dist` 706M, `.venv-desktop` 758M, `.venv-web` 38M, `.venv` 26M). These are development workspace footprints, not the end-user installed footprint. They were not deleted or modified.
- The local release worktree was on `ops/publish-verified-release-artifacts`, while `origin/main` had advanced to `cce134f`; this audit was isolated in a separate worktree based on `origin/main`.

## Prioritized action plan

### P0 — Establish reproducible baseline

1. Add a benchmark corpus with redistributable/synthetic clips: low motion, high motion, grain/noise, animation, screen recording, talking head, 720p, 1080p and 4K.
2. Record CPU/GPU, OS, FFmpeg version/build flags, encoder, preset, CRF/bitrate, input/output bytes, wall time, peak RSS, CPU/GPU utilization, and VMAF/SSIM where available.
3. Measure desktop cold/warm startup, idle RSS and preview initialization on each target platform.
4. Add a benchmark report artifact to CI; do not use noisy timing thresholds as ordinary unit-test gates.

### P1 — Improve current architecture without a rewrite

1. Extract a common application/job service layer used by both desktop and Web adapters; keep platform-specific UI/process integration thin.
2. Audit upload and preview I/O for bounded memory usage and temporary-file cleanup.
3. Audit job concurrency and resource limits; enforce a bounded queue/concurrency policy rather than allowing unbounded FFmpeg processes.
4. Audit FFmpeg progress parsing, process termination, child-process cleanup and atomic output promotion.
5. Inspect WebEngine DevTools resources and other large resources; remove only if runtime smoke tests prove they are not required.
6. Add dependency/license SBOM generation and a Qt WebEngine Chromium security-update check to release CI.

### P2 — Isolated Tauri proof of concept

Build a non-production Linux amd64 prototype using the same frontend and API contract. Compare package size, installed dependencies, startup, idle memory, preview stability and trim/convert parity against the current Qt shell. Continue to Windows/macOS only if Linux results justify it. Do not migrate production before cross-platform parity passes.

### P3 — Conditional Rust/C++ modules

Use Rust for a measured orchestration or systems bottleneck, not for encoding itself. Use C++ only for direct libav API integration, a Qt-native UI, or a specific GPU/native feature. Keep FFmpeg as the media engine.

## Decision summary

**Retain Python + FFmpeg + Qt WebEngine for the v0.5.x maintenance line.** The next justified investigation is a Tauri desktop-shell proof of concept driven by the measured Qt WebEngine footprint. No Rust/C++ rewrite is justified by current evidence. Preserve the existing release and add measured performance gates before selecting a migration path.
