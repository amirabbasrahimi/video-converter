# VideoConverter — Cross-platform v0.4.0 Release Preparation

> Historical session report. Its product decision and status were superseded by v0.5.0: the desktop app now embeds the shared Web frontend through Qt WebEngine. Do not use the v0.4.0 status below as current release state.

Date: 2026-12-25
Target: Stable v0.4.0
Status: Local implementation and Linux package smoke tests pass. Cross-platform GitHub Actions validation and publication remain pending.

## Canonical project

- Kept: `/home/amirabbas/Documents/Projects/VideoConverter`
- Removed after inventory: `/home/amirabbas/Documents/Projects/video-converter-rc3`
- The removed directory was a detached RC3 snapshot with a 26 MiB local virtual environment and two dirty Docker files. It had no unique source, user media, output or documentation files. Its old Windows-only workflow is retained in Git history and replaced by the new cross-platform workflow in this tree.
- Remote main at start: `6f8df20`
- Existing remote release: `v0.4.0-rc.3`; no final `v0.4.0` release/tag existed.
- Previous remote feature/release branches were ancestors of main; no unmerged branch work was found.
- Local branch at start: `fix/visual-trim-output-browser-diagnostics`, based on local acceptance commit `ce9f2ec`. Release preparation changes are not pushed yet.

## Product/distribution decision

The downloadable Linux, Windows and macOS packages use the feature-complete local Web interface as the canonical UI, so visual trim, folder browsing, live estimates, progress and diagnostics behave consistently on all three platforms. The optional PySide6 native GUI remains available from source but is not included in the platform release packages because it does not yet have feature parity.

FFmpeg is not redistributed in Windows/macOS assets:
- Ubuntu .deb depends on APT-managed FFmpeg, FFprobe, Python, FastAPI, Uvicorn, multipart and xdg-utils.
- Windows installer/portable app requires FFmpeg and FFprobe installed separately and available on PATH.
- macOS DMG/ZIP requires Homebrew FFmpeg/FFprobe; the app checks standard Apple Silicon and Intel Homebrew paths even when launched from Finder.

macOS app bundles are unsigned and not notarized. Windows installers are unsigned. The documentation explains Gatekeeper and SmartScreen warnings. Signing/notarization requires developer credentials not available in this environment.

## Implemented in this session

### Filesystem output destinations

- Non-Docker local mode now browses from the filesystem root (drive roots on Windows) and starts at the user's home directory.
- Directory listing filters inaccessible directories; a destination can be selected only if it exists and the current user has write/execute permission.
- The editable absolute-path field uses the same server-side validation.
- Docker remains restricted to configured writable mounts (default /output), preserving the security boundary.

### Compression UX and size estimate

- Recommended defaults: MP4, H.264, Medium preset and CRF 23.
- Added contextual hover and keyboard-focus tooltips for output format, codec, encoding speed, output mode, target size and CRF.
- Browser reads local file metadata without uploading the file for estimation.
- Per-file and aggregate estimated output ranges update when the selected files, trim points, codec, CRF or preset change.
- Estimate model scales a broad range by codec, CRF and preset; six CRF points are modelled as approximately a 2x bitrate change.
- UI and docs explicitly state the estimate is heuristic, not a sample encode or a size guarantee.
- Core estimator validates finite durations/ranges and tests monotonic CRF/preset behavior.

### Dependency health and OS-specific storage

- Health endpoint reports FFmpeg and FFprobe availability.
- Conversion stays disabled until both dependencies are found; missing prerequisites produce a visible notification.
- Log and temporary job directories now use OS-appropriate locations: XDG state/cache on Linux, Application Support/Caches on macOS and APPDATA/LOCALAPPDATA on Windows.
- macOS binary discovery checks both /opt/homebrew/bin and /usr/local/bin.

### Debian package

