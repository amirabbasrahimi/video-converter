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


## Session update — 2026-12-25: Native desktop distribution correction (v0.4.1)

- User clarified the product must have separate editions: local Web, native Linux, native Windows installer, native Windows portable and native macOS. The v0.4.0 DEB and Windows/macOS desktop wrappers launched the Web server/browser; this was a release architecture defect.
- Created branch `fix/native-desktop-packages-v0.4.1` from main. Version bumped to 0.4.1.
- Reworked Debian packaging to require a PyInstaller `run_gui.py` Qt bundle, install it under `/opt/video-converter`, add a `/usr/bin/video-converter` launcher and `.desktop` entry with `Terminal=false`, and declare `Architecture: amd64`. No FastAPI/Uvicorn/Web package is included.
- PySide6 dependency narrowed to `PySide6-Essentials==6.12.1` for the release toolchain; PyInstaller's normal Qt hooks are used rather than `--collect-all`, reducing the tested Linux app bundle from 374 MB to 173 MB (uncompressed). The generated DEB is 51 MB, installed size 176,500 KB.
- Updated release workflow design for native PySide6 builds on Windows, Linux and macOS. Windows installer and portable ZIP and macOS DMG/ZIP are intended to use `run_gui.py`; local cross-platform CI validation is still required.
- Added `--smoke-test` to the Qt entrypoint. Added a native worker integration test and a robust parser for FFmpeg `out_time_us=N/A`. A real native worker test exposed the parser bug; fixed it and closed the FFmpeg stdout stream.
- Local verification: Ruff passed; 31 unit/integration tests passed; compileall passed; native Qt entrypoint smoke passed; PyInstaller Linux bundle smoke passed; extracted DEB Qt smoke passed; DEB metadata and `.desktop` entry verified; no FastAPI/Uvicorn/Web app payload found; `ldd` scan found no missing ELF libraries.
- Native worker real conversion test passed for a generated 1.5-second video-only MKV; output MP4 was probed for duration.
- Competitive research and roadmap: added `docs/COMPETITIVE_RESEARCH_2026-12-25.md` and `docs/ROADMAP.md`. Findings: prioritize native/Web feature parity, sample-based size estimation, target-size optimizer with quality guardrails, visual trim modes, optional VMAF/SSIM, runtime hardware encoder detection, and later safe folder watching. Defer distributed workers, AI upscaling and a Rust rewrite until justified by profiling.
- Important current limitations: native Qt GUI still has a smaller feature set than Web (visual trim, multi-container output, target-size mode, sample-based estimate and expanded diagnostics remain Web-only). macOS 14+ is required by the selected Qt wheel. Windows/macOS still require external FFmpeg/FFprobe. Windows/macOS builds are unsigned; macOS is not notarized.
- Local DEB was built at `dist/video-converter_0.4.1_amd64.deb` (SHA256 `0ff07f7bc16c4c4b2c0adf6315625e0c2e6e75015515b4fbfc45f7c4b48e928e`). It was extracted and the bundled Qt app passed smoke test. APT installation on the host has not yet been performed.
- No commit, push, PR, tag or GitHub v0.4.1 release has been created. The old v0.4.0 release remains unchanged.
- Next gates: finish CI workflow optimization; install/upgrade the DEB on Ubuntu and verify a visible native window with no listening Web port; run PR CI and release workflow for Windows/macOS/Linux; merge and tag v0.4.1 only after all platform jobs pass. Then continue SEO/Persian docs and v0.5.0 Smart Compression work.


## Follow-up — bilingual repository documentation

- Added `README.fa.md` with Persian search phrases, native/Web edition distinction, download and install guidance.
- Added `docs/INSTALLATION.fa.md` and language switches in the English/Persian README and installation pages.
- Updated the English README title/description and feature/edition matrix for search intent (free/open-source video converter, video compressor, MP4/MKV conversion, FFmpeg, Linux/Windows/macOS).
- GitHub repository About description/topics have not yet been changed; that requires a successful authenticated GitHub CLI session.


## Follow-up — SEO metadata and local installer

