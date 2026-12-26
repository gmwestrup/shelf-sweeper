#!/usr/bin/env python3
"""Print one version's section of CHANGELOG.md (used for the GitHub release notes).

    python tools/changelog_section.py 3.9.1

Prints the lines under "## [3.9.1] - ..." up to the next "## [" heading, without the
heading itself. Exits with code 1 if the section is missing or empty.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def section(version, text):
    text = text.replace("\r\n", "\n")
    m = re.search(rf"(?ms)^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|^\[[^\]]+\]: |\Z)", text)
    return m.group(1).strip() if m else ""


def main(argv):
    if len(argv) != 2:
        sys.exit("usage: python tools/changelog_section.py X.Y.Z")
    body = section(argv[1], (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
    if not body:
        print(f"CHANGELOG.md has no notes for version {argv[1]}", file=sys.stderr)
        sys.exit(1)
    print(body)


if __name__ == "__main__":
    main(sys.argv)
