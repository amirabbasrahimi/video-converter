# VideoConverter — Development Log

## Session: 2026-12-24 — Version 0.2 architecture and implementation

### User requirements
1. Editable output filename before saving; blank uses a default name.
2. Improved UI/UX based on comparable video conversion applications.
3. Dockerized execution and easier dependency setup.
4. Launch from Linux desktop application menu; remove Tkinter dependency.
5. Windows installer and portable distribution.
6. macOS marked as Coming soon.

### Research and design
- HandBrake's queue workflow and presets informed the separation between input queue, output destination, encoding settings and explicit start action. Its documentation describes creating multiple encode jobs in a queue.
- Shutter Encoder's queue/start workflow and output filename customization informed editable per-item output naming and visible conversion actions.
- Selected PySide6 (Qt 6) as a cross-platform desktop UI. Qt for Python officially supports Windows, Linux and macOS and documents PySide6 deployment options.
- Selected a shared FFmpeg core with separate GUI and CLI entry points.
- Docker is intentionally headless CLI/server execution. Desktop GUI runs natively to avoid X11/Wayland/Windows GUI-in-container complexity.
- PyInstaller builds must run on the target OS; the Windows workflow therefore uses a Windows runner.
- macOS remains a clearly labeled future target; signing, notarization and native testing are not done.

### Implemented in working tree
- New src/videoconverter package with shared core, PySide6 GUI, worker and CLI.
- Dark Qt UI with a prominent Start compression button, drag/drop, batch queue, per-row editable output names, status/progress, output directory and codec/quality controls.
- Native QFileDialog file and folder selection, plus Add folder for non-recursive folder scanning.
- Default output name: source_compressed.mp4; custom name is sanitized and .mp4 is appended automatically.
- Collision protection, including avoiding overwriting the source file; temporary partial MP4 is atomically renamed after successful conversion.
- H.264 and H.265; codec change selects a recommended CRF (23/28).
- Headless CLI with repeatable --input and --name arguments.
- Dockerfile and Compose configuration; container runs as non-root by default and supports host UID/GID override.
- Linux install-desktop.sh creates a virtual environment and .desktop launcher.
- Windows release workflow builds a PyInstaller folder package, portable ZIP and Inno Setup installer on a Windows runner.
- Windows build outputs are uploaded as reviewable workflow artifacts. Public release publication is intentionally not automated until FFmpeg/Qt binary licensing and notices are verified.
- app icons, README, handoff and third-party notice documentation updated.
- Original Tkinter entrypoint removed from working tree; prior v0.1 remains in Git history.

### Local verification
- Host: Ubuntu 24.04, Python 3.11.9, FFmpeg 6.1.1, Docker 29.10.2.
- Python compileall passed for src, tests and run_gui.py.
- Core unit tests: 8 passed.
- Real FFmpeg CLI integration: generated a 2-second MKV with H.264 video + AAC audio, converted to custom-named MP4, and verified output codecs/resolution with FFprobe.
- PySide6 is not installed locally. pip install was blocked by the host's configured proxy timing out against the Python package index. Therefore local GUI rendering/interaction is not yet verified.
- Docker build was started; completion and container smoke test are pending at the time this note was written.
- GitHub CI and Windows packaging workflows have not yet run for v0.2 at this point.
- Linux desktop installation script has not been executed because PySide6 cannot be downloaded on this host.

### External research sources
- HandBrake's official queue guide documents adding multiple jobs, reviewing/editing them and starting the queue. The folder import behavior also ignores nested subfolders.
- Shutter Encoder's official documentation describes render queues, output destinations and filename prefix/suffix customization. These patterns informed the queue-first UI and explicit output naming.
- Qt for Python's official deployment guide recommends pyside6-deploy for optimized cross-platform packaging, while listing PyInstaller among supported alternatives. Current Windows automation keeps the PyInstaller path because its standalone and installer build were verified; evaluate pyside6-deploy/Nuitka for the future macOS track.

- HandBrake queue: https://github.com/HandBrake/HandBrake-docs/blob/master/source/docs/en/latest/advanced/queue.markdown
- Shutter Encoder: https://www.shutterencoder.com/
- Qt for Python: https://doc.qt.io/qtforpython-6/
- Qt deployment: https://doc.qt.io/qtforpython-6/deployment/index.html
- PyInstaller: https://pyinstaller.org/en/latest/index.html