- Updated GitHub repository About description and 16 topics for natural English search discovery (video converter/compressor/transcoder, FFmpeg, Linux, Windows, macOS, etc.). Verified the metadata via `gh repo view`.
- Created bilingual README and installation docs: `README.fa.md`, `docs/INSTALLATION.fa.md`, and language links from English pages. These documentation changes are on the current feature branch and are not yet on `main`.
- Rebuilt final local candidate after adding icon validation: `dist/video-converter_0.4.1_amd64.deb`, 51 MB. Repeated all 31 tests, PyInstaller build, extracted package smoke, no-Web-payload check and APT upgrade simulation successfully.
- Copied the candidate to `~/Downloads/VideoConverter-v0.4.1/video-converter_0.4.1_amd64.deb`; its adjacent `SHA256SUMS` verifies successfully.
- The current `ci.yml` and `release.yml` still include `--collect-all PySide6 --collect-all shiboken6`; the optimized local build proved the default PyInstaller Qt hooks work and is smaller. A Desktop Commander approval prompt for the workflow cleanup / noninteractive sudo check is still awaiting the user's action; do not claim the workflows are optimized until verified.
- GitHub About metadata is updated, but README and Persian docs await merge. No commit, push, PR, tag or v0.4.1 release yet.

## Session update — 2026-12-25: Unified desktop/Web v0.5.0 candidate

- User requirement: Linux, Windows installer/portable, macOS and browser Web must expose the same features and UI/UX. The two duplicate old desktop launchers must be removed/replaced; do not publish until package installation, logs and cross-platform CI are verified.
- Replaced the separate legacy Qt widget UI with a standalone Qt WebEngine shell (`src/videoconverter/desktop.py`). It starts the shared FastAPI app on a dynamically assigned `127.0.0.1` port, embeds the same HTML/CSS/JS frontend as Web, and stops the local service when the window closes. It does not launch an external browser or expose the service to LAN.
- The desktop UI now shares visual trim, output formats/codecs, CRF, size estimates, two-pass target-size mode, batch queue, progress/ETA, directory browser and diagnostics with the Web edition. Docker remains a Web deployment and limits file access to explicit mounts.
- Added embedded Qt WebEngine feature-parity integration tests. Fixed the smoke-test JS diagnostics bridge by serializing its result as JSON and showing the window during WebEngine initialization. Fixed the FFmpeg worker parser for startup `out_time_us=N/A` and subprocess/stream cleanup.
- Updated `tests/test_desktop.py`; full suite: **32 tests passed**. Ruff passed; compileall passed; Node JS syntax passed; Docker Compose config passed; license collector passed; `git diff --check` passed.
- PyInstaller custom hooks limit Qt WebEngine packaging to the required runtime and language catalogs; optional QtQuick3D, QtVirtualKeyboard, QtSerialPort and QtWebEngineQuick components are pruned. QtQuickWidgets is retained because QtWebEngineWidgets links to it. The optional NMEA positioning plugin is removed because it alone referenced QtSerialPort.
- Added runtime dependency license-closure collection. Each desktop bundle includes LGPL-2.1, LGPL-3.0, Python PSF 2.0, Qt WebEngine licensing and Qt third-party license catalog notices. PySide6 6.12.1 / PySide6-WebEngine 6.12.1.140 (Qt WebEngine 6.140.1) are pinned. The release must keep Qt WebEngine security updates current.
- Local Linux frozen bundle smoke passed after pruning; ELF dependency scan found no missing libraries. QtWebEngineProcess remains executable.
- Built candidate `dist/video-converter_0.5.0_amd64.deb`: 141 MB download, 432 MB installed size. SHA256: `487cf444c58bea759a7d69cb6a6177a9427efe93c2fdd4ccdb47a606828c5467`. DEB contents include the shared frontend, QtWebEngineProcess and license notices. `build-deb.sh` now preserves executable bits for QtWebEngineProcess.
- APT simulation confirms a clean in-place upgrade from installed `video-converter 0.4.1` to `0.5.0`: 1 upgraded, 0 new, 0 removed. Actual package installation has not yet occurred because the noninteractive sudo capability check is awaiting the user's confirmation.
- Old desktop entries discovered: package-owned `/usr/share/applications/video-converter.desktop` (will be replaced by APT upgrade) and user-local `/home/amirabbas/.local/share/applications/video-converter-web.desktop` (must be removed after confirming it is the stale browser launcher). Refresh desktop database after removal.
- Local Docker Web service is `video-converter-web`, currently image `video-converter-web:0.4.0`, healthy on `127.0.0.1:8765`. `docker-compose.web.yml` now targets image `video-converter-web:0.5.0`; `docker compose up --build -d` is currently building/recreating the service. Bind-mounted `input/`, `output/`, `logs/` must be preserved; do not run `down --volumes`.
- Updated bilingual README and installation docs, feature parity documentation, roadmap, competitive research, third-party notices, v0.5.0 release notes, Docker image tag, CI and release workflows. CI now runs QtWebEngine integration tests with Xvfb on Ubuntu and native Qt platforms on Windows/macOS. Release workflow builds Linux DEB, Windows installer/portable, macOS ARM64/Intel and Web Docker checks.
- GitHub About description and 16 topics were updated and verified. README/docs changes are local on branch `fix/native-desktop-packages-v0.4.1`; branch has not yet been renamed, committed or pushed.
- No commit, push, PR, tag or GitHub v0.5.0 release has been created. Public release publication remains gated on DEB install/upgrade and GUI verification, old launcher removal, Docker health/real Web conversion, GitHub PR CI, manual release workflow builds and verification of every platform asset/checksum.

