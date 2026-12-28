"""Ensure the macOS PyInstaller app contains Qt WebEngine runtime resources."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import PySide6

RESOURCE_FILES = (
    "icudtl.dat",
    "qtwebengine_resources.pak",
    "qtwebengine_resources_100p.pak",
    "qtwebengine_resources_200p.pak",
    "v8_context_snapshot.bin",
)


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: ensure-macos-webengine-resources.py APP_BUNDLE", file=sys.stderr)
        return 2

    bundle = Path(sys.argv[1]).resolve()
    if not bundle.is_dir() or bundle.suffix != ".app":
        raise SystemExit(f"macOS application bundle does not exist: {bundle}")

    qt_root = Path(PySide6.__file__).resolve().parent / "Qt"
    source_resources = qt_root / "resources"
    source_translations = qt_root / "translations"
    framework_resources = (
        bundle
        / "Contents"
        / "Frameworks"
        / "PySide6"
        / "Qt"
        / "lib"
        / "QtWebEngineCore.framework"
        / "Resources"
    )
    if not source_resources.is_dir():
        raise SystemExit(f"Qt WebEngine resource directory is missing: {source_resources}")

    missing = [name for name in RESOURCE_FILES if not (source_resources / name).is_file()]
    if missing:
        raise SystemExit(f"Qt WebEngine resource files are missing: {', '.join(missing)}")

    framework_resources.mkdir(parents=True, exist_ok=True)
    for name in RESOURCE_FILES:
        shutil.copy2(source_resources / name, framework_resources / name)

    locales = source_resources / "locales"
    if not locales.is_dir():
        raise SystemExit(f"Qt WebEngine locales directory is missing: {locales}")
    target_locales = framework_resources / "qtwebengine_locales"
    shutil.copytree(locales, target_locales, dirs_exist_ok=True)

    if source_translations.is_dir():
        target_translations = framework_resources / "translations"
        target_translations.mkdir(parents=True, exist_ok=True)
        for translation in source_translations.glob("qtwebengine_*.qm"):
            shutil.copy2(translation, target_translations / translation.name)

    for name in RESOURCE_FILES:
        if not (framework_resources / name).is_file():
            raise SystemExit(f"Failed to install Qt WebEngine resource: {name}")

    print(f"Installed Qt WebEngine resources into {framework_resources}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
