# VideoConverter Roadmap — v0.4.0

Decision date: 2026-12-24
Baseline: v0.3.0 local web edition
Implementation target: Web UI + shared FFmpeg core first. Desktop UI parity is explicitly deferred to a follow-up; Windows and Debian installers package the current native desktop UI.

## Approved for v0.4.0

Implementation status at RC.3: core Web workflows and packaging are implemented and hosted-smoke-tested; the remaining gaps below are explicitly deferred.

1. **Implemented:** MP4, MKV, MOV, AVI and WebM output with H.264/H.265/VP9 compatibility restrictions.
2. **Implemented:** trim start/end controls, validation against probed source duration, and FFmpeg seek/trim integration. A separate duration preview is not yet implemented.
3. **Implemented:** elapsed time, ETA after progress is stable, FPS/speed, actual output bytes, per-file and overall progress.
4. **Partially implemented:** show an explicitly approximate range and actual size. Current estimator uses input size, duration, trim range and codec heuristics; it is not yet based on stream-level bitrate metadata or sample encoding and must not be treated as a reliable prediction.
5. **Partially implemented:** numeric target-size input, audio/container overhead calculation, two-pass encoding and post-encode deviation warning. A resolution-aware feasible-range slider and preflight quality-degradation warning remain follow-up work; exact output bytes are not guaranteed.
6. **Implemented:** collapsible Logs & Monitoring panel, timestamped job events and FFmpeg error excerpts, encoder progress metrics, exportable logs and bounded rotating local storage. Logs do not include media contents.

## Packaging and deployment

- Debian package (.deb): **RC.3 built and install/offscreen-start smoke-tested** on Ubuntu 24.04 amd64. Upgrade/uninstall and arm64 remain unverified.
- Docker: **RC.3 Web target built and exercised** with loopback-only publishing, explicit read-only input/writable output mounts, non-root execution, dropped capabilities, read-only root filesystem, bounded temporary storage and configurable allowed roots. CLI remains the default target. Docker is optional.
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
