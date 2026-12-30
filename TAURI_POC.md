# Tauri Desktop Shell Proof of Concept

This is an isolated Linux-first experiment. It does not replace the current Qt desktop application or change the v0.5.2 release.

## Architecture

- Tauri 2 provides the native desktop window and system WebView.
- A standalone PyInstaller backend sidecar runs the existing FastAPI Web application on an ephemeral `127.0.0.1` port.
- The window loads the shared frontend from that loopback-only backend, so the existing trim preview, upload, output-folder browser, queue, conversion, logs and cancellation APIs remain the parity baseline.
- FFmpeg/FFprobe remain external system dependencies, exactly as in the current desktop package.
- The Rust shell owns sidecar lifecycle: allocate a loopback port, launch backend, poll `/api/health`, open the WebView, and terminate the backend on application exit.

## Security boundaries

- Backend binds only to `127.0.0.1`; it is not exposed to the LAN.
- No remote page is loaded by the Tauri window.
- The current FastAPI local-only request guard remains enabled.
- The backend executable path can be overridden only through the explicit `VIDEO_CONVERTER_BACKEND` environment variable for development/testing.
- The app does not expose a JavaScript shell-execution API.

## Build and test

The `Tauri Desktop Shell POC (Linux)` workflow builds a standalone Python backend, embeds it as a Tauri resource, creates a Linux DEB and records package metadata. The generated DEB is a CI artifact only; it is not a public release.

## Acceptance gates before any migration decision

1. Install and launch the DEB on a clean supported Ubuntu system.
2. Verify backend startup, readiness polling, window close and orphan-process cleanup.
3. Run the existing shared-UI desktop smoke test plus full API regression.
4. Verify trim preview, trim accuracy, CRF, Smart Quality, target-size mode, output browse, progress, cancellation and logs.
5. Measure compressed DEB size, installed size, cold/warm startup, idle RSS and peak RSS against the Qt v0.5.2 baseline on the same host.
6. Validate Windows WebView2 and macOS WKWebView before considering cross-platform migration. Linux WebKitGTK is a system dependency and must be documented.
7. Do not remove the Qt application until all release-critical behavior has parity and a rollback path.
