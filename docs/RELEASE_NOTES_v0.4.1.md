# VideoConverter 0.4.1 — superseded candidate

> This v0.4.1 candidate was not published as a stable release. Its separate Qt widget interface did not achieve feature parity. It is superseded by the v0.5.0 unified desktop/Web frontend. Keep this file as historical release-preparation context only.


## Native desktop distribution correction

This is a corrective cross-platform release. The v0.4.0 desktop downloads were wrappers for the local Web server and browser UI. That did not satisfy the intended separation between the Web edition and desktop applications.

### What changed

- Linux DEB now installs and launches the native PySide6/Qt desktop application. It does not start a Web server or open a browser.
- Windows installer and portable ZIP now package the native Qt desktop application rather than the Web launcher.
- macOS DMG and ZIP now contain the native Qt desktop application.
- Linux package is architecture-specific (`amd64`) and bundles its Python/Qt runtime with PyInstaller; APT manages FFmpeg and required system libraries.
- Desktop launchers run without a terminal window. `--smoke-test` is available for package validation.
- Fixed a native FFmpeg progress-parser failure when FFmpeg reports `out_time_us=N/A`; the worker now ignores non-numeric startup progress and cleans up child processes/streams on errors.
- The local Web edition and Docker Web deployment remain separate and retain their browser interface.

### Current desktop feature scope

Native desktop currently supports batch queue, drag-and-drop, folder import, editable output names, output-folder selection, H.264/H.265, CRF/preset controls, progress and cancellation. The visual trim editor, multi-container output, target-size mode, sample-based size estimation and expanded diagnostics remain Web-edition features until native parity is implemented.

### Downloads

- `video-converter_0.4.1_amd64.deb` — Ubuntu 24.04 x86_64 native desktop.
- `VideoConverter-Setup-0.4.1.exe` — Windows x64 native installer.
- `VideoConverter-Portable-Windows-x64.zip` — Windows x64 native portable edition.
- `VideoConverter-macOS-arm64.dmg` and ZIP — Apple Silicon native app.
- `VideoConverter-macOS-x86_64.dmg` and ZIP — Intel native app.
- `SHA256SUMS` — checksums for release assets.

### Limitations

- Windows and macOS still require FFmpeg/FFprobe installed separately and available to the application.
- Windows packages are unsigned. macOS packages are unsigned and not notarized.
- Linux DEB currently targets Ubuntu 24.04 x86_64 only.
- Native GUI feature parity with the Web edition is not yet complete.
