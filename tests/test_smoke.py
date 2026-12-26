#!/usr/bin/env python3
"""
Smoke test for Shelf Sweeper.

A guard against the failure modes that have actually bitten this project:

  1. The Windows and Docker editions drifting apart (shelf_sweeper.pyw and the
     icon must stay byte-identical in windows/ and docker/).
  2. Version numbers disagreeing between the editions, the README badge and
     CHANGELOG.md.
  3. A parser "fix" quietly breaking an earlier real-world case. The core cases
     are asserted here; tests/test_regressions.py holds 200+ more from real
     messy libraries and is run at the end.

Run:  python tests/test_smoke.py      (no pytest needed; nothing of yours is touched)
Exits non-zero on the first failed assert, or if any regression check fails.
"""
import filecmp
import importlib.machinery
import importlib.util
import os
import py_compile
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIN = os.path.join(ROOT, "windows")
DOCK = os.path.join(ROOT, "docker")


def section(title):
    print(f"\n== {title} ==")


def ok(label):
    print(f"  ok    {label}")


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def mk(path, size=1):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(b"x" * size)


# ---------------------------------------------------------------------------
section("Edition parity (Windows == Docker)")
# ---------------------------------------------------------------------------
for a, b in ((os.path.join(WIN, "shelf_sweeper.pyw"), os.path.join(DOCK, "shelf_sweeper.pyw")),
             (os.path.join(WIN, "icon.ico"), os.path.join(DOCK, "assets", "icon.ico")),
             (os.path.join(ROOT, "assets", "icon.ico"), os.path.join(WIN, "icon.ico")),
             (os.path.join(ROOT, "assets", "icon.png"), os.path.join(DOCK, "assets", "icon.png"))):
    label = f"{os.path.relpath(a, ROOT)} == {os.path.relpath(b, ROOT)}"
    assert os.path.isfile(a) and os.path.isfile(b) and filecmp.cmp(a, b, shallow=False), \
        f"{label}: files differ - copy the change into both editions"
    ok(label)

# ---------------------------------------------------------------------------
section("Byte-compile")
# ---------------------------------------------------------------------------
for rel in ("windows/shelf_sweeper.pyw", "docker/shelf_sweeper.pyw", "docker/shelf_sweeper_web.py",
            "tools/bump_version.py", "tools/changelog_section.py", "tests/test_regressions.py"):
    py_compile.compile(os.path.join(ROOT, rel), cfile=os.path.join(tempfile.gettempdir(), "ss_compile_check.pyc"),
                       doraise=True)
    ok(rel)

# ---------------------------------------------------------------------------
section("Version consistency")
# ---------------------------------------------------------------------------
VER_RE = re.compile(r'^APP_VERSION = "([^"]+)"', re.M)
v_win = VER_RE.search(read("windows", "shelf_sweeper.pyw")).group(1)
v_dock = VER_RE.search(read("docker", "shelf_sweeper.pyw")).group(1)
assert v_win == v_dock, f"windows={v_win} docker={v_dock}"
assert re.fullmatch(r"\d+\.\d+\.\d+", v_win), f"APP_VERSION '{v_win}' is not X.Y.Z"
ok(f"APP_VERSION {v_win} in both editions")
badge = re.search(r'alt="Version ([^"]+)" src="https://img\.shields\.io/badge/version-([^-]+)-', read("README.md"))
assert badge and badge.group(1) == badge.group(2) == v_win, f"README badge {badge and badge.groups()} != {v_win}"
ok("README version badge matches")
changelog = read("CHANGELOG.md")
assert re.search(rf"^## \[{re.escape(v_win)}\] - \d{{4}}-\d{{2}}-\d{{2}}$", changelog, re.M), \
    f"CHANGELOG.md has no '## [{v_win}] - YYYY-MM-DD' section"
assert "## [Unreleased]" in changelog, "CHANGELOG.md needs a '## [Unreleased]' section at the top"
ok(f"CHANGELOG.md has a dated [{v_win}] section and [Unreleased]")

# ---------------------------------------------------------------------------
section("Engine loads")
# ---------------------------------------------------------------------------
_ld = importlib.machinery.SourceFileLoader("ss", os.path.join(WIN, "shelf_sweeper.pyw"))
ss = importlib.util.module_from_spec(importlib.util.spec_from_loader("ss", _ld))
_ld.exec_module(ss)
assert ss.APP_VERSION == v_win
ok("windows/shelf_sweeper.pyw imports without opening a window")

