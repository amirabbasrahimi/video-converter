# VideoConverter Roadmap — v0.4.0

Decision date: 2026-12-24
Baseline: v0.3.0 local web edition
Implementation target: Web UI + shared FFmpeg core first. Desktop UI parity is explicitly deferred to a follow-up; Windows and Debian installers package the current native desktop UI.

## Approved for v0.4.0

Implementation status: RC.3 is the published baseline. The visual-trim, output-browser and diagnostics corrections described below are implemented only on the current local fix branch and await user acceptance; they are not published.

1. **Implemented:** MP4, MKV, MOV, AVI and WebM output with H.264/H.265/VP9 compatibility restrictions.
2. **Implemented in the local fix branch:** per-video visual trim editor with an in-browser player, seek preview, independent start/end timeline handles, selected-segment duration, per-file API ranges and FFmpeg trim integration. Browser-native preview is verified for MP4/H.264 and MKV/H.264.
3. **Implemented:** elapsed time, ETA after progress is stable, FPS/speed, actual output bytes, per-file and overall progress.
4. **Partially implemented:** show an explicitly approximate range and actual size. Current estimator uses input size, duration, trim range and codec heuristics; it is not yet based on stream-level bitrate metadata or sample encoding and must not be treated as a reliable prediction.
5. **Partially implemented:** numeric target-size input, audio/container overhead calculation, two-pass encoding and post-encode deviation warning. A resolution-aware feasible-range slider and preflight quality-degradation warning remain follow-up work; exact output bytes are not guaranteed.
6. **Implemented in the local fix branch:** collapsible Logs & Monitoring panel, browser JavaScript/API errors, HTTP 4xx/5xx request records, job lifecycle events, FFprobe stderr and FFmpeg failure excerpts, console plus rotating file logs, persistent Docker log mount and export. Logs do not include media contents.

## Packaging and deployment

- Debian package (.deb): **RC.3 built and install/offscreen-start smoke-tested** on Ubuntu 24.04 amd64. Upgrade/uninstall and arm64 remain unverified.
- Docker: RC.3 initially exposed a PyPI build dependency and output-folder permission issues. The local fix branch now builds from Ubuntu packages without PyPI, restricts the picker to writable `/output` mounts, persists diagnostics under `logs/`, and has passed Docker build, health, browser-folder and conversion smoke tests. Awaiting user acceptance; not published.
- Windows and Debian: **RC.3 published** with installer, portable ZIP, amd64 .deb and SHA256SUMS after Windows silent-install, Debian install/launch and Docker conversion jobs passed. This remains a prerelease; code signing and broader clean-machine validation remain outstanding.
- macOS native packages, signing/notarization and Apple Silicon/Intel verification: Coming Soon.
- Windows signed/verified public release and Docker multi-architecture publishing/security CI: Coming Soon.

## Architecture decision

Do not rewrite the application in Rust for v0.4.0. FFmpeg performs the expensive codec work, so a Rust rewrite is unlikely to materially improve encode time. It would add bindings, packaging, maintenance and cross-platform build complexity without measured evidence. Keep Python/FastAPI/PySide6 and the shared FFmpeg core. Reconsider Rust only if profiling identifies a Python-bound bottleneck or a specific native integration requirement.

## Scope boundaries

- Implement and validate the approved Web UI + shared-core capabilities first.
- Do not promise exact target output sizes; use two-pass bitrate targeting and report actual size.
- Do not claim universal codec/container compatibility; query/probe FFmpeg capabilities and validate combinations.
- Do not expose the local web service to LAN/Internet.
- No remote publishing, release tagging or destructive changes without separate authorization.