### Known risks / follow-up
- Confirm PySide6 GUI smoke tests and manually inspect the actual UI on Ubuntu and Windows.
- Windows workflow may need adjustment based on actual Chocolatey FFmpeg binary layout, PyInstaller output and Inno Setup build.
- Confirm Windows artifacts are generated and can launch with bundled FFmpeg/FFprobe.
- Confirm Docker image builds and can convert a real mounted sample.
- Native file dialog appearance depends on platform integration; test Places/sidebar/navigation on GNOME and Windows Explorer.
- Verify LGPL/GPL compliance, FFmpeg build configuration, source availability and Qt notices before public binary redistribution.
- No Windows code signing certificate is configured; Windows SmartScreen may show an unknown-publisher warning.
- No macOS build, signing or notarization has been performed.
- H.264/H.265 quality and size require tests against representative real-world footage.


## Verification addendum — 2026-12-24 (v0.2)

### Additional implementation hardening
- Queue input, size, status and progress cells are read-only; only output filename cells can be edited.
- Cancelling marks the active row as Cancelled while retaining already completed outputs.
- Windows reserved device names (CON, PRN, AUX, NUL, COM1–9, LPT1–9) are sanitized to safe output names.
- Qt runtime packages libegl1/libgl1 are installed in Linux CI before offscreen GUI tests.

### Confirmed final evidence
- Local Docker build completed successfully (Debian FFmpeg image; image is comparatively large because Debian FFmpeg pulls many codec/runtime libraries).
- Local Docker conversion smoke test succeeded with mounted input/output directories and non-root host UID/GID override. FFprobe confirmed H.264 160x120 output.
- GitHub Actions run 51647109924 passed all stages: Qt runtime install, PySide6 install, Ruff lint, unit tests, Qt GUI smoke test, Python compilation and Docker image build.
- GitHub Actions run 51647070298 passed all stages for the immediately preceding code revision.
- Windows workflow run 51645995960 succeeded end-to-end: FFmpeg setup, lint/tests, PyInstaller standalone build, Inno Setup installer and artifact upload. It predates the final output-name/queue-cell hardening.
- A fresh Windows workflow for current code, run 51647341276, was dispatched and was still running when this addendum was written.

### Remaining limitations
- Local GUI was not rendered on the Linux host because the PySide6 wheel download is blocked by the configured proxy. The Qt offscreen smoke test passes on GitHub Actions; visual inspection on the actual desktop remains outstanding.
- The local Linux desktop installer script has not been run.
- Windows packages are CI artifacts, not yet attached to a public Release. Binary redistribution remains gated on FFmpeg and Qt license/source-notice verification.
- macOS packaging and signing remain future work.


## Session: 2026-12-24 — Version 0.3.0 local web edition and Linux installer fix

### User request
- Add a browser-based edition that runs locally on the user's computer.
- Fix the Linux desktop install script error that reported Python 3 missing even though python3-venv and FFmpeg were installed.

### Baseline inspection
- Repository branch main was clean and aligned with origin/main before this session's changes.
- Host has Python 3.11.9 selected through pyenv and system Python 3.12.3; FFmpeg/FFprobe are installed.
- install-desktop.sh contained escaped shell variable references for BASH_SOURCE, PYTHON_BIN, XDG_DATA_HOME and HOME, causing the shell to pass literal expressions to command -v or use incorrect paths. This explains the false Python 3 missing error.
- PySide6/FastAPI/Uvicorn/multipart were not installed in the active Python environment.
- Existing shared core exposes EncodeSettings, build_ffmpeg_command, output_path_for, find_binary and probe_duration; web conversion reuses these rather than forking encoding logic.

### Implemented locally
- Fixed shell interpolation in install-desktop.sh and added explicit Python >=3.10 validation.
- Added optional web dependencies and console entry point video-converter-web.
- Added FastAPI app with loopback-only bind, Host/Origin checks, security headers, disabled docs/OpenAPI, output-directory validation and local folder browser.
- Added bounded multi-file upload, queue size/file count limits, temporary input staging, FFmpeg progress parsing, collision-safe output paths, cancellation, shutdown cleanup and output-folder opener.
- Added responsive dark frontend with file picker, drag/drop, editable output names, directory browser, codec/preset/CRF settings, upload progress, conversion progress, cancellation and terminal states.
- Web frontend has no remote font/CDN/runtime dependency.
- Added install-web.sh, run-web.sh and Linux desktop-menu launcher for VideoConverter Web.
- Added Ubuntu apt fallback for environments where PyPI is unreachable; it uses /usr/bin/python3 and a venv with system site packages.
- Added web API integration/security tests; CI and Windows workflow now install web/test extras and FFmpeg.
- Bumped project to 0.3.0 and updated Docker Compose image tag and Windows installer metadata.
- Updated README and HANDOFF.

