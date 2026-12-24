#!/usr/bin/env python3
"""Collect runtime dependency license texts for PyInstaller release bundles."""

from __future__ import annotations

import re
import sys
from importlib.metadata import distributions
from pathlib import Path
from shutil import copy2

RUNTIME_DISTRIBUTIONS = {
    "fastapi",
    "starlette",
    "uvicorn",
    "python-multipart",
    "pydantic",
    "pydantic-core",
    "anyio",
    "idna",
    "sniffio",
    "typing-extensions",
    "annotated-types",
    "typing-inspection",
    "annotated-doc",
    "click",
    "h11",
    "colorama",
    "pyinstaller",
}

LICENSE_NAME = re.compile(r"^(license|licence|copying|notice)([-_.].*)?$", re.IGNORECASE)


def normalized(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: collect-licenses.py DESTINATION", file=sys.stderr)
        return 2

    destination = Path(sys.argv[1]).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    records: list[tuple[str, str, str, list[str]]] = []

    for distribution in sorted(distributions(), key=lambda item: normalized(item.metadata["Name"])):
        name = distribution.metadata.get("Name", "unknown")
        key = normalized(name)
        if key not in RUNTIME_DISTRIBUTIONS:
            continue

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

    python_license_candidates = (
        Path(sys.base_prefix) / "LICENSE.txt",
        Path(sys.base_prefix) / "LICENSE",
        Path(sys.prefix) / "LICENSE.txt",
    )
    python_license = next((path for path in python_license_candidates if path.is_file()), None)
    if python_license is None:
        repository_license = Path(__file__).resolve().parents[1] / "licenses" / "Python-PSF-2.0.txt"
        python_license = repository_license if repository_license.is_file() else None
    if python_license:
        target = destination / "Python-LICENSE.txt"
        copy2(python_license, target)
        python_path = target.relative_to(destination).as_posix()
    else:
        raise RuntimeError("Python PSF license text is missing from the build environment and repository.")

    lines = [
        "# Bundled runtime licenses",
        "",
        "This file is generated during the release build. License texts found in the build environment are copied into this directory.",
        "",
        f"- Python {sys.version.split()[0]}: {python_path}",
        "- VideoConverter application code: MIT; see the top-level LICENSE file.",
        "",
        "| Distribution | Version | Declared license | Included files |",
        "|---|---:|---|---|",
    ]
    for name, version, license_expression, copied in records:
        included = ", ".join(copied) if copied else "No separate license file found; see upstream project metadata."
        license_label = license_expression.replace("|", "\\|").replace(chr(10), " ")
        lines.append(f"| {name} | {version} | {license_label} | {included} |")

    (destination / "BUNDLED_LICENSES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Collected license metadata for {len(records)} runtime distributions into {destination}")
    if not python_license:
        print("WARNING: Python license text was not found in the build interpreter.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
