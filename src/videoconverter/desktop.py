from __future__ import annotations

import json
import logging
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

# The desktop UI is local-only. Do not route loopback requests through a system HTTP proxy.
_chromium_flags = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "").strip()
if "--no-proxy-server" not in _chromium_flags:
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = f"{_chromium_flags} --no-proxy-server".strip()

import uvicorn
from PySide6.QtCore import QEventLoop, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QFileDialog, QMainWindow, QMessageBox

from . import APP_NAME, __version__


def _configure_macos_webengine_resources() -> None:
    """Point frozen macOS Qt WebEngine at the bundle's documented Resources directory."""
    if sys.platform != "darwin" or not getattr(sys, "frozen", False):
        return

    app_resources = Path(sys.executable).resolve().parents[1] / "Resources"
    if not app_resources.is_dir():
        return

    os.environ["QTWEBENGINE_RESOURCES_PATH"] = str(app_resources)
    os.environ["QTWEBENGINE_LOCALES_PATH"] = str(app_resources)


_configure_macos_webengine_resources()

logger = logging.getLogger("videoconverter.desktop")


def resource_path(relative: str) -> Path:
    bundle_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return bundle_root / relative


class LocalWebServer:
    """Run the shared FastAPI application on an ephemeral loopback-only port."""

    def __init__(self) -> None:
        from .web.app import app

        web_logger = logging.getLogger("videoconverter.web")
        if not logger.handlers:
            logger.handlers = web_logger.handlers
            logger.setLevel(web_logger.level)
            logger.propagate = False

        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._socket.bind(("127.0.0.1", 0))
        self._socket.listen(128)
        self._socket.setblocking(False)
        self.port = int(self._socket.getsockname()[1])
        self.url = f"http://127.0.0.1:{self.port}/"
        self._server = uvicorn.Server(uvicorn.Config(
            app,
            host="127.0.0.1",
            port=self.port,
            log_level="warning",
            access_log=False,
            log_config=None,
            lifespan="on",
        ))
        self._thread = threading.Thread(
            target=self._serve,
            name="VideoConverterLocalAPI",
            daemon=True,
        )

    def _serve(self) -> None:
        try:
            self._server.run(sockets=[self._socket])
        except Exception:
            logger.exception("Embedded local API server stopped unexpectedly")

    def start(self, timeout: float = 15.0) -> None:
        self._thread.start()
        deadline = time.monotonic() + timeout
        health_url = f"http://127.0.0.1:{self.port}/api/health"
        last_error: Exception | None = None
        while time.monotonic() < deadline:
            if self._server.started:
                try:
                    local_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                    with local_opener.open(health_url, timeout=1.0) as response:
                        if response.status == 200:
                            logger.info("Embedded local API ready at %s", self.url)
                            return
                except (OSError, urllib.error.URLError) as exc:
                    last_error = exc
            if not self._thread.is_alive():
                break
            time.sleep(0.05)
        self.stop()
        raise RuntimeError(f"The embedded VideoConverter service did not start: {last_error or 'startup timeout'}")

    def stop(self) -> None:
        if self._thread.is_alive():
            self._server.should_exit = True
            self._thread.join(timeout=8.0)
        try:
            self._socket.close()
        except OSError:
            pass
        if self._thread.is_alive():
            logger.error("Embedded API server did not stop within the shutdown timeout")
        else:
            logger.info("Embedded local API stopped")


class LocalOnlyPage(QWebEnginePage):
    def __init__(self, profile: QWebEngineProfile, parent, port: int) -> None:
        super().__init__(profile, parent)
        self._port = port

    def acceptNavigationRequest(self, url: QUrl, navigation_type, is_main_frame: bool) -> bool:
        if (
            url.scheme() in {"http", "https"}
            and url.host() in {"127.0.0.1", "localhost"}
            and url.port() == self._port
        ):
            return True
        if url.scheme() in {"https", "mailto"}:
            QDesktopServices.openUrl(url)
        return False


