import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu --disable-dev-shm-usage")
os.environ.setdefault("VIDEO_CONVERTER_LOG_DIR", os.path.join(tempfile.gettempdir(), "video-converter-test-logs"))

from PySide6.QtWidgets import QApplication

from videoconverter.desktop import (
    DesktopWindow,
    LocalWebServer,
    _configure_macos_webengine_resources,
    _decode_smoke_diagnostics,
    _smoke_test,
    main,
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

    def test_smoke_mode_exits_with_success_after_cleanup(self):
        server = Mock()
        with (
            patch("videoconverter.desktop.sys.argv", ["VideoConverter", "--smoke-test"]),
            patch("videoconverter.desktop.QApplication"),
            patch("videoconverter.desktop.LocalWebServer", return_value=server),
            patch("videoconverter.desktop.DesktopWindow"),
            patch("videoconverter.desktop._smoke_test"),
        ):
            self.assertEqual(main(), 0)
        server.start.assert_called_once()
        server.stop.assert_called_once()


class MacOSWebEngineResourceConfigurationTests(unittest.TestCase):
    def test_frozen_macos_app_uses_bundle_resources_for_engine_and_locales(self):
        with tempfile.TemporaryDirectory() as temporary:
            executable = Path(temporary) / "VideoConverter.app" / "Contents" / "MacOS" / "VideoConverter"
            resources = executable.parents[1] / "Resources"
            resources.mkdir(parents=True)
            with (
                patch.dict(os.environ, {}, clear=True),
                patch("videoconverter.desktop.sys.platform", "darwin"),
                patch.object(sys, "frozen", True, create=True),
                patch("videoconverter.desktop.sys.executable", str(executable)),
            ):
                _configure_macos_webengine_resources()
                self.assertTrue(os.path.samefile(os.environ["QTWEBENGINE_RESOURCES_PATH"], resources))
                self.assertTrue(os.path.samefile(os.environ["QTWEBENGINE_LOCALES_PATH"], resources))

    def test_non_frozen_runtime_does_not_override_qt_resource_paths(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("videoconverter.desktop.sys.platform", "darwin"),
            patch.object(sys, "frozen", False, create=True),
        ):
            _configure_macos_webengine_resources()
            self.assertNotIn("QTWEBENGINE_RESOURCES_PATH", os.environ)
            self.assertNotIn("QTWEBENGINE_LOCALES_PATH", os.environ)


class DesktopSmokeDiagnosticsTests(unittest.TestCase):
    def test_empty_webengine_result_is_treated_as_not_ready(self):
        self.assertIsNone(_decode_smoke_diagnostics(""))
        self.assertIsNone(_decode_smoke_diagnostics("  "))
        self.assertIsNone(_decode_smoke_diagnostics(None))

    def test_json_diagnostics_are_decoded(self):
        self.assertEqual(_decode_smoke_diagnostics('{"status":"ok"}'), {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