- Reworked build-deb.sh to create a pure-Python Architecture: all Web package.
- Package installs only the Web app modules and static assets; it does not bundle Qt, PySide6 or FFmpeg.
- APT dependencies install FFmpeg, Python 3, FastAPI, Uvicorn, multipart and xdg-utils.
- Added desktop launcher, icon, README, third-party notices and machine-readable MIT copyright file.
- Build output: `dist/video-converter_0.4.0_all.deb` (ignored build artifact; not a GitHub asset yet).

### Windows/macOS release packaging

- Replaced the Windows-only release workflow with a unified workflow for Windows x64, Ubuntu 24.04, macOS Apple Silicon, macOS Intel and Docker.
- Windows: PyInstaller local Web launcher, Inno Setup installer, portable ZIP, installed-launcher and real conversion smoke tests.
- macOS: separate arm64/x86_64 PyInstaller app bundles, generated .icns icon, DMG and ZIP, app-launch and real conversion smoke tests.
- Added bundled runtime-license collection for PyInstaller/ Python/ Web dependencies.
- All release assets receive SHA256SUMS.
- Release job runs only for v* tags and waits for every platform/Docker job.
- workflow_dispatch is available to build and validate assets on a branch without publishing a Release.
- Removed the obsolete Windows-only release workflow.

### Documentation

- Rewrote README, installation guide, release notes, roadmap and third-party notices for the canonical local Web UI and platform packages.
- Added Windows, macOS, Ubuntu .deb, source Web and Docker installation instructions.
- Documented external FFmpeg requirements, unsigned app warnings, output-path behavior and heuristic estimate limitations.
- Updated SECURITY.md for local filesystem access and loopback-only service behavior.

## Verification performed locally

Passed:
- Core unit tests: **13/13**.
- Python compileall for source, tests, entry point and license collector.
- Node syntax check for Web app JavaScript.
- Bash syntax checks for build/install/run scripts.
- YAML parsing for CI and release workflows.
- Docker Compose configuration validation.
- `git diff --check`.
- Debian .deb built and inspected: Package video-converter, Version 0.4.0, Architecture all; expected APT dependencies; no PySide6, FFmpeg binary or bytecode files.
- Extracted Debian package imports the Web application and serves its static assets.
- Extracted Debian package Web server returned healthy health data and completed a real trimmed FFmpeg conversion to /tmp; output duration matched the selected range.
- Non-Docker local Web API accepted a writable destination under /tmp outside the project directory and completed a trimmed conversion.
- Playwright browser E2E passed on the Docker Web UI: FFmpeg/FFprobe health, CRF estimate changes, preset estimate changes, hover tooltip, output-folder navigation under /output, draggable trim handles and real output duration.
- Playwright browser E2E passed on native local mode: folder browser navigated filesystem root → /tmp → a writable directory and selected it.
- Docker output root is writable; /input is rejected with HTTP 403.
- Corrected Docker Web UI remains running at http://127.0.0.1:8765.

Not passed / not run locally:
- Full FastAPI TestClient suite: local httpx is unavailable and pip/apt network access stalled. New regression tests are included and must pass on GitHub Actions.
- Ruff: not installed locally; release/CI workflows install and run it.
- Windows build, installer and conversion smoke test: pending GitHub Actions.
- macOS arm64/x86_64 bundles, DMG/ZIP and conversion smoke tests: pending GitHub Actions.
- Clean Ubuntu .deb installation test: pending GitHub Actions. Local package extraction/import/conversion passed.
- Final GitHub Release publication: not yet performed.

## Release gate / next steps

1. Review the local diff and commit the release preparation.
2. Push a dedicated feature branch and open a PR against main.
3. Wait for the PR CI suite and manually dispatch the release workflow on the feature branch. This builds all platform assets but does not publish a release.
4. Fix any Windows/macOS/Ubuntu/Docker/TestClient/Ruff failures and rerun until all required jobs pass.
5. Merge the PR to main.
6. Create tag `v0.4.0`; the release workflow builds all assets again, generates SHA256SUMS and publishes the GitHub Release.
7. Verify every expected asset and checksum in the published Release.

Do not create the final tag or publish a partial release while any required job is failing.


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