class DesktopWindow(QMainWindow):
    def __init__(self, server: LocalWebServer) -> None:
        super().__init__()
        self.server = server
        self.setWindowTitle(f"{APP_NAME} — Video converter & compressor")
        self.setWindowIcon(QIcon(str(resource_path("assets/app.ico"))))
        self.resize(1240, 900)
        self.setMinimumSize(900, 680)

        self.view = QWebEngineView(self)
        profile = QWebEngineProfile.defaultProfile()
        page = LocalOnlyPage(profile, self.view, server.port)
        self.view.setPage(page)
        settings = page.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows, False)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, False)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, False)
        self.view.setAcceptDrops(True)
        self.setCentralWidget(self.view)

        profile.downloadRequested.connect(self._handle_download)
        page.renderProcessTerminated.connect(self._handle_renderer_exit)
        self.view.loadFinished.connect(self._handle_load_finished)
        self.view.setUrl(QUrl(server.url))

    def _handle_download(self, download) -> None:
        suggested = download.downloadFileName() or "video-converter-logs.txt"
        target, _ = QFileDialog.getSaveFileName(
            self,
            "Save VideoConverter file",
            str(Path.home() / "Downloads" / suggested),
            "Log files (*.txt);;All files (*)",
        )
        if not target:
            download.cancel()
            return
        destination = Path(target)
        download.setDownloadDirectory(str(destination.parent))
        download.setDownloadFileName(destination.name)
        download.accept()

    def _handle_load_finished(self, ok: bool) -> None:
        if not ok:
            logger.error("Shared Web interface failed to load inside the desktop window")
            QMessageBox.critical(
                self,
                APP_NAME,
                "VideoConverter could not load its interface. Check the application log and restart the app.",
            )
            return
        logger.info("Shared Web interface loaded in the native desktop window")

    def _handle_renderer_exit(self, status, exit_code: int) -> None:
        logger.error("Qt WebEngine renderer terminated: status=%s exit_code=%s", status, exit_code)
        QMessageBox.critical(
            self,
            APP_NAME,
            "The application interface stopped unexpectedly. Restart VideoConverter.",
        )

    def closeEvent(self, event) -> None:
        event.accept()


def _decode_smoke_diagnostics(value: object) -> dict | None:
    """Decode Qt WebEngine's JSON callback; empty values mean JS is not ready yet."""
    if value is None:
        return None
    if isinstance(value, str):
        payload = value.strip()
        if not payload or payload in {"undefined", "null"}:
            return None
        decoded = json.loads(payload)
    else:
        decoded = value
    return decoded if isinstance(decoded, dict) else None