### Local verification completed
- Python compileall passed with Python 3.11.9 and system Python 3.12.3.
- Node --check passed for app.js.
- bash -n passed for install-desktop.sh, install-web.sh and run-web.sh.
- pyproject.toml parsed successfully and reports version 0.3.0 plus web/test extras and web console entry point.
- git diff --check passed at the time of the check.
- External CSS/font imports were removed; frontend is self-contained and local.

### Not yet verified
- A local pip install of .[web,test] stalled at build dependency installation because the configured package-index/proxy is unavailable; the process was terminated. No claim is made that FastAPI is installed or the web server has run locally.
- FastAPI TestClient tests and real upload/conversion integration test have not yet run.
- Browser rendering/visual QA has not yet been performed.
- GitHub CI and Windows workflow have not been run against this uncommitted revision.
- install-desktop.sh was corrected but not rerun through the PySide6 install stage.

### Install guidance
Normal:
~~~bash
./install-web.sh
./run-web.sh
~~~

Ubuntu apt fallback:
~~~bash
sudo apt install python3-fastapi python3-uvicorn python3-multipart
VIDEO_CONVERTER_USE_SYSTEM_PACKAGES=1 PYTHON_BIN=/usr/bin/python3 ./install-web.sh
~~~

### Safety / product boundary
- Server intentionally binds to 127.0.0.1 only; do not expose it on LAN or through a reverse proxy.
- File browser limits destinations to home and mounted data/media roots.
- Upload source files are staged in ~/.cache/video-converter/web-jobs and deleted after completion; output MP4s remain in the chosen directory.
- This is a local single-user utility, not a hardened multi-user web service.

### Git
Changes are local and uncommitted at the time of this log. No remote push or public release was performed.


### Additional packaging and regression checks
- Built the VideoConverter 0.3.0 wheel locally using system Python with no dependency downloads; verified that web/app.py and all frontend static assets (index.html, app.js, styles.css) are included in the wheel.
- Core FFmpeg unit tests rerun locally: 8/8 passed.
- CI YAML files parsed successfully; install scripts passed bash -n; JavaScript passed node --check.


### Git completion
- Local commit created: ecb3c8a (feat: add local web interface and fix Linux installer).
- Branch main is one commit ahead of origin/main. No remote push or public release was performed.
- Runtime verification remains pending until FastAPI/Uvicorn/python-multipart are installed on the host.


## Session: 2026-12-24 — v0.4.0 roadmap approval and packaging assessment

- User provided a screenshot showing successful local conversion of a 214 MB MKV to a 114 MB MP4 and confirmed a log file was added.
- Inspected current repository state: main was clean and two local commits ahead of origin/main.
- Confirmed current Dockerfile/Compose provide headless CLI only; no web-service container entrypoint/volume contract exists.
- Confirmed Windows Actions workflow defines both Inno Setup installer and portable ZIP outputs, but the workflow/artifacts and clean-machine installation were not verified in this session.
- Confirmed Ubuntu 24.04 host has dpkg-deb and the system FastAPI/Uvicorn/python-multipart packages installed; Debian packaging is technically feasible.
- Approved v0.4.0 scope: output format selection, trim, elapsed time/ETA, estimated output size, target-size mode with feasibility constraints, local logs/monitoring, and a Debian amd64 package for Ubuntu 24.04.
- Deferred to Coming Soon: native macOS packaging/signing, Dockerized Web edition, and verified/published Windows release.
- Rust rewrite rejected for now: FFmpeg is the encoding bottleneck; no profiling evidence justifies a rewrite.
- Created feature branch feat/v0.4-processing-workflow from current local HEAD. No remote push.
- Fixed missing import os in tests/test_web.py, where os.name was referenced.
- Detailed decisions recorded in docs/ROADMAP_v0.4.0.md.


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
