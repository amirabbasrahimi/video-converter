import os
import runpy
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ensure-macos-webengine-helper.py"
install_webengine_helper = runpy.run_path(str(SCRIPT))["install_webengine_helper"]


class MacOSWebEnginePackagingTests(unittest.TestCase):
    def test_installs_qt_webengine_helper_at_qt_expected_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_app = root / "site-packages" / "QtWebEngineProcess.app"
            source_executable = source_app / "Contents" / "MacOS" / "QtWebEngineProcess"
            source_executable.parent.mkdir(parents=True)
            source_executable.write_bytes(b"test-helper")
            source_executable.chmod(0o644)
            bundle = root / "VideoConverter.app"
            (bundle / "Contents").mkdir(parents=True)

            installed = install_webengine_helper(source_app, bundle)

            self.assertTrue(installed.is_file())
            self.assertEqual(installed.read_bytes(), b"test-helper")
            if os.name != "nt":
                self.assertTrue(installed.stat().st_mode & 0o111)
            self.assertEqual(
                installed.relative_to(bundle).as_posix(),
                "Contents/Frameworks/PySide6/Qt/lib/QtWebEngineCore.framework/Helpers/QtWebEngineProcess.app/Contents/MacOS/QtWebEngineProcess",
            )

    def test_replaces_non_directory_helpers_path_created_by_bundle_tooling(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_app = root / "QtWebEngineProcess.app"
            source_executable = source_app / "Contents" / "MacOS" / "QtWebEngineProcess"
            source_executable.parent.mkdir(parents=True)
            source_executable.write_bytes(b"test-helper")
            bundle = root / "VideoConverter.app"
            helpers = (
                bundle / "Contents" / "Frameworks" / "PySide6" / "Qt" / "lib"
                / "QtWebEngineCore.framework" / "Helpers"
            )
            helpers.parent.mkdir(parents=True)
            helpers.write_text("stale-helper-link", encoding="utf-8")

            installed = install_webengine_helper(source_app, bundle)

            self.assertTrue(installed.is_file())
            self.assertTrue(helpers.is_dir())

    def test_rejects_helper_app_without_executable(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_app = root / "QtWebEngineProcess.app"
            source_app.mkdir()
            with self.assertRaises(FileNotFoundError):
                install_webengine_helper(source_app, root / "VideoConverter.app")


if __name__ == "__main__":
    unittest.main()
