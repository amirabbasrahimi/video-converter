# VideoConverter — Handoff

Date: 2026-12-24

## Current state
Version 0.3.0 source changes are implemented locally in:
 /home/amirabbas/Documents/Projects/VideoConverter

Public GitHub repository:
https://github.com/amirabbasrahimi/video-converter

Branch: main. The v0.3.0 web edition and installer correction are local changes and are not pushed to GitHub. Do not assume they are present in the public repository.

## Version 0.3.0 scope
- Retains the PySide6 desktop app and headless FFmpeg CLI/Docker flow from v0.2.
- Adds a local browser UI backed by FastAPI/Uvicorn and shared FFmpeg core.
- Responsive dark interface with drag/drop, multiple file selection, editable output names, output-folder browser, H.264/H.265, CRF/preset settings, upload and conversion progress, cancellation and open-output-folder action.
- Web server binds only to loopback (default 127.0.0.1:8765), validates Host/Origin, adds security headers, disables API docs, and does not enable CORS.
- Output directory browsing is restricted to the user's home and mounted media/data roots (Windows drive roots and macOS /Volumes are included).
- Uploaded files are staged under ~/.cache/video-converter/web-jobs and removed after the job ends. Converted outputs remain in the selected output directory.
- Per-file upload limit defaults to 50 GiB, total queue limit 100 GiB, and queue maximum 100 files; values are configurable through environment variables.
- Linux install-web.sh creates .venv-web and a VideoConverter Web application-menu launcher. run-web.sh starts the local server.
- Corrected escaped shell variable references in install-desktop.sh, which previously caused the false "Python 3 is required" error even when Python 3 existed.
- Project version, Docker Compose image tag and Windows installer version updated to 0.3.0.
- macOS native desktop packaging/signing remains Coming soon. The browser edition is Python-based and can run on Windows/macOS after installing its web extra.

## Linux web installation
Normal pip mode:
~~~bash
./install-web.sh
./run-web.sh
~~~

If PyPI is unreachable, install Ubuntu's system packages and use the system Python:
~~~bash
sudo apt install python3-fastapi python3-uvicorn python3-multipart
VIDEO_CONVERTER_USE_SYSTEM_PACKAGES=1 PYTHON_BIN=/usr/bin/python3 ./install-web.sh
~~~

Default URL: http://127.0.0.1:8765
Keep the terminal open; Ctrl+C stops the server. Custom port: ./run-web.sh --port 8766.

## Linux desktop installation
~~~bash
sudo apt install ffmpeg python3-venv
./install-desktop.sh
~~~
The corrected script now expands BASH_SOURCE, PYTHON_BIN, XDG_DATA_HOME and HOME correctly. It still needs an actual run; PySide6 download may fail if the host's PyPI proxy remains blocked.

## Web development
- Optional dependencies: fastapi>=0.101,<1, uvicorn>=0.27,<1, python-multipart>=0.0.9.
- Test dependency: httpx>=0.27.
- Install development dependencies: pip install -e ".[gui,web,build,test]".
- Run web mode: python -m videoconverter --web [--port 8765].
- Static assets live in src/videoconverter/web/static and are included as package data.
- Tests: tests/test_web.py includes host/origin checks, directory restrictions, and a real FFmpeg upload/conversion smoke test.

## Verification status for v0.3 changes
- Python compileall passed under Python 3.11.9 and system Python 3.12.3.
- JavaScript syntax check (node --check) passed.
- Shell syntax checks for install-desktop.sh, install-web.sh and run-web.sh passed.
- pyproject TOML parsed; v0.3.0 metadata and web entry point are present.\n- A 0.3.0 wheel was built locally and inspected; web/app.py plus all frontend static assets are packaged.
- No external font/CDN dependencies remain in the web UI.
- FastAPI/uvicorn/multipart are not installed on the development host. A local pip install attempt was blocked/stalled by the configured package-index/proxy and was stopped. Therefore local API/FFmpeg integration tests and rendered browser inspection have not yet been executed.
- New GitHub CI and Windows workflow include the web/test extras and FFmpeg; they have not been run for this uncommitted local revision.
- Existing v0.2 CI evidence remains historical and does not validate v0.3.

## Important boundaries
- Never bind the web server to 0.0.0.0 or expose it to LAN/Internet. It intentionally has no user authentication because it is loopback-only.
- Do not put the service behind a reverse proxy.
- Web uploads are copied locally into a private temporary directory; no cloud transfer occurs. Ensure adequate free disk space before uploading large videos.
- The web browser's local folder browser is limited to home and mounted roots; it is not an unrestricted filesystem browser.
- Windows v0.3 installer and portable packages still need a new build and clean-machine verification.
- Binary redistribution still requires FFmpeg/Qt licensing and notice review.

