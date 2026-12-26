# VideoConverter — Product and Engineering Roadmap

Last reviewed: 2026-12-25

This roadmap is based on a source review of the current repository and a comparative review of HandBrake, Shutter Encoder, LosslessCut, Tdarr and VideoProc Converter AI. The detailed product-by-product findings and references are in [Competitive Research](COMPETITIVE_RESEARCH_2026-12-25.md). It is a proposal and prioritization document, not a claim that the features below are already implemented.

## Product positioning

VideoConverter should focus on a useful middle ground: a private, local-first video compressor/converter that is substantially easier to operate than a professional transcoding suite, while exposing optional advanced controls for experienced users. It should not try to become a full nonlinear video editor or an AI restoration suite.

There are two distinct product interfaces:

1. **Desktop:** a standalone Qt application for Linux, Windows and macOS. Qt WebEngine embeds the shared HTML/CSS/JavaScript frontend in the desktop window. The app starts the shared FastAPI API on a random loopback-only port and stops it when the window closes; it does not launch an external browser.
2. **Local Web:** the same frontend and FastAPI API served to an external browser on loopback, installed from source or Docker Compose. Docker is a deployment method for this edition only.

Both entry points now use the same frontend assets, API routes, validation, queue and FFmpeg engine. UI changes are shared rather than reimplemented in separate widget trees.

## Competitive review

