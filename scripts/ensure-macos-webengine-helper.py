"""Ensure Qt WebEngine's macOS helper app is nested where Qt expects it."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path


def install_webengine_helper(source_app: Path, app_bundle: Path) -> Path:
    source_app = source_app.resolve()
    if not source_app.is_dir():
        raise FileNotFoundError(f"QtWebEngineProcess.app not found: {source_app}")

    source_executable = source_app / "Contents" / "MacOS" / "QtWebEngineProcess"
    if not source_executable.is_file():
        raise FileNotFoundError(f"Qt WebEngine helper executable missing: {source_executable}")

    destination = (
        app_bundle
        / "Contents"
        / "Frameworks"
        / "PySide6"
        / "Qt"
        / "lib"
        / "QtWebEngineCore.framework"
        / "Helpers"
        / "QtWebEngineProcess.app"
    )
    helpers_directory = destination.parent
    if helpers_directory.is_symlink() and not helpers_directory.exists() or helpers_directory.exists() and not helpers_directory.is_dir():
        helpers_directory.unlink()
    helpers_directory.mkdir(parents=True, exist_ok=True)
    if destination.is_symlink() or destination.is_file():
        destination.unlink()
    elif destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source_app, destination, symlinks=True)

    executable = destination / "Contents" / "MacOS" / "QtWebEngineProcess"
    executable.chmod(executable.stat().st_mode | 0o111)
    return executable


def main() -> int:
    try:
        import PySide6
    except ImportError as exc:
        raise SystemExit("PySide6 must be installed before packaging the macOS app.") from exc

    pyside_root = Path(PySide6.__file__).resolve().parent
    candidates = sorted(pyside_root.rglob("QtWebEngineProcess.app"))
    if not candidates:
        raise SystemExit(f"QtWebEngineProcess.app was not found under {pyside_root}")

    app_bundle = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("dist/VideoConverter.app")
    failures = []
    for candidate in candidates:
        try:
            executable = install_webengine_helper(candidate, app_bundle)
        except FileNotFoundError as exc:
            failures.append(str(exc))
            continue
        print(f"Installed Qt WebEngine helper: {executable}")
        return 0

    raise SystemExit("\n".join(failures) or "No usable Qt WebEngine helper app found.")


if __name__ == "__main__":
    raise SystemExit(main())