# ---------------------------------------------------------------------------
section("Name clean-up")
# ---------------------------------------------------------------------------
assert ss.normalize_author("Rowling, J.K.") == "J. K. Rowling"
assert ss.normalize_author("Barry J hutchison") == "Barry J. Hutchison"
ok("authors: 'Last, First', initials get a dot and a space")
r = ss.parse_audio_name("Stephen Leather - Jack Nightingale 01 - Nightfall")
assert (r["authors"], r["series"], r["index"], r["title"]) == (["Stephen Leather"], "Jack Nightingale", 1.0, "Nightfall"), r
ok("parse 'Author - Series NN - Title'")
r = ss.parse_audio_name("Piers Anthony. Xanth #1. A Spell for Chameleon")
assert (r["series"], r["index"], r["title"]) == ("Xanth", 1.0, "A Spell for Chameleon"), r
ok("parse 'Author. Series #N. Title'")

# ---------------------------------------------------------------------------
section("Scanning pretend libraries")
# ---------------------------------------------------------------------------
tmp = tempfile.mkdtemp(prefix="shelf_sweeper_smoke_")
try:
    src = os.path.join(tmp, "Audiobooks")
    # disc folders of one book are joined into one item
    for d in ("CD1", "CD2"):
        for t in ("Track 01.mp3", "Track 02.mp3"):
            mk(os.path.join(src, "Terry Goodkind - Sword of Truth 01 - Wizard's First Rule (Unabridged)", d, t))
    # the SAME book twice -> one is a duplicate
    for folder in ("Shadow Saga [01] Shadow's Son - Jon Sprunk", "Jon Sprunk - Shadow's Son (Shadow Saga 1) 64kbps"):
        mk(os.path.join(src, folder, "01.mp3"), 50)
    # two DIFFERENT books with identical file names and sizes -> must NOT be merged or called duplicates
    mk(os.path.join(src, "Stephen King", "2004 - Song of Susannah (DT6 - read by George Guidall)", "x.mp3"))
    mk(os.path.join(src, "Stephen King", "1978 - Night Shift", "x.mp3"))
    # a name nobody could sort -> left out, not filed wrong
    mk(os.path.join(src, "Fan Made", "Droid World", "Side A.mp3"))
    mk(os.path.join(src, "Fan Made", "Droid World", "Side B.mp3"))

    items = ss.scan([src], "audio", os.path.join(tmp, "clean"), {}, log=lambda m: None)
    by_title = {}
    for it in items:
        by_title.setdefault(it.title, []).append(it)

    wfr = by_title["Wizard's First Rule"]
    assert len(wfr) == 1 and len(wfr[0].sources) == 4, [(i.title, len(i.sources)) for i in wfr]
    assert ss.compute_dest(wfr[0], {}).replace("\\", "/").startswith("Terry Goodkind/Sword of Truth/Wizard's First Rule")
    ok("CD1/CD2 joined into one book under Author/Series/Title")

    shadow = by_title["Shadow's Son"]
    assert len(shadow) == 2 and sum(1 for i in shadow if i.include) == 1, [(i.status, i.include) for i in shadow]
    ok("two copies of one book: one kept, one marked duplicate")

    for title in ("Song of Susannah", "Night Shift"):
        it = by_title[title]
        assert len(it) == 1 and it[0].include and "Duplicate" not in " ".join(it[0].flags), (title, it[0].flags)
    assert by_title["Song of Susannah"][0].index == 6.0 and by_title["Song of Susannah"][0].series == ""
    ok("MUST NOT MERGE: different books with identical file names stay separate")

    odd = [i for i in items if "Droid World" in (i.src_dir or "")]
    assert odd and not any(i.include for i in odd), [(i.title, i.status, i.include) for i in odd]
    ok("an unsortable 'Side A / Side B' folder is left unticked")

    # nothing is written by a scan
    assert not os.path.exists(os.path.join(tmp, "clean")), "scan must not create the destination"
    ok("scan writes nothing")

    # copy, then check the originals are untouched and metadata is written
    before = sorted(os.path.relpath(os.path.join(dp, f), src) for dp, _, fs in os.walk(src) for f in fs)
    ss.execute([i for i in items if i.include], os.path.join(tmp, "clean"), {"transfer": "copy"},
               log=lambda m: None, progress=lambda a, b: None, cancel=None, sources=[src])
    after = sorted(os.path.relpath(os.path.join(dp, f), src) for dp, _, fs in os.walk(src) for f in fs)
    assert before == after, "Copy changed the source folder"
    out = os.path.join(tmp, "clean", "Terry Goodkind", "Sword of Truth", "Wizard's First Rule")
    assert os.path.isfile(os.path.join(out, "metadata.json")) and os.path.isfile(os.path.join(out, "metadata.opf"))
    ok("Copy leaves originals untouched and writes metadata.json + metadata.opf")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# ---------------------------------------------------------------------------
section("Real-world regression suite (tests/test_regressions.py)")
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(ROOT, "tests"))
import test_regressions  # noqa: E402
assert test_regressions.main() == 0, "regression checks failed - see above"

print("\nAll smoke tests passed.")