## Next steps
1. Install web dependencies on Ubuntu (pip or the documented apt fallback), then run install-web.sh and run-web.sh.
2. Open http://127.0.0.1:8765 and visually test file selection, folder browsing, upload, conversion, cancellation and output-folder opening.
3. Run unittest discovery and Ruff once dependencies are installed; fix any issues.
4. After local runtime/API tests pass, obtain approval before pushing the public repository.
5. Build and test Windows v0.3 artifacts; then continue macOS packaging/signing work.

## Git revision

Local commit: ecb3c8a — feat: add local web interface and fix Linux installer. The commit is on main and has not been pushed to origin.


## User-approved v0.4.0 roadmap (2026-12-24)

See docs/ROADMAP_v0.4.0.md. Approved capabilities: output container selection, trim start/end, elapsed time and ETA, output-size estimation, target-size mode with feasibility bounds/two-pass encoding, and local Logs & Monitoring. A Debian amd64 package for Ubuntu 24.04 is also approved for implementation and clean-VM verification.

Docker status clarified: the existing Dockerfile/Compose support headless CLI only; the Web edition is not containerized. Windows installer and portable ZIP build definitions already exist in GitHub Actions, but successful current artifacts and clean-Windows installation are not yet verified. macOS native packaging/signing, Dockerized Web mode, and verified public Windows release remain Coming Soon.

Rust rewrite is not approved or recommended for v0.4.0; retain the shared Python/FFmpeg architecture and reconsider only after profiling.

The user supplied a screenshot showing one successful local conversion: MKV 214 MB to MP4 114 MB, with the completed state visible. This is user-provided runtime evidence for that conversion, not a substitute for automated regression tests.


## Docker Web and installation documentation — 2026-12-24

- User approved Docker as an optional deployment mode from the start of v0.4; native desktop remains the standard desktop path.
- Added multi-target Dockerfile: CLI remains the default target; optional Web target installs FastAPI/Uvicorn and FFmpeg.
- Added Docker Compose Web service with loopback-only host binding, host UID/GID mapping, read-only input mount, writable output mount, read-only root filesystem, tmpfs job staging, no-new-privileges and dropped capabilities. Default Web upload caps are 1 GiB per file / 1.5 GiB total.
- Added configurable allowed filesystem roots and container-aware health metadata; host file-manager open action is disabled in Docker mode.
- Added docs/INSTALLATION.md and linked it from README. Guide documents native Linux, local Web, Docker Web/CLI, Windows workflow artifact download, usage, troubleshooting and security.
- Updated v0.4 roadmap. Validation status must be refreshed after Docker build and runtime tests.


## Verification update — 2026-12-24

- Docker Engine 29.10.2 and Compose v5.8.1 are available on the development host.
- `docker compose -f docker-compose.web.yml config --quiet` passed after adding host UID/GID mapping and healthcheck.
- `python3 -m compileall -q src tests` passed.
- `python -m unittest tests.test_video_converter -v`: 8/8 core tests passed.
- Full suite is not green/complete in this environment: `PySide6` is missing for GUI tests and `httpx` is missing for FastAPI TestClient tests. Ruff is also not installed.
- Docker image build was started but interrupted after Debian package downloads progressed very slowly; no image or live-container smoke test was produced. Do not mark Docker Web as build-verified yet.
- The GitHub branch was pushed; latest follow-up changes to Compose UID/GID mapping and guide commands are being committed/pushed next.


## v0.4.0-rc.1 preparation — 2026-12-24

