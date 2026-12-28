import os
import runpy
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT_ROOT / "scripts" / "ensure-macos-webengine-helper.py"
install_webengine_helper = runpy.run_path(str(SCRIPT))["install_webengine_helper"]
RESOURCE_SCRIPT = PROJECT_ROOT / "scripts" / "ensure-macos-webengine-resources.py"
install_webengine_resources = runpy.run_path(str(RESOURCE_SCRIPT))["install_webengine_resources"]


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


    def test_installs_resources_into_macos_app_resources_and_allows_optional_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            qt_root = root / "PySide6" / "Qt"
            source_resources = qt_root / "lib" / "QtWebEngineCore.framework" / "Resources"
            source_resources.mkdir(parents=True)
            required = ("icudtl.dat", "qtwebengine_resources.pak", "qtwebengine_resources_100p.pak", "qtwebengine_resources_200p.pak")
            for name in required:
                (source_resources / name).write_bytes(name.encode())
            source_locales = qt_root / "translations" / "qtwebengine_locales"
            source_locales.mkdir(parents=True)
            (source_locales / "en-US.pak").write_bytes(b"locale")
            optional_resources = root / "PySide6" / "resources"
            optional_resources.mkdir(parents=True)
            (optional_resources / "v8_context_snapshot.arm64.bin").write_bytes(b"arm64-snapshot")
            translations = qt_root / "translations"
            (translations / "qtwebengine_en.qm").write_bytes(b"translation")
            bundle = root / "VideoConverter.app"
            bundle.mkdir()

            installed = install_webengine_resources(qt_root, bundle)

            self.assertEqual(installed.relative_to(bundle.resolve()).as_posix(), "Contents/Resources")
            for name in required:
                self.assertEqual((installed / name).read_bytes(), name.encode())
            self.assertEqual((installed / "v8_context_snapshot.arm64.bin").read_bytes(), b"arm64-snapshot")
            self.assertEqual((installed / "en-US.pak").read_bytes(), b"locale")
            self.assertEqual((installed / "translations/qtwebengine_en.qm").read_bytes(), b"translation")

    def test_finds_webengine_resources_distributed_across_qt_framework(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            qt_root = root / "PySide6" / "Qt"
            framework = qt_root / "lib" / "QtWebEngineCore.framework" / "Versions" / "A"
            resources = framework / "Resources"
            helpers = framework / "Helpers"
            resources.mkdir(parents=True)
            helpers.mkdir(parents=True)
            for index, name in enumerate(("icudtl.dat", "qtwebengine_resources.pak", "qtwebengine_resources_100p.pak")):
                (resources / name).write_bytes(f"resource-{index}".encode())
            (helpers / "qtwebengine_resources_200p.pak").write_bytes(b"resource-3")
            locales = helpers / "qtwebengine_locales"
            locales.mkdir()
            (locales / "en-US.pak").write_bytes(b"locale")
            bundle = root / "VideoConverter.app"
            bundle.mkdir()

            installed = install_webengine_resources(qt_root, bundle)

            for name in ("icudtl.dat", "qtwebengine_resources.pak", "qtwebengine_resources_100p.pak", "qtwebengine_resources_200p.pak"):
                self.assertTrue((installed / name).is_file(), name)
            self.assertEqual((installed / "en-US.pak").read_bytes(), b"locale")
            self.assertFalse((installed / "v8_context_snapshot.bin").exists())

    def test_rejects_incomplete_macos_webengine_resource_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            qt_root = root / "PySide6" / "Qt"
            source_resources = qt_root / "lib" / "QtWebEngineCore.framework" / "Resources"
            source_resources.mkdir(parents=True)
            bundle = root / "VideoConverter.app"
            bundle.mkdir()

            with self.assertRaisesRegex(SystemExit, "resource files are missing"):
                install_webengine_resources(qt_root, bundle)

    def test_windows_packaged_smoke_waits_for_gui_process_exit(self):
        workflow = (PROJECT_ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        self.assertIn("Start-Process -FilePath", workflow)
        self.assertIn("-Wait -PassThru", workflow)
        self.assertIn("$smokeProcess.ExitCode", workflow)


if __name__ == "__main__":
    unittest.main()
