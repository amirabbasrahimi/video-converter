"""Collect QtPositioning dependencies with only English, Persian, and Dutch translations."""
from pathlib import Path

from PyInstaller.utils.hooks.qt import add_qt6_dependencies

hiddenimports, binaries, datas = add_qt6_dependencies(__file__)
_EXCLUDED_MODULES = ("PySide6.QtQuick3D", "PySide6.QtSerialPort", "PySide6.QtVirtualKeyboard", "PySide6.QtQuickWidgets")
_EXCLUDED_BINARY_NAMES = ("Quick3D", "SerialPort", "VirtualKeyboard", "QuickWidgets", "libqtvirtualkeyboardplugin")
_ALLOWED_TRANSLATION_SUFFIXES = ("_en.qm", "_fa.qm", "_nl.qm")
hiddenimports = [entry for entry in hiddenimports if not any(module in entry for module in _EXCLUDED_MODULES)]
binaries = [
    entry
    for entry in binaries
    if not any(module in Path(entry[0]).name for module in _EXCLUDED_BINARY_NAMES)
    and "/qmltooling/" not in entry[0]
]
datas = [
    entry
    for entry in datas
    if "translations" not in Path(entry[1]).parts
    or Path(entry[0]).name.endswith(_ALLOWED_TRANSLATION_SUFFIXES)
]