## Follow-up — package extraction, duplicate launcher and privilege boundary

- Extracted the exact `video-converter_0.5.0_amd64.deb` into `/tmp/vc-deb-v050-extract` and ran its bundled executable. The embedded API started on `127.0.0.1:37865`, shared frontend loaded, parity smoke passed for target-size, visual trim, AVI/MKV/MOV/MP4/WebM, diagnostics, FFmpeg and FFprobe, then the API stopped cleanly. The packaged `QtWebEngineProcess` helper retained its executable bit.
- The package contents check confirmed the shared `videoconverter/web/static/index.html` is present. `dpkg-deb --contents | grep -q` emits a SIGPIPE warning when grep exits early; CI/release checks were changed to write the full contents list to a file before grepping.
- APT simulation: installed `video-converter 0.4.1` -> candidate `0.5.0`; 1 package upgraded, 0 newly installed, 0 removed. No package installation was performed.
- Removed the stale user-local launcher `~/.local/share/applications/video-converter-web.desktop` and refreshed the user desktop database. The package-owned `/usr/share/applications/video-converter.desktop` remains until APT upgrades it.
- Confirmed the earlier combined `start_process` containing `sudo` did not execute; Desktop Commander reports `sudo` is in its blockedCommands setting. Do not bypass this setting or change the security configuration. User must run the final `sudo apt install` command locally (or explicitly change the Desktop Commander policy) before the installed-app/upgrade gate can pass.
- Docker Web v0.5.0 image build is running against the existing `video-converter-web` compose service. It preserves the `input/`, `output/` and `logs/` bind mounts and does not use `down --volumes`. Await health check and HTTP verification before marking the Web update complete.


## Session: 2026-12-26 — Unified v0.5.1 release preparation

### Engineering and architecture review
- Revalidated the shared Desktop/Web architecture: stateless media/domain operations remain in `core.py`; conversion execution is isolated in `ConversionWorker`; the Qt shell hosts the shared frontend/API; FastAPI routes own local-Web transport and validation.
- Existing cross-cutting request concerns use FastAPI HTTP middleware for request IDs, duration/status logging and exception reporting. This is the appropriate AOP-style boundary for this service; no generic aspect/decorator framework was introduced because it would add indirection without a second concrete use case.
- Kept the OOP boundaries pragmatic: immutable dataclasses represent job/settings values, the worker owns its process/thread lifecycle, and the desktop shell owns its Qt lifecycle. No broad rewrite was attempted during release stabilization.

### Verification performed
- `QT_QPA_PLATFORM=xcb .venv-desktop/bin/python -m unittest discover -s tests -v`: 36 tests passed.
- `.venv-desktop/bin/ruff check .`: all checks passed.
- `node --check src/videoconverter/web/static/app.js`: passed.
- `git diff --check`: passed.
- Rebuilt Linux PyInstaller bundle from v0.5.1 source, pruned optional Qt components, collected 24 runtime licenses plus 5 Qt/LGPL notices, and built `dist/video-converter_0.5.1_amd64.deb`.
- Linux packaged-app smoke test: embedded local API started on loopback, shared Web frontend loaded, parity smoke passed for target-size, visual trim, AVI/MKV/MOV/MP4/WebM, diagnostics, FFmpeg and FFprobe; API stopped cleanly.
- Local Home filesystem check showed 14 GB free before current build activity. Temporary packaging directories are scheduled for cleanup after final artifact validation.

