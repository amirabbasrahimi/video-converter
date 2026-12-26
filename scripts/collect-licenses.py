#!/usr/bin/env python3
"""Collect licenses for the desktop runtime dependency closure."""

from __future__ import annotations

import re
import sys
from importlib.metadata import distributions
from pathlib import Path
from shutil import copy2

from packaging.markers import default_environment
from packaging.requirements import Requirement

ROOT_DISTRIBUTIONS = {
    "pyside6-essentials",
    "pyside6-addons",
    "pyside6-webengine",
    "shiboken6",
    "fastapi",
    "starlette",
    "uvicorn",
    "python-multipart",
    "pyinstaller",
}
LICENSE_NAME = re.compile(r"^(license|licence|copying|notice)([-_.].*)?$", re.IGNORECASE)


def normalized(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def runtime_dependency_closure(available: dict[str, object]) -> set[str]:
    pending = list(ROOT_DISTRIBUTIONS)
    selected: set[str] = set()
    environment = default_environment()
    while pending:
        key = normalized(pending.pop())
        if key in selected or key not in available:
            continue
        selected.add(key)
        distribution = available[key]
        for requirement_text in distribution.requires or []:
            requirement = Requirement(requirement_text)
            if requirement.marker and not requirement.marker.evaluate(environment=environment):
                continue
            dependency = normalized(requirement.name)
            if dependency in available and dependency not in selected:
                pending.append(dependency)
    return selected


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: collect-licenses.py DESTINATION", file=sys.stderr)
        return 2

    repository_root = Path(__file__).resolve().parents[1]
    destination = Path(sys.argv[1]).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    available = {
        normalized(distribution.metadata.get("Name", "unknown")): distribution
        for distribution in distributions()
    }
    selected = runtime_dependency_closure(available)
    records: list[tuple[str, str, str, list[str]]] = []

    for key in sorted(selected):
        distribution = available[key]
        name = distribution.metadata.get("Name", "unknown")
        version = distribution.version
        license_expression = (
            distribution.metadata.get("License-Expression")
            or distribution.metadata.get("License")
            or "See included upstream license file"
        )
        copied: list[str] = []
        for entry in distribution.files or ():
            relative = Path(str(entry))
            basename = relative.name
            in_license_dir = any(part.lower() in {"license", "licenses"} for part in relative.parts)
            if not (LICENSE_NAME.match(basename) or in_license_dir):
                continue
            source = Path(distribution.locate_file(entry))
            if not source.is_file():
                continue
            target_dir = destination / key
            target_dir.mkdir(parents=True, exist_ok=True)
            target = target_dir / basename
            if target.exists():
                target = target_dir / (relative.parent.name + "-" + basename)
            copy2(source, target)
            copied.append(target.relative_to(destination).as_posix())
        records.append((name, version, license_expression, copied))

    bundled_notice_files = [
        "LGPL-2.1.txt",
        "LGPL-3.0.txt",
        "Python-PSF-2.0.txt",
        "QtWebEngine-Licensing.html",
        "Qt-Third-Party-Licenses.html",
    ]
    notice_paths: list[str] = []
    for filename in bundled_notice_files:
        source = repository_root / "packaging" / "licenses" / filename
        if not source.is_file():
            raise RuntimeError(f"Required third-party license notice is missing: {source}")
        copy2(source, destination / filename)
        notice_paths.append(filename)

    python_license_candidates = (
        Path(sys.base_prefix) / "LICENSE.txt",
        Path(sys.base_prefix) / "LICENSE",
        Path(sys.prefix) / "LICENSE.txt",
    )
    python_license = next((path for path in python_license_candidates if path.is_file()), None)
    if python_license is None:
        python_license = repository_root / "packaging" / "licenses" / "Python-PSF-2.0.txt"
    if not python_license.is_file():
        raise RuntimeError("Python PSF license text is missing from the build environment and repository.")
    copy2(python_license, destination / "Python-LICENSE.txt")

    lines = [
        "# Bundled runtime licenses",
        "",
        "This file is generated during the release build. It identifies the runtime dependency closure and the license texts shipped with this desktop bundle.",
        "",
        f"- Python {sys.version.split()[0]}: Python-LICENSE.txt and Python-PSF-2.0.txt",
        "- VideoConverter application code: MIT; see the top-level LICENSE file.",
        f"- Qt/PySide6 and Qt WebEngine notices: {', '.join(notice_paths)}",
        "- Qt WebEngine source: https://code.qt.io/cgit/qt/qtwebengine.git/tree/?h=6.140.1",
        "- PySide6 source: https://code.qt.io/cgit/pyside/pyside-setup.git/tree/?h=6.12.1",
        "",
        "The desktop bundle uses the LGPL licensing path for Qt/PySide6 and Qt WebEngine. Qt WebEngine also embeds Chromium code with additional third-party license obligations; see the included QtWebEngine licensing page and Qt third-party license catalog.",
        "",
        "| Distribution | Version | Declared license | Included files |",
        "|---|---:|---|---|",
    ]
    for name, version, license_expression, copied in records:
        included = ", ".join(copied) if copied else "Covered by the included upstream notices above."
        license_label = license_expression.replace("|", "\\|").replace(chr(10), " ")
        lines.append(f"| {name} | {version} | {license_label} | {included} |")

    (destination / "BUNDLED_LICENSES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Collected licenses for {len(records)} runtime distributions and {len(notice_paths)} Qt/LGPL notices into {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
