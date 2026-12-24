# VideoConverter 0.4.0-rc.3

This is a prerelease for testing. It is not yet a stable release.

## Downloads

- **Windows installer:** `VideoConverter-Setup-0.4.0.exe`
- **Windows portable:** `VideoConverter-Portable-Windows-x64.zip`
- **Ubuntu 24.04 amd64:** `video-converter_0.4.0_amd64.deb`
- **Integrity:** `SHA256SUMS`

## Web edition changes

- Output containers: MP4, MKV, MOV, AVI and WebM.
- H.264 and H.265 for MP4/MKV/MOV/AVI; VP9 for WebM.
- Trim start/end controls with duration validation.
- CRF quality mode and two-pass target-size mode.
- Approximate output-size range, elapsed time, ETA after sufficient progress, FPS and encoder speed.
- Local rotating application logs with a collapsible viewer and log export.
- Simplified page layout; decorative hero artwork and redundant step labels removed.

## Desktop packages

The Windows installer, portable package and Debian package contain the native PySide6 desktop application. The native desktop UI retains the existing MP4/H.264/H.265 workflow in this release; the new container, trim and target-size controls are currently in the local Web interface. Desktop UI parity is a follow-up item.

The Debian package targets Ubuntu 24.04 amd64. It depends on system FFmpeg and the Qt/X11 runtime libraries declared in its package metadata. Windows bundles include FFmpeg license and build-configuration notices under the installed application's `licenses` directory.

## Important limitations

- Target size is a two-pass bitrate target; exact output bytes are not guaranteed. The UI reports significant target deviations after encoding.
- Output-size estimates are broad approximations, not promises.
- Container/codec compatibility is intentionally restricted to combinations supported by this application.
- macOS native packaging is not included.
- This is an unsigned prerelease. Verify SHA256SUMS and test on non-critical sample files before regular use.