### Release preparation
- Bumped application metadata to 0.5.1 to ensure the package version is newer than the user's local `0.5.0+trimfix.2` candidate.
- Updated Docker image tag, Windows installer fallback version, release workflow release-note path, bilingual README release-note links and added v0.5.1 release notes.
- Persian README and Persian installation guide provide native-language discovery terms and download/install steps. Repository description/topics are to be updated separately after the final commit.
- Docker image rebuild is still running slowly during Ubuntu APT package-index/package downloads. The previous v0.5.0 container remains healthy; it is not evidence that v0.5.1 Docker is ready.
- Windows and macOS package builds remain gated on GitHub Actions native runners and must pass before publishing a stable cross-platform Release.


## Session: 2026-12-26 — Cross-platform release gate corrections

- Merged PR #8: replaced a stale Docker UI-copy assertion with a stable file-input DOM contract. The real Docker smoke conversion remains authoritative for Trim.
- Merged PR #9: hardened Qt WebEngine smoke diagnostics for transient empty callback values on Windows; added `scripts/ensure-macos-webengine-helper.py` to install the helper app at Qt's expected macOS framework path; added tests for both.
- Latest CI for PR #9 passed, including unit/integration tests, Ruff, native Linux package build and Docker image build.
- Local Docker image was rebuilt explicitly with `--target web` (not the final CLI stage), Compose service recreated, health reported `version=0.5.1`, and a real MKV trim conversion produced a 1.600-second MP4. The temporary smoke video was deleted; the existing `input/`, `output/`, and `logs/` mounts were preserved.
- Local native Debian package remains `dist/video-converter_0.5.1_amd64.deb`, SHA256 `0138c0f74f17fec5e9e034830d358f74bd853081b99e6ac080c8fbc0143ce544`; extracted package smoke passed.
- Home filesystem is back to 14 GB free; generated old bundles and superseded local Debian candidates were removed, leaving only the v0.5.1 `.deb` in `dist/` (142 MiB). Build staging was reduced to 25 MiB.
- The first v0.5.1 tag run was cancelled after three release-gate failures were diagnosed: stale Docker page text assertion, Qt WebEngine helper not copied into the macOS app bundle, and Windows smoke-test handling of empty diagnostics callback. No GitHub Release was published from that run.
- After PR #8 and #9 merged, the v0.5.1 tag was recreated on main commit `9223f1d8effd3acbdb27679102979bd03126fa7a`. New release workflow run: `51979098912`; Windows, Linux, macOS and Docker matrix is currently running. Publish only if every job succeeds.


## Session: 2026-12-28 — Version synchronization and native Linux Trim validation (v0.5.2)

### Version alignment
- Bumped the canonical project version to 0.5.2 and synchronized pyproject.toml, src/videoconverter/__init__.py, Docker Compose image tag, Windows Inno Setup fallback, English/Persian README release-note links, and GitHub Release body path.
- Added English and Persian v0.5.2 release notes.
- Added scripts/check-release-version.py; CI and every native release matrix now verify the project/package/Docker/Windows/docs/tag version declarations agree before proceeding.

### Linux DEB build and validation
- Built dist/video-converter_0.5.2_amd64.deb from current main after PR #10 merged. Package version 0.5.2; size about 142 MiB; SHA256 19e3ebd5738456fcd6700bc9e0cab60073ab0e197f7aebcc77013bec9cee78ee.
- Extracted the exact DEB payload and passed the native Qt WebEngine feature-parity smoke test.
- Added scripts/smoke-native-desktop-trim.py and wired it into the Ubuntu release workflow after DEB installation. It launches the packaged native desktop application, waits for its loopback API, submits a real 2-second sample with trim range 0.2–1.8 seconds, waits for conversion, and verifies the 1.6-second MP4 duration using FFprobe.
- Ran that same script against the extracted v0.5.2 package locally: Native desktop API trim passed: source=2.000s trim=0.200..1.800s output=1.600s.
- Local full suite: 41 tests passed; Ruff, JavaScript syntax, compileall, Bash syntax, Docker Compose config, version consistency and git diff --check passed.

### Docker parity
- Built video-converter-web:0.5.2 explicitly with --target web, recreated the existing Compose service without removing bind mounts, and verified /api/health reports version 0.5.2.
- Real Docker API trim test: 2-second MKV -> trim 0.2–1.8 -> 1.600-second MP4. Remove only the uniquely named smoke output and /tmp smoke files; preserve the user's input/, output/, and logs/ directories and all non-test files.
- Corrected release workflow cleanup to use docker compose down (never down --volumes).

