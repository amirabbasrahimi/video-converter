import os
import tempfile
import unittest

os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu --disable-dev-shm-usage")
os.environ.setdefault("VIDEO_CONVERTER_LOG_DIR", os.path.join(tempfile.gettempdir(), "video-converter-test-logs"))

from PySide6.QtWidgets import QApplication

from videoconverter.desktop import (
    DesktopWindow,
    LocalWebServer,
    _decode_smoke_diagnostics,
    _smoke_test,
)


class EmbeddedDesktopIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(["VideoConverterTests"])

    def test_native_window_embeds_the_shared_full_feature_web_interface(self):
        server = LocalWebServer()
        try:
            server.start()
            self.assertTrue(server.url.startswith("http://127.0.0.1:"))
            self.assertNotEqual(server.port, 8765)
            window = DesktopWindow(server)
            _smoke_test(self.app, window, timeout_ms=30_000)
        finally:
            server.stop()

class DesktopSmokeDiagnosticsTests(unittest.TestCase):
    def test_empty_webengine_result_is_treated_as_not_ready(self):
        self.assertIsNone(_decode_smoke_diagnostics(""))
        self.assertIsNone(_decode_smoke_diagnostics("  "))
        self.assertIsNone(_decode_smoke_diagnostics(None))

    def test_json_diagnostics_are_decoded(self):
        self.assertEqual(_decode_smoke_diagnostics('{"status":"ok"}'), {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
