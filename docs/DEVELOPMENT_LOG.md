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