### Publication
- v0.5.1 tag workflows were cancelled during prior Windows/Docker packaging fixes; no stable v0.5.1 release was published.
- Publish v0.5.2 only after PR CI passes, merge to main, tag v0.5.2, and all release matrix jobs (Windows, Ubuntu DEB with native API trim, macOS ARM64/Intel, Docker API trim) pass. Release job assembles SHA256SUMS and publishes all assets.


## Session: 2026-12-28 — v0.5.2 release matrix follow-up

- The first v0.5.2 GitHub Release workflow completed Docker and Ubuntu DEB jobs successfully. Ubuntu job installed the generated package and passed the new native desktop API Trim smoke (2.0 s source -> 0.2–1.8 s trim -> 1.6 s MP4). Windows and macOS x86_64 failed; arm64 remained queued. The run was cancelled before publication because the matrix was not fully green. No v0.5.2 GitHub Release exists yet.
- Windows log analysis found two release-test portability defects: the macOS-only executable mode assertion ran on Windows, and the MacPorts fallback test assumed POSIX os.name/path semantics. Both tests are now platform-independent; Windows skips POSIX mode-bit assertions and the MacPorts test patches os.name/sys.platform/PosixPath explicitly.
- Windows PowerShell test step previously allowed failed Python/ruff exit codes to be overwritten by later successful commands. Added explicit $LASTEXITCODE guards after lint, version check, unittest and compileall.
- Refactored desktop main() to return an explicit integer exit status; run_gui.py now raises SystemExit(main()). This makes packaged smoke-test process exit codes deterministic across Windows and POSIX. Local native Qt smoke exits 0 after parity checks and server cleanup.
- macOS log analysis found PyInstaller creates a non-directory entry at QtWebEngineCore.framework/Helpers. The helper installer now safely replaces stale files/broken symlinks before creating the required Helpers directory; added regression coverage. It preserves an existing valid directory/symlink.
- Local full suite after fixes: 42 tests passed; Ruff, version consistency, compileall, native Qt WebEngine smoke and process exit code 0 passed.
- Next: merge the cross-platform CI fixes, rebuild and retest the final Linux DEB, move the unpublished v0.5.2 tag to the new main commit, rerun the release matrix, and publish only when Windows, Ubuntu, macOS x86_64 + arm64, Docker and checksum publication all pass.

## Session: 2026-12-28 — v0.5.2 cross-platform release gate corrections

### GitHub Actions failure analysis
- Authenticated GitHub CLI access was restored on the owner's workstation. Retrieved the complete logs for failed run `52312285822` (`v0.5.2`, candidate `7ac256392cf872186d8119567793e0ba9ce31010`).
- Windows x64 successfully built the PyInstaller application and its packaged UI parity smoke emitted `Desktop parity smoke passed`; however, the workflow's immediate `$LASTEXITCODE` check failed before the GUI process's final output was observed. Changed the workflow to launch the GUI-subsystem executable with `Start-Process -Wait -PassThru` and assert the completed process's `ExitCode`. The smoke test remains mandatory; no checks were removed.
- macOS x86_64 successfully built the `.app` bundle and installed `QtWebEngineProcess`, but resource installation stopped because the script assumed `PySide6/Qt/resources`, which was absent in the macOS framework layout. Refactored resource discovery to validate the required Qt WebEngine files across generic Qt resources and `QtWebEngineCore.framework/Resources` layouts (including versioned framework resources), discover supported locale directory layouts, and verify copied resources/locales.
- macOS ARM64 was cancelled when the previous matrix was cancelled; it has not yet been independently verified.

### Regression coverage and local verification
- Added packaging regression tests for framework-layout Qt WebEngine resources, incomplete resource rejection, and Windows GUI smoke process waiting.
- Targeted packaging tests: 6 passed.
- Full local suite: 45 tests passed.
- Ruff on changed Python files: passed.
- The Windows and macOS fixes still require execution on their native GitHub-hosted runners; no cross-platform success is claimed until those jobs complete.

### Release status
- Changes are isolated on `fix/v0.5.2-cross-platform-smoke-and-webengine` pending review and CI.
- No source release tag was moved and no GitHub Release was published during this correction session.

