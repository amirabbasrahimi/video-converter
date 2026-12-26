# VideoConverter — Native Desktop Distribution Correction

> Historical v0.4.1 candidate report. The separate Qt widget UI described here was superseded by v0.5.0, which embeds the shared Web frontend and FastAPI API. Current validation and release status are recorded in the latest section of this file and `HANDOFF.md`.

Date: 2026-12-25
Branch: `fix/native-desktop-packages-v0.4.1`
Target: corrective release `v0.4.1`

## Problem

The user installed `video-converter_0.4.0_all.deb` and observed that it opened a browser-based local Web UI rather than a native Linux application. Source inspection confirmed the Debian launcher targeted the Web app, `Terminal=true`, and the Qt GUI was not packaged. The Windows/macOS desktop release jobs also used the Web launcher. This contradicted the required product split.

## Required product split

- Local Web: browser-based local service, source install or Docker.
- Linux: native Qt desktop application in a Debian package.
- Windows: native Qt desktop installer and portable ZIP.
- macOS: native Qt desktop app in DMG and ZIP.
- Docker: Web edition only.

## Changes made locally

- Version set to 0.4.1.
- Debian builder now requires a PyInstaller native Qt bundle, places it under `/opt/video-converter`, adds a shell launcher and desktop entry with `Terminal=false`, declares `amd64`, and depends on FFmpeg and Qt runtime system libraries.
- The package contains no FastAPI, Uvicorn or `videoconverter.web` payload.
- PySide6 dependency narrowed to Essentials; release toolchain pinned in `requirements-release.txt`. PyInstaller default Qt hooks are used (not `--collect-all`), reducing the Linux app bundle from 374 MB to 173 MB uncompressed.
- Windows and macOS release jobs were changed locally to build from `run_gui.py`; CI changes are still pending validation.
- Added a Qt `--smoke-test` entrypoint.
- Fixed native worker handling of FFmpeg's `out_time_us=N/A`, including process/stream cleanup. Added a real worker conversion test.
- Added competitor research and product roadmap documents.

## Local evidence

| Check | Result |
|---|---|
| Ruff | Passed |
| Unit/integration suite | 31 passed |
| Python compileall | Passed |
| Native Qt entrypoint smoke | Passed |
| PyInstaller Linux app smoke | Passed |
| Extracted DEB Qt smoke | Passed |
| DEB architecture | `amd64` |
| DEB size | 51 MB |
| Installed size | 176,500 KB |
| FastAPI/Uvicorn/Web payload in DEB | None |
| `ldd` missing-library scan | None found |
| Native FFmpeg worker conversion | Passed, 1.5-second video-only MKV to MP4 |

DEB SHA256: `0ff07f7bc16c4c4b2c0adf6315625e0c2e6e75015515b4fbfc45f7c4b48e928e`

Local artifact: `dist/video-converter_0.4.1_amd64.deb`. It has been extracted and the bundled Qt binary passed its smoke test. APT installation on the host is not yet verified.

## Known limitations

- Native Qt GUI feature parity with the Web edition is incomplete. Visual trim, multiple output containers, target-size mode, sample-based size estimation and expanded diagnostics remain Web-only.
- macOS 14 Sonoma or newer is required by the selected Qt 6.12.1 universal2 wheel.
- Windows and macOS still require external FFmpeg/FFprobe. Windows binaries are unsigned; macOS binaries are unsigned and not notarized.
- Linux package currently targets Ubuntu 24.04 x86_64 only.

## Next steps

1. Complete CI workflow cleanup to use the same minimal PyInstaller command that passed locally (remove `--collect-all PySide6` and `--collect-all shiboken6`; omit Linux `--icon` flag).
2. Install/upgrade the DEB on Ubuntu 24.04 and verify a visible Qt window, desktop launcher and absence of Web server/browser behavior.
3. Push branch, open PR, run CI and the release workflow on the branch.
4. Verify Windows installer/portable and macOS ARM64/Intel native apps in GitHub Actions.
5. Merge and tag `v0.4.1` only after all platform jobs pass.
6. Next product work: native/Web parity, then sample-based Smart Compression. SEO and Persian repository documentation are a separate batch.

No commit, push, PR, tag or GitHub release has been created yet. The public `v0.4.0` release remains unchanged.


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


## Superseding session — Unified v0.5.0 desktop/Web candidate

- This v0.4.1 candidate is superseded. Desktop and Web now use one shared HTML/CSS/JS frontend and FastAPI service; Qt WebEngine embeds the same frontend in a standalone desktop window.
- Shared features include visual trim, output containers/codecs, CRF, size estimates, two-pass target size, queue, progress/ETA, directory browser and diagnostics. Docker remains Web-only.
- Full local suite: 32 passed; Ruff, compileall, JS syntax, Compose config and license collection passed. Frozen Qt WebEngine bundle smoke passed; no missing ELF libraries.
- Candidate DEB: `dist/video-converter_0.5.0_amd64.deb`, 141 MB, installed size 432 MB; SHA256 `487cf444c58bea759a7d69cb6a6177a9427efe93c2fdd4ccdb47a606828c5467`. APT simulation upgrades installed 0.4.1 without removals; installation still pending.
- Old duplicate launcher `/home/amirabbas/.local/share/applications/video-converter-web.desktop` must be removed after upgrade; APT replaces the package-owned desktop entry.
- Docker Web container 0.4.0 is being rebuilt as 0.5.0 with bind-mounted input/output/logs preserved.
- Cross-platform workflows and bilingual docs are updated. No commit/push/PR/tag/release yet. See the latest `docs/DEVELOPMENT_LOG.md` and `HANDOFF.md` for current acceptance gates.
