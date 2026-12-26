# VideoConverter — Web UX and Diagnostics Correction

> Historical session report. Its statement that native desktop parity was incomplete was superseded by the v0.5.0 shared Qt WebEngine frontend. The local Docker service is being updated to the same v0.5.0 code.

Date: 2026-12-25
Status: Local implementation ready for Amir's acceptance testing. Not pushed to GitHub; no PR, tag, or Release created.

## User-reported defects

1. Trim was implemented as manually entered numeric timestamps, without a video player or visual timeline.
2. Docker output-folder browsing failed or offered inaccessible paths.
3. Logs & Monitoring did not capture enough useful errors to debug real failures.

## Repository and execution context

- Repository: `/home/amirabbas/Documents/Projects/VideoConverter`
- Branch: `fix/visual-trim-output-browser-diagnostics`
- Base commit before this work: `6f8df20`
- A local acceptance commit was created on the fix branch; the working tree is clean. No upstream push; do not assume this commit exists on GitHub.
- Local Web container: `video-converter-web`, image tag `video-converter-web:0.4.0`
- Current local URL: `http://127.0.0.1:8765`
- Docker Compose binds only to loopback. Input is read-only; output and logs are host-mounted.

## Implemented

### 1. Per-video visual trim

- Replaced global numeric trim fields with a per-file **Trim** action in the queue.
- Added a modal editor with an actual HTML video player, playback controls and seeking.
- Added independent start/end range handles on one timeline, live time readouts, selected-segment duration and reset/cancel/apply actions.
- Preview playback is constrained to the selected segment.
- Uses a local browser object URL; no preview upload is needed for formats the browser can decode.
- The selected range is stored independently for each queued file and sent as `trim_ranges`.
- Backend validates range count, numeric values, finite values, ordering and source duration; a small browser/ffprobe duration rounding tolerance is clamped.
- The same per-file trim is applied in quality/CRF and two-pass target-size mode.

### 2. Docker output destination and permissions

- Added `output_roots()` to distinguish writable output roots from read-only input mounts.
- In Docker, the folder picker exposes only configured writable output roots; default is `/output`. It no longer starts at the container's inaccessible home directory or offers the read-only `/input` mount as a destination.
- Directory responses include a writable flag; the UI disables folder selection for read-only directories and explains the restriction.
- Backend output validation uses the same writable-root policy as the browser.
- Docker Compose maps host `input/` read-only, `output/` writable and `logs/` writable.
- Host UID/GID mapping is retained. The app does not mount the entire host home directory; additional host destinations must be explicitly bind-mounted and added to `VIDEO_CONVERTER_OUTPUT_ROOTS`.

### 3. Logs & Monitoring

- Added file and console logging with rotating local logs (2 MiB per file, three backups).
- Docker logs persist on the host under `logs/application.log`, not the ephemeral job tmpfs.
- Request middleware records HTTP 4xx/5xx and mutation request timings, and logs unhandled request exceptions with request IDs.
- Browser `error` and `unhandledrejection` events are sent to a bounded local diagnostics endpoint.
- API and XHR failures report their status/detail to diagnostics.
- Job lifecycle, FFmpeg pass start/failure, and conversion errors are recorded.
- FFprobe/other external-tool stderr is now included in the logs when a subprocess raises.
- Logs endpoint reads active and rotated files; export endpoint downloads the combined log.
- Logs remain local; no media content is logged.

### 4. Docker build

- Dockerfile uses Ubuntu 24.04 packages for Python, FFmpeg, setuptools/wheel, FastAPI, Uvicorn and multipart.
- The local project is installed with `--no-build-isolation --no-deps`; Docker build no longer tries to fetch `setuptools` from PyPI.
- Web process starts with `python -m uvicorn`, avoiding reliance on a standalone executable lookup.
- CLI remains a separate Docker target.
- Compose retains non-root UID/GID, read-only root filesystem, dropped capabilities, no-new-privileges, bounded tmpfs and loopback-only publishing.

## Verification performed

### Passed

