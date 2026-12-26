"""Collect Qt WebEngine runtime files, retaining the UI locales we ship."""
from pathlib import Path

from PyInstaller.utils.hooks.qt import add_qt6_dependencies, pyside6_library_info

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
webengine_binaries, webengine_datas = pyside6_library_info.collect_qtwebengine_files()
binaries += [
    entry
    for entry in webengine_binaries
    if not any(module in Path(entry[0]).name for module in _EXCLUDED_BINARY_NAMES)
]
_ALLOWED_WEBENGINE_LOCALES = {"en-US.pak", "fa.pak", "nl.pak"}
for source, destination in webengine_datas:
    source_path = Path(source)
    if source_path.name == "qtwebengine_locales" and source_path.is_dir():
        for locale_name in sorted(_ALLOWED_WEBENGINE_LOCALES):
            locale_file = source_path / locale_name
            if locale_file.is_file():
                datas.append((str(locale_file), destination))
        continue
    if "translations" in Path(destination).parts and not source_path.name.endswith(_ALLOWED_TRANSLATION_SUFFIXES):
        continue
    datas.append((source, destination))
hiddenimports += ["PySide6.QtPrintSupport"]
