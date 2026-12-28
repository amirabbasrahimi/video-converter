"""Ensure the macOS PyInstaller app contains Qt WebEngine runtime resources."""

from __future__ import annotations

import shutil
import sys
from collections import Counter
from pathlib import Path

RESOURCE_FILES = (
    "icudtl.dat",
    "qtwebengine_resources.pak",
    "qtwebengine_resources_100p.pak",
    "qtwebengine_resources_200p.pak",
    "v8_context_snapshot.bin",
)


def _find_resource_files(qt_root: Path) -> dict[str, Path]:
    """Find required WebEngine files in framework or wheel-specific layouts."""
    candidates = (
        qt_root / "resources",
        qt_root / "lib" / "QtWebEngineCore.framework" / "Resources",
        qt_root / "lib" / "QtWebEngineCore.framework" / "Versions" / "A" / "Resources",
    )
    for candidate in candidates:
        if candidate.is_dir() and all((candidate / name).is_file() for name in RESOURCE_FILES):
            return {name: candidate / name for name in RESOURCE_FILES}

    matches = {
        name: sorted(path for path in qt_root.rglob(name) if path.is_file())
        for name in RESOURCE_FILES
    }
    missing = [name for name, paths in matches.items() if not paths]
    if missing:
        existing = [str(candidate) for candidate in candidates if candidate.is_dir()]
        raise SystemExit(
            "Qt WebEngine resource files are missing: " + ", ".join(missing)
            + ("; searched existing directories: " + "; ".join(existing) if existing else "")
        )

    parent_frequency = Counter(path.parent for paths in matches.values() for path in paths)
    preferred_parent = max(parent_frequency, key=lambda parent: (parent_frequency[parent], str(parent)))
    return {
        name: min(paths, key=lambda path: (path.parent != preferred_parent, str(path)))
        for name, paths in matches.items()
    }


def _find_locales_directory(qt_root: Path) -> Path:
    """Locate a non-empty Qt WebEngine locale directory in supported wheel layouts."""
    candidates = (
        qt_root / "resources" / "qtwebengine_locales",
        qt_root / "resources" / "locales",
        qt_root / "lib" / "QtWebEngineCore.framework" / "Resources" / "qtwebengine_locales",
        qt_root / "lib" / "QtWebEngineCore.framework" / "Resources" / "locales",
        qt_root / "translations" / "qtwebengine_locales",
    )
    discovered = [
        path for path in candidates
        if path.is_dir() and any(path.glob("*.pak"))
    ]
    if not discovered:
        for directory_name in ("qtwebengine_locales", "locales"):
            discovered.extend(
                path for path in qt_root.rglob(directory_name)
                if path.is_dir() and any(path.glob("*.pak"))
            )
    if not discovered:
        raise SystemExit(
            "Qt WebEngine locales directory is missing or empty; checked: "
            + "; ".join(str(path) for path in candidates)
        )
    return min(set(discovered), key=str)


def install_webengine_resources(qt_root: Path, bundle: Path) -> Path:
    """Copy the complete Qt WebEngine resource set into its framework bundle."""
    qt_root = Path(qt_root).resolve()
    bundle = Path(bundle).resolve()
    source_files = _find_resource_files(qt_root)
    source_locales = _find_locales_directory(qt_root)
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
    framework_resources.mkdir(parents=True, exist_ok=True)

    for name, source_file in source_files.items():
        shutil.copy2(source_file, framework_resources / name)

    target_locales = framework_resources / "qtwebengine_locales"
    shutil.copytree(source_locales, target_locales, dirs_exist_ok=True)

    source_translations = qt_root / "translations"
    if source_translations.is_dir():
        target_translations = framework_resources / "translations"
        target_translations.mkdir(parents=True, exist_ok=True)
        for translation in source_translations.glob("qtwebengine_*.qm"):
            shutil.copy2(translation, target_translations / translation.name)

    missing = [name for name in RESOURCE_FILES if not (framework_resources / name).is_file()]
    if missing:
        raise SystemExit(f"Failed to install Qt WebEngine resource files: {', '.join(missing)}")
    if not any(target_locales.iterdir()):
        raise SystemExit("Qt WebEngine locale directory was installed but is empty.")

    print(f"Installed Qt WebEngine resources into {framework_resources}")
    return framework_resources


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: ensure-macos-webengine-resources.py APP_BUNDLE", file=sys.stderr)
        return 2

    try:
        import PySide6
    except ImportError as exc:
        raise SystemExit("PySide6 must be installed before packaging the macOS app.") from exc

    bundle = Path(sys.argv[1])
    if not bundle.is_dir() or bundle.suffix != ".app":
        raise SystemExit(f"macOS application bundle does not exist: {bundle}")

    install_webengine_resources(Path(PySide6.__file__).resolve().parent / "Qt", bundle)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
