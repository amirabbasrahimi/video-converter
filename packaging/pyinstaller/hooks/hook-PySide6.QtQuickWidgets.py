"""Collect only QtQuickWidgets dependencies used by imported Qt modules."""
from pathlib import Path

from PyInstaller.utils.hooks.qt import add_qt6_dependencies

hiddenimports, binaries, datas = add_qt6_dependencies(__file__)
_EXCLUDED_OPTIONAL_MODULES = ("Quick3D", "SerialPort", "VirtualKeyboard")
_ALLOWED_TRANSLATION_SUFFIXES = ("_en.qm", "_fa.qm", "_nl.qm")
binaries = [
    entry
    for entry in binaries
    if not any(module in Path(entry[0]).name for module in _EXCLUDED_OPTIONAL_MODULES)
]
datas = [
    entry
    for entry in datas
    if "translations" not in Path(entry[1]).parts
    or Path(entry[0]).name.endswith(_ALLOWED_TRANSLATION_SUFFIXES)
]