- User approved preparing the next testable version and requested a GitHub Release with a visible version and three downloads: Windows installer, Windows portable ZIP, Ubuntu 24.04 amd64 .deb.
- Created branch `feat/v0.4-release-packaging` from the previously pushed v0.4 processing branch.
- Bumped package/app/installer version to 0.4.0.
- Added `.github/workflows/release.yml`: Windows build + silent installer/portable archive checks; Ubuntu 24.04 PyInstaller + .deb build and offscreen install/launch smoke test; Docker Web build + real upload/trim/two-pass conversion smoke test; gated GitHub Release publishing with SHA256SUMS and prerelease detection.
- Changed legacy Windows package workflow to manual validation only, avoiding duplicate tag builds.
- Added `scripts/build-deb.sh` for amd64 Debian packaging, desktop entry, icon, launcher and explicit runtime dependencies. The package uses system FFmpeg via apt dependency rather than redistributing a second Linux FFmpeg binary.
- Added `docs/RELEASE_NOTES_v0.4.0.md`; updated README and installation instructions. Removed decorative Web hero art and step-number labels; retained useful controls and collapsed diagnostics.
- Implemented Web-first v0.4 features in shared core/Web: MP4/MKV/MOV/AVI/WebM with supported codec combinations, VP9/WebM, trim start/end, approximate output-size ranges, two-pass target bitrate mode, elapsed/ETA/FPS/speed telemetry, local rotating logs and export.
- Native desktop UI parity is explicitly deferred; Windows and Debian packages contain the current native PySide6 desktop workflow. Release notes disclose this difference.
- Local verification: Python compileall passed; Node syntax check passed; 12 core unit tests passed; FFmpeg integration smoke test passed for a 2-second trim and real two-pass encode; Debian package script built and its control/archive contents were inspected using a temporary stub executable.
- Not verified locally: FastAPI/API integration suite (FastAPI/Uvicorn/multipart/httpx unavailable), PySide6/PyInstaller build, Ruff, full Windows installer build, actual PyInstaller .deb install, and Docker image/runtime (Docker build had previously been interrupted by slow apt downloads). The new GitHub release workflow is designed to perform these checks on hosted runners.
- Current task branch must be pushed and workflow_dispatch run on it before creating tag `v0.4.0-rc.1`. Publish is gated on all three build/smoke jobs. Do not claim release assets exist until the hosted workflow succeeds and the GitHub Release page is checked.


## Release candidate correction — 2026-12-24

- First tag `v0.4.0-rc.1` started the three-platform workflow. Docker Web build and real upload/trim/two-pass conversion smoke test passed. Windows build was still running. Debian job stopped in its lint/test step because the test suite imports the Web extra, which that job had not installed.
- Corrected Debian build dependencies to install `.[gui,web,build,test]` for the test stage. Removed the Windows `.ico` icon argument from Linux PyInstaller; Debian desktop entry uses the SVG icon instead.
- Updated release notes for `v0.4.0-rc.2`. The failed rc.1 tag must be removed and rc.2 tagged after this fix is merged.


## Release artifact flattening correction — 2026-12-24

- RC.2 Docker, Debian and Windows build/test jobs all passed, including Docker Web real two-pass conversion, Debian package installation/offscreen startup, and Windows silent installer installation plus portable archive inspection.
- GitHub Actions artifact download preserves the source `dist/` and `dist-installer/` directories. The first publish attempt failed because `sha256sum *` was run on directories.
- Corrected release publishing to flatten downloaded artifact files into `release-files/`, assert all three expected files exist, generate SHA256SUMS over files, and publish `release-files/*`.
- Next attempt is `v0.4.0-rc.3`; RC.2 tag must be removed before retagging. No GitHub Release was created from RC.2 because publish failed before the release action.


## Final release verification — 2026-12-24

- Published GitHub prerelease: **VideoConverter v0.4.0-rc.3**.
- Release URL: https://github.com/amirabbasrahimi/video-converter/releases/tag/v0.4.0-rc.3
- Published assets (all present and uploaded):
  - `VideoConverter-Setup-0.4.0.exe` — Windows installer, 234,517,728 bytes.
  - `VideoConverter-Portable-Windows-x64.zip` — Windows portable, 354,354,303 bytes.
  - `video-converter_0.4.0_amd64.deb` — Ubuntu 24.04 amd64 package, 233,596,708 bytes.
  - `SHA256SUMS` — downloaded and inspected; contains checksums for all three distributables.
- Hosted release workflow run `51664465402` completed successfully: Docker Web build and real multipart upload/trim/two-pass conversion smoke test; Debian build, package metadata inspection, install and offscreen launch; Windows installer build, silent installation and portable archive inspection; release asset upload.
- Final artifact upload step and GitHub Release action both passed.
- GitHub PRs #1, #2 and #3 are merged into main. Main contains release workflow, packaging, Web features and final artifact flattening.
- Current limitations disclosed in release notes/roadmap: desktop UI parity is deferred; output-size estimation remains heuristic; target-size mode has no resolution-aware feasible-range slider/preflight warning; Debian upgrade/uninstall, arm64, macOS and code signing are not verified. Release remains a prerelease, not a stable 0.4.0.


## Session update — 2026-12-25: Web UX and diagnostics correction