### macOS Qt WebEngine resource layout follow-up — 2026-12-28
- Native macOS runner evidence showed that `v8_context_snapshot.bin` is not shipped by the installed PySide6 Qt wheel as a generic filename; the ARM64-specific snapshot may instead be supplied as `v8_context_snapshot.arm64.bin`. Qt's deployment documentation describes V8 snapshots as architecture-specific on macOS and optional in some Qt builds.
- Updated resource discovery to require only the four runtime `.pak`/ICU files, search both `PySide6/Qt` and the parent PySide6 package resources, and copy any generic/architecture-specific V8 snapshot or DevTools resources when present without making them hard requirements.
- Corrected the destination to the canonical macOS bundle resource directory `Contents/Resources`, with locale `.pak` files placed directly there, as required by Qt WebEngine's macOS deployment documentation.
- Added regression coverage for optional architecture-specific snapshots, framework-distributed resources, and the canonical macOS destination. Local packaging tests: 7 passed; Ruff, compileall and diff check passed.
- This follow-up is a separate post-merge fix because the first cross-platform PR was already merged. It must pass fresh CI and native macOS build/smoke tests before v0.5.2 is tagged or published.
- Native macOS Intel runner then exposed that this Qt/PySide6 build searches the framework's Resources directory and PyInstaller paths, not the bundle's `Contents/Resources` path automatically. The application now sets the documented `QTWEBENGINE_RESOURCES_PATH` and `QTWEBENGINE_LOCALES_PATH` to the bundle resource directory before importing Qt, only for frozen macOS builds. Added tests for frozen macOS and non-frozen runtime behavior.

### v0.5.2 release-note asset accuracy — 2026-12-28
- Audited the release workflow against the English and Persian v0.5.2 release notes. The Docker job builds and smoke-tests the Compose image but does not publish a Docker image or registry asset.
- Corrected both release notes to describe the included Compose deployment file and CI smoke test accurately, without claiming a downloadable/published Docker image.


### v0.5.2 Apple Silicon release-asset deferral — 2026-12-28
- Owner requested that the Apple Silicon ARM64 release asset not be published with v0.5.2 while the other platform deliverables proceed.
- The prior native ARM64 build and smoke test did eventually complete successfully; GitHub Actions run 52362360679 records the successful ARM64 job. Runner queue delay was temporary and is not represented as a current technical failure.
- Updated the release workflow to withhold the ARM64 artifact specifically for the `v0.5.2` tag, while retaining ARM64 build/smoke coverage; other workflows/tags keep the architecture artifact behavior unchanged.
- Updated the release asset manifest checks and both English/Persian release notes so publication cannot claim or attach an ARM64 package that is not included.

- The first tagged v0.5.2 release run left its ARM64 matrix job queued while Windows, Debian, Docker and Intel macOS had completed. To keep the requested ARM64 release deferral from blocking the other assets, v0.5.2 now selects only the Intel macOS matrix entry. Other refs/tags retain both ARM64 and Intel build coverage. The successful prior ARM64 validation remains documented at https://github.com/amirabbasrahimi/video-converter/actions/runs/52362360679; the queued tagged run is https://github.com/amirabbasrahimi/video-converter/actions/runs/52369483129.

### Verified-artifact publication recovery — 2026-12-28
- The official tag-push release workflow successfully rebuilt Windows, Ubuntu, macOS Intel and Docker, but the Apple Silicon job was cancelled by GitHub-hosted runner queue capacity before it could acquire a runner. The same source commit already passed a complete manual `release.yml` run with all five platform jobs successful and all four platform artifact bundles retained.
- Added `publish-verified-release.yml` as a safe publish-only recovery path. It accepts a source run ID, verifies that the source is a successful `release.yml` run, checks that its commit is an ancestor of the v0.5.2 tag, validates all five successful platform jobs and all four unexpired artifact bundles, then downloads those exact artifacts and publishes the release with SHA-256 checksums. It does not rebuild or substitute platform binaries.

- Release recovery workflow narrowed to the approved v0.5.2 asset set: Windows x64, Ubuntu amd64 and macOS Intel x86_64 only. ARM64 build evidence is deliberately not a publication prerequisite and ARM64 files are explicitly rejected if present in the release staging directory. Recovery uses successful source run 52362360679, whose Windows, Ubuntu, macOS Intel and Docker jobs passed; no new platform binaries are built or substituted.