def _smoke_test(app: QApplication, window: DesktopWindow, timeout_ms: int = 20_000) -> None:
    loop = QEventLoop()
    result: dict[str, object] = {"loaded": False, "diagnostics": None}

    def poll_diagnostics() -> None:
        window.view.page().runJavaScript(
            "window.__vcSmokeDiagnostics ? JSON.stringify(window.__vcSmokeDiagnostics) : null",
            on_diagnostics,
        )

    def on_load(ok: bool) -> None:
        if not ok:
            result["loaded"] = False
            loop.quit()
            return
        result["loaded"] = True
        script = """(async () => {
          try {
            const health = await fetch('/api/health', {cache: 'no-store'}).then(response => {
              if (!response.ok) throw new Error('Health endpoint returned HTTP ' + response.status);
              return response.json();
            });
            window.__vcSmokeDiagnostics = {
              title: document.title,
              health,
              targetSize: [...document.querySelectorAll('#mode option')].some(option => option.value === 'target'),
              trimEditor: Boolean(document.querySelector('#trim-dialog')),
              trimPreviewCodec: document.createElement('video').canPlayType('video/webm; codecs="vp8, opus"'),
              outputFormats: [...document.querySelectorAll('#container option')].map(option => option.value),
              qualityControl: Boolean(document.querySelector('#quality')),
              diagnostics: Boolean(document.querySelector('#logs-content'))
            };
          } catch (error) {
            window.__vcSmokeDiagnostics = {error: String(error)};
          }
        })()"""
        window.view.page().runJavaScript(script)
        QTimer.singleShot(100, poll_diagnostics)

    def on_diagnostics(value) -> None:
        try:
            diagnostics = _decode_smoke_diagnostics(value)
        except json.JSONDecodeError as exc:
            result["diagnostics"] = {
                "error": f"Invalid JSON from desktop UI diagnostics: {exc}; value={value!r}"
            }
            loop.quit()
            return
        if diagnostics is None:
            QTimer.singleShot(100, poll_diagnostics)
            return
        result["diagnostics"] = diagnostics
        loop.quit()

    window.view.loadFinished.connect(on_load)
    window.show()
    QTimer.singleShot(timeout_ms, loop.quit)
    loop.exec()
    window.view.loadFinished.disconnect(on_load)

    if not result["loaded"]:
        raise RuntimeError("The shared Web UI did not load inside Qt WebEngine.")
    diagnostics = result["diagnostics"]
    if not isinstance(diagnostics, dict):
        raise TypeError("The desktop UI did not return its feature diagnostics before timeout.")
    if diagnostics.get("error"):
        raise RuntimeError(f"The embedded desktop API check failed: {diagnostics['error']}")
    health = diagnostics.get("health", {})
    expected_formats = {"mp4", "mkv", "mov", "avi", "webm"}
    failures = []
    if diagnostics.get("title") != "VideoConverter — Local Web Studio":
        failures.append("Unexpected application page title")
    if not isinstance(health, dict) or health.get("status") != "ok":
        failures.append("Local conversion API health check failed")
    if isinstance(health, dict) and not health.get("ffmpeg_available"):
        failures.append("FFmpeg is unavailable")
    if isinstance(health, dict) and not health.get("ffprobe_available"):
        failures.append("FFprobe is unavailable")
    if not diagnostics.get("targetSize"):
        failures.append("Target-size mode is missing")
    if not diagnostics.get("trimEditor"):
        failures.append("Visual trim editor is missing")
    if not diagnostics.get("trimPreviewCodec"):
        failures.append("Qt WebEngine cannot decode the VP8/Opus trim preview format")
    if not expected_formats.issubset(set(diagnostics.get("outputFormats", []))):
        failures.append("One or more output formats are missing")
    if not diagnostics.get("qualityControl") or not diagnostics.get("diagnostics"):
        failures.append("Quality or diagnostic controls are missing")
    if failures:
        raise RuntimeError("Desktop feature-parity smoke test failed: " + "; ".join(failures))
    logger.info(
        "Desktop parity smoke passed: target-size, visual trim, formats=%s, diagnostics, FFmpeg and FFprobe",
        ",".join(sorted(expected_formats)),
    )
    window.close()
    app.processEvents()


def main() -> int:
    """Run the native desktop shell and return a process exit code."""
    smoke_test = "--smoke-test" in sys.argv[1:]
    app = QApplication([sys.argv[0]])
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setWindowIcon(QIcon(str(resource_path("assets/app.ico"))))

    server = LocalWebServer()
    exit_code = 0
    try:
        server.start()
        window = DesktopWindow(server)
        if smoke_test:
            _smoke_test(app, window)
        else:
            window.show()
            app.aboutToQuit.connect(server.stop)
            exit_code = app.exec()
    except Exception as exc:
        logger.exception("Could not start the native desktop application")
        if not smoke_test:
            QMessageBox.critical(None, APP_NAME, str(exc))
        exit_code = 1
    finally:
        server.stop()
    return int(exit_code)


if __name__ == "__main__":
    raise SystemExit(main())