- User acceptance feedback identified three blockers in RC.3 Web: numeric-only trim, unusable Docker output-folder browsing, and ineffective Logs & Monitoring.
- Worked locally on branch `fix/visual-trim-output-browser-diagnostics` from base `6f8df20`; no GitHub push, PR, tag or Release was created.
- Implemented per-video visual trim with a browser video player, seeking, dual start/end timeline handles, segment duration, playback clamping and per-file trim ranges through the API and FFmpeg. Quality/CRF and two-pass target-size paths both use the per-file range.
- Docker output browsing now starts at writable `/output`, lists only configured writable output roots, and rejects the read-only `/input` mount. Compose persists logs through host `./logs` and keeps the root filesystem read-only/non-root restrictions.
- Diagnostics now capture browser errors/rejected promises, API/XHR failures, HTTP 4xx/5xx, request IDs, job lifecycle, FFmpeg pass errors and FFprobe stderr. Active and rotated logs are shown/exported; logs persist outside tmpfs.
- Dockerfile installs runtime dependencies from Ubuntu 24.04 APT and installs the local project without PyPI build isolation. Web starts through `python -m uvicorn`.
- Verified: Docker build and healthy container; API health HTTP 200; writable output picker; MP4/H.264 and MKV/H.264 browser previews; actual mouse-drag trim selection; playback bounded to selected segment; real 1-second trimmed output; independent per-file batch trim; target-size two-pass trim; browser diagnostic entry in UI; FFprobe stderr in persistent log; logs survive container recreation. Core unit tests passed 12/12. Python compileall, Node syntax, Compose config, HTML ID check and `git diff --check` passed.
- Not verified: full FastAPI TestClient suite (httpx unavailable; isolated APT install stalled), Ruff, GitHub Actions, Windows native UI and macOS. Do not claim these passed.
- Known limitation: browser preview depends on browser codec support; MP4/H.264 and MKV/H.264 are verified. Docker folder browsing is intentionally limited to explicitly mounted writable output roots (default `/output`).
- The corrected Web container is currently running at `http://127.0.0.1:8765` for Amir's manual acceptance.
- Full session report: `docs/SESSION_2026-12-25_WEB_UX_FIX.md`.
- Next gate: Amir manually tests and approves. Only after approval run remaining TestClient/Ruff checks, push the branch, wait for CI, and then prepare a new release candidate.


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


## GitHub validation update — 2026-12-25

- Branch pushed: `feat/v0.4.0-cross-platform-release`.
- Pull Request: [#5 — Prepare VideoConverter v0.4.0 cross-platform release](https://github.com/amirabbasrahimi/video-converter/pull/5).
- Commits on branch: `0ce8817` (release preparation), `f2cb37c` (first CI lint fixes), `e64868a` (final import formatting).
- PR CI run `51688938339`: **passed**.
- Manual release workflow-dispatch run `51688961892` (no publish because this is a branch, not a tag):
  - Ubuntu 24.04 .deb build, install and trimmed conversion smoke: passed.
  - Windows x64 PyInstaller launcher, FFmpeg conversion smoke, installer and portable ZIP build: passed.
  - macOS arm64 app build, icon, FFmpeg conversion smoke, DMG and ZIP: passed.
  - Docker build and real conversion smoke: passed.
  - macOS x86_64 was still installing Homebrew FFmpeg/librsvg at last successful status query; its build/smoke remained pending.
- A subsequent GitHub API poll failed because the local network proxy refused connections. This is a polling/access interruption, not evidence that the remote job failed. Resume checking run `51688961892` before merging.
- Do not merge PR #5, create tag `v0.4.0`, or publish until macOS x86_64 also passes. The PR CI itself is green.


## Final cross-platform validation update — 2026-12-25

- PR #5 merged to main (merge commit `ec2b9a6`): canonical Web UI, release packaging and docs.
- PR #6 merged to main (merge commit `f1b44bc`): Intel macOS FFmpeg discovery and release-CI fix.
- Intel macOS Homebrew no longer provides current bottles; using it in CI caused source-build delays. The Intel CI job now uses a pinned conda-forge FFmpeg GPL build with x264, while the actual Intel macOS application searches MacPorts `/opt/local/bin`. User installation docs recommend MacPorts on Intel and Homebrew on Apple Silicon.
- Release workflow run `51692530206` completed successfully for all jobs: Windows x64 installer/portable ZIP, Ubuntu 24.04 .deb install and conversion, macOS Apple Silicon DMG/ZIP, macOS Intel DMG/ZIP, and Docker build/conversion smoke. PR #6 CI run `51692514320` passed. Manual release dispatch did not publish because it was not a pushed version tag.
- Manual workflow artifacts were uploaded for every platform. They are being downloaded locally for a final filename/size inventory.
- Main is now at `f1b44bc`. No `v0.4.0` tag or final GitHub Release has been created yet; final tag push is the remaining publication gate.
