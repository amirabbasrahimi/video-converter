"""Validate that all release-facing version declarations stay synchronized."""

from __future__ import annotations

import os
import re
from pathlib import Path

import tomllib

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    with (ROOT / "pyproject.toml").open("rb") as project_file:
        version = tomllib.load(project_file)["project"]["version"]

    expected = {
        "src/videoconverter/__init__.py": rf'^__version__ = "{re.escape(version)}"$',
        "docker-compose.web.yml": rf"^    image: video-converter-web:{re.escape(version)}$",
        "packaging/windows/installer.iss": rf'^  #define AppVersion "{re.escape(version)}"$',
        "README.md": rf"docs/RELEASE_NOTES_v{re.escape(version)}\.md",
        "README.fa.md": rf"docs/RELEASE_NOTES_v{re.escape(version)}\.fa\.md",
        ".github/workflows/release.yml": rf"body_path: docs/RELEASE_NOTES_v{re.escape(version)}\.md",
    }
    failures = []
    for relative_path, pattern in expected.items():
        path = ROOT / relative_path
        content = path.read_text(encoding="utf-8")
        if not re.search(pattern, content, flags=re.MULTILINE):
            failures.append(f"{relative_path}: missing synchronized version {version}")

    for suffix in (".md", ".fa.md"):
        path = ROOT / "docs" / f"RELEASE_NOTES_v{version}{suffix}"
        if not path.is_file():
            failures.append(f"{path.relative_to(ROOT)}: release notes missing")

    if os.environ.get("GITHUB_REF_TYPE") == "tag":
        tag = os.environ.get("GITHUB_REF_NAME", "")
        if tag != f"v{version}":
            failures.append(f"Git tag {tag!r} does not match project version v{version}")

    if failures:
        raise SystemExit("\n".join(failures))
    print(f"Release version synchronized: v{version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