- `python -m compileall -q src tests`
- `node --check src/videoconverter/web/static/app.js`
- `docker compose -f docker-compose.web.yml config --quiet`
- `git diff --check`
- HTML ID check: no duplicate IDs; every static JS ID reference exists in the HTML.
- Core tests: `PYTHONPATH=src /usr/bin/python3 -m unittest discover -s tests -p 'test_video_converter.py' -v` — **12/12 passed**.
- Docker Web image build completed successfully using the Ubuntu APT dependency route.
- Container starts and reports Docker health `healthy`.
- `GET /api/health`: HTTP 200; reports `local_only=true`, `containerized=true`.
- `GET /api/directories`: starts at `/output`, reports writable=true, and exposes only the configured output root.
- Read-only `/input` is rejected as an output destination.
- Playwright browser E2E: output folder browse/selection and actual output write succeeded.
- Visual trim verified with MP4/H.264 and MKV/H.264 previews.
- Actual mouse dragging of the two timeline handles selected 0.5s–1.5s; displayed duration was 1.0s.
- Player playback stayed within the selected trim segment.
- Real FFmpeg conversion produced an output with ffprobe duration 1.0s.
- Two-file batch conversion applied independent ranges to each file; both outputs were 1.0s.
- Target-size two-pass conversion with a visual trim completed; ffprobe duration was 1.0s.
- Browser error reporting was visible in the Logs & Monitoring UI.
- Invalid input caused a failed job and FFprobe stderr (including the missing moov atom diagnostic) appeared in the persistent log.
- Logs survived container recreation and were readable from the UI.

### Not yet verified

- Full FastAPI TestClient suite in `tests/test_web.py`: new regression tests were added, but local execution was blocked because `httpx` is not installed. An isolated Docker attempt to install Ubuntu's `python3-httpx` stalled during APT index retrieval. Do not mark the TestClient suite as passed.
- Ruff lint was not run because Ruff is not installed in the current host environment.
- GitHub Actions/CI has not run on this branch because no push was authorized.
- Windows native UI, macOS, and non-Chromium browsers were not tested.

## Known limitations

- Video preview relies on browser-native codec/container support. MP4/H.264 and MKV/H.264 were verified in the local Chrome build. Some formats/codecs (for example unsupported HEVC profiles) may still fail browser preview even though FFmpeg can decode them; a server-side preview fallback is future work if needed.
- Docker folder browsing is intentionally restricted to writable mounted output locations, by default `/output`. It is not unrestricted host filesystem access.
- Native desktop UI has not been brought to parity with the new Web trim editor.
- Output-size estimation remains heuristic and target-size output is not byte-exact.

## Local acceptance instructions

The corrected local container is currently running. Open:

`http://127.0.0.1:8765`

Suggested manual checks:
1. Add an MP4 and an MKV; open **Trim** on each, preview, seek, drag both handles and apply different ranges.
2. Browse to `/output` and select a writable subfolder.
3. Convert both files in one batch and verify the output durations.
4. Open **Logs & Monitoring** and inspect the entries.
5. Try a deliberately invalid/unsupported source only if desired; the job error and diagnostics should be visible.

Status and logs:
```bash
cd ~/Documents/Projects/VideoConverter
docker compose -f docker-compose.web.yml ps
docker compose -f docker-compose.web.yml logs -f --tail=100
```

Stop:
```bash
docker compose -f docker-compose.web.yml down
```

## Publication boundary

Amir explicitly requested that GitHub publication happen only after he tests and approves this correction. Therefore:
- No push, pull request, tag, release, or GitHub Actions run was initiated for this fix.
- Keep this branch local until acceptance.
- After approval, run the full TestClient suite and Ruff, resolve failures, then push this branch and wait for CI before preparing a new release candidate.


## Final follow-up verification — 2026-12-25

