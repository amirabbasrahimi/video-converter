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
)
OPTIONAL_RESOURCE_FILES = (
    "qtwebengine_devtools_resources.pak",
    "v8_context_snapshot.bin",
    "v8_context_snapshot.arm64.bin",
    "v8_context_snapshot.x86_64.bin",
)


def _find_resource_files(search_roots: tuple[Path, ...]) -> dict[str, Path]:
    """Find required WebEngine files in framework or wheel-specific layouts."""
    candidates = tuple(
        root / relative
        for root in search_roots
        for relative in (
            Path("resources"),
            Path("Qt/lib/QtWebEngineCore.framework/Resources"),
            Path("Qt/lib/QtWebEngineCore.framework/Versions/A/Resources"),
        )
    )
    for candidate in candidates:
        if candidate.is_dir() and all((candidate / name).is_file() for name in RESOURCE_FILES):
            return {name: candidate / name for name in RESOURCE_FILES}

    matches = {
        name: sorted(
            path for root in search_roots for path in root.rglob(name) if path.is_file()
        )
        for name in RESOURCE_FILES
    }
    missing = [name for name, paths in matches.items() if not paths]
    if missing:
        existing = [str(candidate) for candidate in candidates if candidate.is_dir()]
        raise SystemExit(
            "Qt WebEngine required resource files are missing: " + ", ".join(missing)
            + ("; searched existing directories: " + "; ".join(existing) if existing else "")
        )

    parent_frequency = Counter(path.parent for paths in matches.values() for path in paths)
    preferred_parent = max(parent_frequency, key=lambda parent: (parent_frequency[parent], str(parent)))
    return {
        name: min(paths, key=lambda path: (path.parent != preferred_parent, str(path)))
        for name, paths in matches.items()
    }


def _find_locales_directory(search_roots: tuple[Path, ...]) -> Path:
    """Locate a non-empty Qt WebEngine locale directory in supported wheel layouts."""
    candidates = tuple(
        root / relative
        for root in search_roots
        for relative in (
            Path("resources/qtwebengine_locales"),
            Path("resources/locales"),
            Path("Qt/lib/QtWebEngineCore.framework/Resources/qtwebengine_locales"),
            Path("Qt/lib/QtWebEngineCore.framework/Resources/locales"),
            Path("Qt/translations/qtwebengine_locales"),
        )
    )
    discovered = [path for path in candidates if path.is_dir() and any(path.glob("*.pak"))]
    if not discovered:
        for root in search_roots:
            for directory_name in ("qtwebengine_locales", "locales"):
                discovered.extend(
                    path for path in root.rglob(directory_name)
                    if path.is_dir() and any(path.glob("*.pak"))
                )
    if not discovered:
        raise SystemExit(
            "Qt WebEngine locales directory is missing or empty; checked: "
            + "; ".join(str(path) for path in candidates)
        )
    return min(set(discovered), key=str)


def _find_optional_resources(search_roots: tuple[Path, ...]) -> dict[str, Path]:
    """Find optional V8 snapshots and devtools resources when the wheel ships them."""
    found: dict[str, Path] = {}
    for name in OPTIONAL_RESOURCE_FILES:
        matches = sorted(
            path for root in search_roots for path in root.rglob(name) if path.is_file()
        )
        if matches:
            found[name] = matches[0]
    return found


def install_webengine_resources(qt_root: Path, bundle: Path) -> Path:
    """Copy Qt WebEngine resources to the canonical macOS app Resources directory."""
    qt_root = Path(qt_root).resolve()
    bundle = Path(bundle).resolve()
    search_roots = (qt_root, qt_root.parent)
    source_files = _find_resource_files(search_roots)
    source_locales = _find_locales_directory(search_roots)
    optional_files = _find_optional_resources(search_roots)
    app_resources = bundle / "Contents" / "Resources"
    app_resources.mkdir(parents=True, exist_ok=True)

    for name, source_file in {**source_files, **optional_files}.items():
        shutil.copy2(source_file, app_resources / name)

    # macOS Qt WebEngine looks for locale .pak files directly in Contents/Resources.
    shutil.copytree(source_locales, app_resources, dirs_exist_ok=True)

    source_translations = qt_root / "translations"
    if source_translations.is_dir():
        target_translations = app_resources / "translations"
        target_translations.mkdir(parents=True, exist_ok=True)
        for translation in source_translations.glob("qtwebengine_*.qm"):
            shutil.copy2(translation, target_translations / translation.name)

    missing = [name for name in RESOURCE_FILES if not (app_resources / name).is_file()]
    if missing:
        raise SystemExit(f"Failed to install Qt WebEngine required resources: {', '.join(missing)}")
    if not any(app_resources.glob("*.pak")):
        raise SystemExit("Qt WebEngine locale resources were installed but no .pak files were found.")

    optional_names = ", ".join(sorted(optional_files)) or "none (not shipped by this Qt build)"
    print(f"Installed Qt WebEngine resources into {app_resources}; optional resources: {optional_names}")
    return app_resources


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
