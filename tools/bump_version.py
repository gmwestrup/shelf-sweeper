#!/usr/bin/env python3
"""Bump the Shelf Sweeper version everywhere it appears.

    python tools/bump_version.py 3.9.2

Updates:
  - APP_VERSION in windows/shelf_sweeper.pyw and docker/shelf_sweeper.pyw
  - the version badge in README.md
  - CHANGELOG.md: the notes under "## [Unreleased]" become "## [3.9.2] - <today>",
    a fresh empty "## [Unreleased]" goes on top, and the compare links at the bottom are fixed.

Then commit and push to main (GitHub Desktop: Commit to main, Push origin).
The Release workflow (.github/workflows/release.yml) builds the release by itself.
"""
import datetime
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO_URL = "https://github.com/gmwestrup/shelf-sweeper"
VERSION_FILES = ("windows/shelf_sweeper.pyw", "docker/shelf_sweeper.pyw")


def vtuple(v):
    return tuple(int(x) for x in v.split("."))


def read(rel):
    return (ROOT / rel).read_bytes().decode("utf-8")


def write(rel, text):
    (ROOT / rel).write_bytes(text.encode("utf-8"))      # keep the file's own line endings


def main(argv):
    if len(argv) != 2 or not re.fullmatch(r"\d+\.\d+\.\d+", argv[1]):
        sys.exit("usage: python tools/bump_version.py X.Y.Z")
    new = argv[1]
    today = datetime.date.today().isoformat()

    # --- current version, and it must agree everywhere before we start
    current = set()
    for rel in VERSION_FILES:
        m = re.search(r'(?m)^APP_VERSION = "([^"]+)"', read(rel))
        if not m:
            sys.exit(f"could not find APP_VERSION in {rel}")
        current.add(m.group(1))
    if len(current) != 1:
        sys.exit(f"the editions disagree on the version: {sorted(current)} - fix that first")
    old = current.pop()
    if vtuple(new) <= vtuple(old):
        sys.exit(f"{new} is not newer than the current version {old}")

    # --- changelog first, so nothing is changed if it is not ready
    cl = read("CHANGELOG.md")
    nl = "\r\n" if "\r\n" in cl else "\n"
    cl = cl.replace("\r\n", "\n")
    m = re.search(r"(?ms)^## \[Unreleased\][ \t]*\n(.*?)(?=^## \[)", cl)
    if not m:
        sys.exit("CHANGELOG.md: could not find '## [Unreleased]' followed by an earlier version section")
    notes = m.group(1).strip("\n")
    if not re.search(r"(?m)^\s*[-*]\s+\S", notes):
        sys.exit("CHANGELOG.md: add what changed under '## [Unreleased]' first (at least one '- ' line)")
    if re.search(rf"(?m)^## \[{re.escape(new)}\]", cl):
        sys.exit(f"CHANGELOG.md already has a section for {new}")
    cl = cl[:m.start()] + f"## [Unreleased]\n\n## [{new}] - {today}\n\n{notes}\n\n" + cl[m.end():]
    links = re.compile(r"(?m)^\[Unreleased\]: .*$")
    if not links.search(cl):
        sys.exit("CHANGELOG.md: missing the '[Unreleased]: ...' link at the bottom")
    cl = links.sub(f"[Unreleased]: {REPO_URL}/compare/v{new}...HEAD\n"
                   f"[{new}]: {REPO_URL}/compare/v{old}...v{new}", cl, count=1)

    # --- version files
    for rel in VERSION_FILES:
        s, n = re.subn(r'(?m)^APP_VERSION = "[^"]+"', f'APP_VERSION = "{new}"', read(rel))
        if n != 1:
            sys.exit(f"could not update APP_VERSION in {rel}")
        write(rel, s)
        print("updated", rel)

    readme = read("README.md")
    readme, n = re.subn(r'alt="Version [^"]+" src="https://img\.shields\.io/badge/version-[^-]+-',
                        f'alt="Version {new}" src="https://img.shields.io/badge/version-{new}-', readme)
    if n != 1:
        sys.exit("could not find the version badge in README.md")
    write("README.md", readme)
    print("updated README.md badge")

    write("CHANGELOG.md", cl.replace("\n", nl))
    print(f"updated CHANGELOG.md: [Unreleased] notes are now [{new}] - {today}")
    print(f"\n{old} -> {new}. Commit and push to main; the release is built automatically.")


if __name__ == "__main__":
    main(sys.argv)
