# Trim Reliability and Beginner-Friendly Compression UX — Implementation Plan

> **Amir runtime adaptation:** Execute inline using TDD and fresh verification. Preserve all existing uncommitted v0.5.0 work; do not commit, push, install, or publish as part of this task.

**Goal:** Make per-file visual trimming work for browser-incompatible source codecs/containers and make default compression choices understandable to non-expert users without removing expert controls.

**Architecture:** Keep the existing shared HTML/CSS/JS frontend and FastAPI/FFmpeg backend. Native browser preview remains the fast path; when it cannot decode a source, the local API probes its duration and creates a temporary Qt-compatible VP8/Opus WebM preview. Replace the always-visible codec/CRF-centric settings grid with outcome-oriented presets and a collapsed Advanced settings section.

**Tech Stack:** Vanilla JavaScript, HTML/CSS, FastAPI, FFmpeg/FFprobe, unittest + FastAPI TestClient, Playwright if available.

**Spec:** User acceptance feedback and screenshots in the current conversation.

## Global Constraints
- Preserve shared Desktop/Web frontend and all existing uncommitted v0.5.0 work.
- Never send video data outside the local machine; preview fallback is served only by the local API.
- Bound preview upload size, execution time, number of retained previews, and lifetime; always clean up temporary files.
- Keep H.264/MP4 as the compatibility-first default.
- Preserve per-file trim ranges and both CRF and two-pass target-size conversion behavior.
- Do not delete user data, install the DEB, commit, push, tag, or publish.

## Review Focus
- Browser cannot decode the source: fallback obtains authoritative duration and plays a proxy.
- Malformed/oversized uploads and FFprobe/FFmpeg failures: return bounded actionable errors and remove temporary files.
- Closing/reopening/removing a queued file: preview resources are released and stale responses cannot apply to another item.
- Very short clips and trims near exact start/end: selection remains valid and backend conversion uses the chosen interval.
- Advanced controls hidden by default: existing mode/codec/format/speed/CRF values remain accessible and serializable.

---

### Task 1: Codec-independent visual trim fallback

**Files:**
- Modify: `src/videoconverter/web/app.py`
- Modify: `src/videoconverter/web/static/app.js`
- Modify: `src/videoconverter/web/static/index.html`
- Modify: `src/videoconverter/web/static/styles.css`
- Test: `tests/test_trim_preview.py`

**Interfaces:**
- `POST /api/trim-preview`: multipart field `file`; returns `{id, duration, preview_url}`.
- `GET /api/trim-preview/{preview_id}`: serves a temporary VP8/Opus WebM preview.
- `DELETE /api/trim-preview/{preview_id}`: idempotently releases its temporary directory.
- Browser fallback occurs only after native preview metadata/decode fails; FFprobe duration is authoritative.

- [x] Write tests for a generated MKV upload returning positive duration and a playable H.264/MP4 preview, invalid media rejection, and cleanup.
- [x] Run the new tests and confirm they fail for the missing endpoint.
- [x] Implement bounded temporary preview storage, FFprobe probing, FFmpeg proxy generation, expiry/limit cleanup, and the three endpoints.
- [x] Implement JS fallback, authoritative duration, clear failure messaging, and cleanup on close/removal.
- [x] Run focused tests, then full tests and browser E2E with a browser-incompatible source codec/container.

### Task 2: Beginner-first compression settings

**Files:**
- Modify: `src/videoconverter/web/static/index.html`
- Modify: `src/videoconverter/web/static/app.js`
- Modify: `src/videoconverter/web/static/styles.css`
- Test: frontend behavior checks / Playwright acceptance; add unit-testable mapping helpers if practical.

**Interfaces:**
- Default view offers three outcome presets: Smaller file, Balanced (recommended), Higher quality.
- Preset selection maps to valid encoder settings; Balanced preserves compatibility-first MP4/H.264/medium/CRF 23 defaults.
- Advanced settings remain available in a collapsed disclosure and retain output format, codec, encoding speed, quality mode, target size, and CRF controls.
- Target-size mode exposes its target-size input only when selected; codec/container compatibility rules remain enforced.

- [x] Add browser acceptance checks for preset-to-encoder mapping and mode/codec compatibility.
- [x] Simplify default UI to plain-language presets and a concise estimated-size explanation.
- [x] Move technical controls into an Advanced settings disclosure without changing backend request fields.
- [x] Verify focus visibility, narrow viewport layout, preset mapping, advanced controls, and target-size mode.

## Final acceptance
- [x] Full unit/integration suite passes.
- [x] Real-browser E2E proves trim selection applies and produces expected output duration for a source the browser cannot natively decode.
- [x] Real-browser E2E verifies beginner presets, Advanced disclosure, target-size mode, and responsive layout.
- [x] Ruff, compileall, JavaScript syntax, Compose validation, and `git diff --check` pass.
- [x] Report changed files, exact test evidence, limitations, and remaining release gates.
