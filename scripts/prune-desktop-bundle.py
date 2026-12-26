"""Remove unused optional Qt modules and plugins from a PyInstaller bundle.

QtWebEngineWidgets links to QtQuickWidgets, so that library is retained.
The app does not use QtQuick3D, QtVirtualKeyboard, QtSerialPort or the
QtWebEngineQuick QML integration. The optional NMEA positioning plugin also
links to QtSerialPort and is not used by VideoConverter.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

OPTIONAL_MODULE_NAMES = ("quick3d", "virtualkeyboard", "serialport", "webenginequick")
OPTIONAL_PLUGIN_TOKENS = ("qtposition_nmea",)


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: prune-desktop-bundle.py BUNDLE_DIRECTORY", file=sys.stderr)
        return 2

    bundle = Path(sys.argv[1]).resolve()
    if not bundle.is_dir():
        raise SystemExit(f"Bundle directory does not exist: {bundle}")

    pyside_roots = [path for path in bundle.rglob("PySide6") if path.is_dir()]
    if not pyside_roots:
        raise SystemExit(f"No PySide6 runtime found under bundle: {bundle}")

    removed: list[str] = []
    for pyside_root in pyside_roots:
        for path in sorted(pyside_root.rglob("*"), key=lambda item: len(item.parts), reverse=True):
            name = path.name.lower()
            if not (
                any(token in name for token in OPTIONAL_MODULE_NAMES)
                or any(token in name for token in OPTIONAL_PLUGIN_TOKENS)
            ):
                continue
            if not path.parent.resolve().is_relative_to(bundle):
                raise RuntimeError(f"Refusing to prune path outside bundle: {path}")
            if path.is_symlink() or path.is_file():
                path.unlink(missing_ok=True)
                removed.append(path.relative_to(bundle).as_posix())
            elif path.is_dir():
                shutil.rmtree(path)
                removed.append(path.relative_to(bundle).as_posix())

    report = bundle / "PRUNED_OPTIONAL_QT_MODULES.txt"
    report.write_text(
        "Unused optional Qt modules/plugins excluded from this VideoConverter bundle:\n"
        + "\n".join(removed)
        + "\n",
        encoding="utf-8",
    )
    print(f"Pruned {len(removed)} unused optional Qt files/directories from {bundle}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