- Trim readouts now display hundredths (e.g. `00:00.50`), and the full-video tolerance no longer discards small intentional trims. Range minimum-gap logic handles very short clips.
- Client diagnostic payload fields now have explicit Pydantic length limits.
- Latest source changes were copied into a fast local overlay image based on the already-built Ubuntu/FFmpeg/ Python APT runtime image, avoiding a second long dependency download. The production Dockerfile remains the reproducible Ubuntu APT-based build.
- Latest container is `healthy`; API health and `/api/directories` both return HTTP 200, with `/output` writable.
- Final Playwright acceptance passed with no application page errors: folder picker navigated to `/output/acceptance-test`; MKV/H.264 preview loaded; both handles were moved by mouse to 0.50s and 1.50s; player stopped at trim end and returned to trim start; FFmpeg output was exactly 1.0s; browser error appeared in Logs & Monitoring.
- `GET /api/logs/download` returned HTTP 200 with a combined 101-line text log containing browser, FFmpeg and FFprobe diagnostics.
- The full TestClient suite remains unrun for the previously recorded missing-httpx/network reason; do not mark it passed.


- A local acceptance commit was created on the fix branch; the working tree is clean. This commit remains local; do not push until Amir explicitly accepts the manual test.


## Session update — 2026-12-25: Cross-platform v0.4.0 release preparation

- Canonical repository retained at `/home/amirabbas/Documents/Projects/VideoConverter`. The duplicate `/home/amirabbas/Documents/Projects/video-converter-rc3` was inventoried and removed: its source/docs/media had no unique files; it was a detached RC3 snapshot with a stale Docker diff and local venv. Prior remote packaging branches were confirmed ancestors of main.
- Release target is stable `v0.4.0`; remote currently has only `v0.4.0-rc.3`. No final tag/release exists yet.
- Cross-platform release architecture: canonical feature-complete local Web UI packaged for Ubuntu/Linux, Windows x64 and macOS (arm64 + Intel). Optional PySide6 native GUI remains source-only because it is not feature-equivalent to the Web UI.
- Native non-Docker output browsing now spans filesystem roots/Windows drives and allows selection only of existing directories writable by the current user. Docker remains limited to explicit writable mounts.
- Added CRF/preset/codec/trim-aware heuristic output size range, per-file and aggregate UI updates, recommended MP4/H.264/Medium/CRF 23 defaults, accessible hover/focus tooltips, FFmpeg/FFprobe health detection and OS-specific state/cache directories.
- Reworked Debian packaging to install only the Web app, desktop launcher and APT-managed dependencies; built `dist/video-converter_0.4.0_all.deb`, inspected it, extracted it, imported it and ran a real trimmed conversion from the extracted package.
- Replaced Windows-only release workflow with unified Windows x64 installer/portable ZIP, Ubuntu 24.04 .deb, macOS arm64/Intel DMG+ZIP, Docker smoke test and SHA256SUMS. Windows/macOS use PyInstaller Web launcher; FFmpeg/FFprobe are separate platform prerequisites, not redistributed. macOS/Windows signing is not configured.
- Updated README, Installation, Release Notes, Roadmap, Third-party Notices and SECURITY docs. Added `run_web.py`, runtime-license collector and cross-platform release session report.
- Local passed: core tests 13/13; compileall; Node syntax; shell syntax; workflow YAML parse; Compose config; diff check; .deb build/extract/import/trimmed conversion; native local output selection and conversion outside project under /tmp; Playwright estimate/tooltip/folder/visual-trim conversion E2E; Docker output mount boundary.
- Local limitations: full FastAPI TestClient suite cannot run because httpx install is blocked by local package network access; Ruff unavailable. Both are required in GitHub CI. Windows/macOS build and clean .deb installation are pending GitHub Actions.
- Corrected Docker Web app remains running at http://127.0.0.1:8765.
- Full report: `docs/SESSION_2026-12-25_CROSS_PLATFORM_RELEASE_PREP.md`.
- Next gate: commit and push feature branch, open PR, run PR CI and release workflow_dispatch on branch (builds artifacts without publishing), resolve all failures, merge, then tag `v0.4.0` to publish the complete release. No final release/tag has been created.
