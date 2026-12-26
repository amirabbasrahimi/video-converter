# VideoConverter — Trim Reliability and Beginner-Friendly Compression UX

Date: 2026-12-25
Branch: `feat/unified-ui-v0.5.0`
Status: Local implementation and acceptance tests passed. Not committed, pushed, tagged, or released.

## User acceptance feedback

Amir reported that Visual Trim did not work and that the compression settings exposed too much technical terminology for non-expert users.

The screenshots showed a trim editor with a zero duration and disabled Apply button, plus a browser warning that the source container/codec could not be previewed.

## Root cause

The previous Trim implementation relied entirely on the browser's native video element:
- The browser was the sole source of duration metadata.
- The original file was used directly as the preview source.
- When the browser could not parse or decode the source codec/container, no duration was available and no fallback path existed.

FFmpeg could still process the original file, so this was a preview/metadata limitation rather than a conversion-engine limitation.

## Implemented

### 1. Codec-independent Visual Trim fallback

Added local API endpoints:
- `POST /api/trim-preview`: accepts the selected source file, probes its authoritative duration with FFprobe, and generates a temporary browser-compatible VP8/Opus WebM preview using FFmpeg.
- `GET /api/trim-preview/{id}`: serves the temporary preview with byte-range support through FileResponse.
- `DELETE /api/trim-preview/{id}`: removes the preview and its temporary directory; deletion is idempotent.

Behavior:
- Browser-native preview remains the fast path.
- If native metadata/decode fails, the client uploads the file only to the local VideoConverter API and uses the generated H.264 preview.
- FFprobe duration is used as the authoritative trim timeline.
- The original queued file remains the input for final conversion; the preview is never used as conversion input.
- Preview is deleted when the dialog closes/applies/cancels.
- Maximum active previews: 3; lifetime: 30 minutes; per-preview upload limit defaults to the lower of the regular upload limit and 5 GiB (Docker inherits its 1 GiB upload limit); FFmpeg preview timeout: 180 seconds.
- Failed/invalid/oversized uploads remove partial temporary files and return bounded errors.

### 2. Beginner-first compression UX

Replaced the always-visible technical settings grid with three outcome-oriented profiles:
- **Smaller file**: H.264 CRF 28, H.265 CRF 34, VP9 CRF 40.
- **Balanced (recommended)**: H.264 CRF 23, H.265 CRF 28, VP9 CRF 32.
- **Higher quality**: H.264 CRF 19, H.265 CRF 22, VP9 CRF 26.

The profiles keep encoder speed at medium and preserve the compatibility-first MP4/H.264 default. Advanced settings are collapsed by default and retain output format, codec, encoding speed, quality mode, target size and the exact quality slider. Changing advanced quality/speed marks the profile as Custom. Codec changes update valid CRF ranges (H.264 18–30, H.265 18–51, VP9 0–63). Target-size mode continues to use the existing two-pass backend.

Responsive styling and keyboard focus indication were added for the profile cards.

## Verification evidence

### Automated
- Ruff: passed.
- Full unittest suite: **36/36 passed**.
- Python compileall: passed.
- JavaScript `node --check`: passed.
- Docker Compose config validation: passed.
- `git diff --check`: passed.
- Desktop Qt WebEngine smoke test passed; it loaded the same shared frontend and API.

Trim-preview API tests cover:
- FFV1/MKV source converted to VP8/Opus WebM preview.
- FFprobe duration returned correctly.
- Preview GET, explicit cleanup, and idempotent deletion.
- Invalid media rejection.
- Unsupported extension rejection.
- Upload size limit and partial-file cleanup.

### Real browser acceptance (Google Chrome + Playwright)
- Loaded an FFV1/MKV source that the browser could not natively decode.
- The client correctly invoked the local preview fallback.
- FFprobe duration displayed as 3.00 seconds.
- Selected 0.50s–1.50s and applied the trim.
- Actual FFmpeg output completed and FFprobe confirmed exactly **1.00 second**.
- Advanced settings disclosure and target-size visibility worked.
- Compression profile mapping verified: H.264 Smaller 28 / Balanced 23 / Higher 19; H.265 Balanced 28; H.265 quality maximum 51.
- At 390px viewport width, no horizontal document overflow.
- Temporary preview was deleted after Apply; Docker reported zero retained preview directories after acceptance.

### Docker Web
- Rebuilt `video-converter-web:0.5.0` from the current source.
- Recreated only the Web container with `docker compose up -d --no-deps`; no volumes were removed.
- Health check: HTTP 200, `status=ok`, `ffmpeg_available=true`, `ffprobe_available=true`.
- Container status: healthy.
- Browser E2E ran against `http://127.0.0.1:8765`; real trim conversion produced a 1.00-second MP4.
- Input/output/log bind mounts were preserved. Acceptance output and temporary test files were removed afterward.

## Linux installer candidate

Built an isolated native PyInstaller bundle and Debian package without overwriting the previous `dist/VideoConverter`, `build/deb-root`, or `dist/video-converter_0.5.0_amd64.deb` artifacts.

- Candidate: `dist/video-converter_0.5.0+trimfix.1_amd64.deb`
- Debian package version: `0.5.0+trimfix.1` (local validation candidate; application code version remains 0.5.0)
- Size: 148,050,160 bytes (about 142 MiB)
- SHA256: `c9f10d2b50e92fe7410a89b7affa530ca15b78a5e861221c7f0508f036b9d67f`
- `dpkg-deb --info`: passed.
- Extracted package integrity checks: passed (binary, shared frontend assets, executable QtWebEngineProcess present).
- Frozen executable smoke test: passed; shared UI loaded and local API/FFmpeg/FFprobe checks passed.

The candidate has **not** been installed. The user previously cancelled the privileged installation call and explicitly asked not to rerun that call unless asked again. Final `dpkg-query` check reported the currently installed package as `0.5.0`; this session did not change that installed package.

## Current state and publication boundary

- The shared source tree and local Docker Web image contain these changes.
- The native Qt Desktop candidate package is built and smoke-tested; Windows and macOS artifacts have not been rebuilt in this session.
- The repository already contained substantial uncommitted v0.5.0 packaging/release work before this session. Those changes were preserved.
- No commit, push, PR, tag, GitHub Release, DEB installation, or OS-level package cleanup was performed.
- The previously installed DEB remains unchanged until the candidate is explicitly installed.

## Next gates

1. Obtain explicit user instruction before installing the Linux candidate.
2. Rebuild Windows/macOS packages from the same shared source and run platform CI.
3. Inspect all release artifacts and logs.
4. Only then proceed with the already-defined release approval/publication gates.