| Product | Relevant strengths | Opportunity for VideoConverter |
|---|---|---|
| [HandBrake](https://handbrake.fr/) | Mature presets, batch queue, device-oriented output profiles and hardware encoder support. | Keep the default path simpler; offer advanced controls progressively. |
| [Shutter Encoder](https://www.shutterencoder.com/) | Broad codec/container support, remux and cut operations, analysis tools including VMAF, and many professional functions. | Surface only common tasks first; explain trade-offs in plain language. |
| [LosslessCut](https://losslesscut.app/docs/features) | Visual timeline, keyframe-aware lossless cutting, segments, remuxing and track operations. | Offer fast lossless trim/remux with explicit keyframe limitations, then accurate re-encoded trim. |
| [Tdarr](https://home.tdarr.io/docs/) | Folder watching, conditional workflows, CPU/GPU workers, plugin ecosystem and library automation. | Start with a simple folder watch and safe presets; defer distributed workers and plugin frameworks. |
| [VideoProc Converter AI](https://www.videoproc.com/video-converting-software/feature-video-compressor.htm) | Target-size/percentage-style compression UX, batch processing, hardware acceleration and paid AI enhancement. | Build a transparent, local, reproducible target-size workflow without paywalls or cloud processing. |

### Evidence-backed observations

- LosslessCut documents that stream-copy cuts are constrained by keyframes and may begin at the preceding keyframe; it also provides timeline/keyframe navigation, segments and remux operations. See [Features](https://losslesscut.app/docs/features) and [project README](https://github.com/mifi/lossless-cut).
- Tdarr describes conditional library transcoding, folder automation and CPU/GPU nodes/workers. This is a more complex library-management category than VideoConverter needs for its first automation milestone. See [What is Tdarr?](https://home.tdarr.io/docs/) and [Why Tdarr?](https://docs.tdarr.io/docs/welcome/why/).
- VideoProc describes a percentage-slider compressor, batch controls and hardware acceleration. Its AI restoration/upscaling functions are not a sensible initial scope for a focused open-source compressor. See [Video Compressor](https://www.videoproc.com/video-converting-software/feature-video-compressor.htm).
- Netflix VMAF is an objective perceptual-quality assessment toolkit, and FFmpeg can expose it when built with libvmaf. It is useful for comparing an encoded result with its source, but it is not a universal substitute for subjective visual review. See [Netflix VMAF](https://github.com/Netflix/vmaf).
- PySide6 is Qt's official Python binding and is offered under LGPLv3/GPLv3 or a commercial license. Distribution must include applicable notices and comply with the selected Qt licensing terms. See [Qt for Python licensing](https://doc.qt.io/qtforpython-6/) and [Qt LGPL overview](https://doc.qt.io/qtforpython-6/overviews/qtdoc-lgpl.html).

## Prioritized roadmap

### P0 — Release correctness and desktop parity

1. Complete native packaging for Linux DEB, Windows installer/portable and macOS DMG/ZIP, including Qt WebEngine resources and third-party license notices.
2. Keep the desktop and browser entry points on the same frontend and API; add regression tests whenever shared UI features change.
3. Verify that the desktop API binds only to loopback on a random port and is stopped when the window closes; no external browser is launched.
4. Test actual media conversion, trim duration, output format, output path, collision handling, cancellation and no source overwrite through the shared engine.
5. Install/upgrade the DEB on Ubuntu 24.04 and verify the desktop launcher, embedded frontend, WebEngine helper process, dependencies and absence of an external browser.

**Current status:** the shared Qt WebEngine shell and feature-parity smoke test pass locally. Cross-platform CI, final DEB installation/upgrade, package-size review and release publication remain acceptance gates.

### P1 — Smart Compression Engine

1. Replace the current file-size heuristic with **sample-based estimation**. Probe metadata, select multiple representative windows (including high-motion/complex scenes), encode short samples using candidate settings, and extrapolate a size interval.
2. Show estimate confidence and its assumptions. Never present an estimate as guaranteed; report actual output size and estimate error after conversion.
3. Add a target-size optimizer that searches a bounded set of bitrate/CRF candidates, respects minimum quality/bitrate limits and explains when the requested size is infeasible.
4. Add optional post-encode quality analysis (VMAF/SSIM/PSNR) when supported by the installed FFmpeg build. VMAF is full-reference analysis and should be optional because many distribution FFmpeg builds do not enable libvmaf.
5. Add a comparison view for source/output metadata, file size, bitrate, duration, resolution and representative before/after frames.

**Acceptance gate:** compare estimates against completed encodes over a published, reproducible test corpus. Report median and percentile error by codec/resolution/content class; do not claim a prediction accuracy target before measuring it.

### P1 — Encoding and format capabilities

1. Add AV1 only when the installed FFmpeg exposes a supported encoder (`libsvtav1`, `libaom-av1` or another explicitly detected implementation). Explain its CPU/time trade-off.
2. Add hardware encoder discovery for NVIDIA NVENC, Intel QSV, AMD AMF/VAAPI and Apple VideoToolbox. Detect availability at runtime; never show an encoder as available merely because the GPU vendor is present.
3. Keep software encoding as the predictable fallback. Make hardware acceleration opt-in/auto only after compatibility and quality tests on each platform.
4. Add audio/subtitle stream selection and metadata preservation controls with safe defaults.

### P1 — Editing without becoming a full video editor

1. Add a fast stream-copy trim/remux mode and label its keyframe-boundary limitation clearly.
2. Add a precise trim mode that re-encodes boundary frames or the selected interval when frame-accurate cuts are requested.
3. Add basic crop/resize, frame-rate limiting and audio bitrate controls only after the conversion model supports them consistently.
4. Defer multi-track editing, complex timeline composition and advanced color grading; those are outside the product's core promise.

### P2 — Reliability and automation

1. Persist the queue and completed job metadata locally; restore interrupted queues without automatically restarting expensive jobs.
2. Add optional folder watching with explicit input/output directories, filename collision rules and a dry-run/confirmation mode.
3. Add scheduled processing only after folder watching is reliable.
4. Add per-job diagnostic bundles with redacted paths where possible, FFmpeg version/command, exit code and concise error details.
5. Keep logs bounded with rotation and user-controlled retention.

### P2 — Distribution and discoverability

1. Maintain a Linux DEB for Ubuntu 24.04 x86_64; evaluate Flatpak and AppImage separately after Qt runtime/license packaging is stable.
2. Sign Windows installers and notarize macOS apps when signing credentials and release infrastructure are available.
3. Consider Linux ARM64, Windows ARM64 and macOS minimum-version support only after dedicated CI runners/build validation exist.
4. Maintain English and Persian repository landing pages, installation docs, screenshots, release notes, sitemap/metadata for a simple project website, and clear GitHub topics.
5. Publish reproducible benchmark data, supported codec/encoder matrices and package checksums.

### P3 — Explicitly deferred

- AI upscaling, denoising, frame interpolation and face restoration: large models, licensing, hardware requirements and quality evaluation would change the product scope.
- Distributed transcoding clusters, plugin marketplaces and server-side media libraries: Tdarr already targets this category; it is unnecessary complexity for the current desktop-first product.
- A Rust rewrite of the whole application: FFmpeg performs the expensive codec work. Rewriting the UI/orchestration in Rust is unlikely to materially improve encode speed and would add maintenance cost. Reconsider only if profiling identifies a Python bottleneck in orchestration or high-volume metadata processing.

## Benchmark protocol

Before making speed, compression or quality claims:

- Publish a small, redistributable or synthetic corpus covering low/high motion, animation, screen capture, talking head, grain/noise, 720p/1080p/4K and multiple frame rates.
- Record CPU/GPU model, OS, FFmpeg version/build configuration, encoder, preset, CRF/bitrate, resolution, frame rate, duration and audio settings.
- Measure wall-clock time, output bytes, effective bitrate, CPU/GPU utilization, peak memory and VMAF/SSIM where available.
- Compare CPU and hardware encoders at comparable quality targets, not merely at identical CRF numbers (CRF scales differ by encoder).
- Keep raw results and scripts in the repository; distinguish measured values from estimates.

## Architecture direction

- Keep FFmpeg/FFprobe as the media-processing engine.
- Extract reusable conversion/probe/estimate/queue logic into a UI-independent application service layer.
- Keep PySide6/Qt WebEngine as the desktop shell and FastAPI as the shared local API used by both desktop and browser entry points.
- Bundle only the Qt modules required by the WebEngine Widgets runtime; retain LGPL/Chromium notices and update the WebEngine pin for security fixes.
- Keep Docker scoped to the Web edition. It is useful for reproducible server dependencies, but it cannot grant arbitrary host filesystem access to a container; mounted paths must remain explicit.
- Avoid microservices and a Rust rewrite until profiling demonstrates a concrete bottleneck.

## Decision log

- 2026-12-25: Native desktop distribution is mandatory and distinct from the local Web entry point. The v0.4.0/v0.4.1 wrappers did not provide the required experience; v0.5.0 embeds the shared Web frontend in Qt WebEngine.
- 2026-12-25: Desktop/Web UI parity is implemented through one shared frontend and API; prioritize measurable sample-based compression before AI features or distributed automation.
