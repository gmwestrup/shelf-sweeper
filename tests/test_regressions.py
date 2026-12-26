"""Real-world regression checks for Shelf Sweeper (run by tests/test_smoke.py, or on its own:  py tests/test_regressions.py)
Builds small pretend libraries in a temporary folder (nothing of yours is touched)
and checks that names are understood, duplicates are found and Move cleans up."""
import importlib.machinery
import importlib.util
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
_ld = importlib.machinery.SourceFileLoader("ss", os.path.join(os.path.dirname(HERE), "windows", "shelf_sweeper.pyw"))
ss = importlib.util.module_from_spec(importlib.util.spec_from_loader("ss", _ld))
_ld.exec_module(ss)

FAILS = []
COUNT = [0]


def check(what, got, want):
    COUNT[0] += 1
    if got != want:
        FAILS.append(f"{what}\n      got:  {got!r}\n      want: {want!r}")


def mk(path, size=1):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(b"x" * size)


def quiet(_msg):
    pass


def norm(p):
    return p.replace("\\", "/")


# ---------------------------------------------------------------- names
def test_names():
    a = ss.parse_audio_name
    r = a("Stephen Leather - Jack Nightingale 01 - Nightfall")
    check("series in name", (r["authors"], r["series"], r["index"], r["title"]),
          (["Stephen Leather"], "Jack Nightingale", 1.0, "Nightfall"))
    r = a("J.D. Robb - 01 Naked in Death")
    check("author + number", (r["authors"], r["index"], r["title"]), (["J. D. Robb"], 1.0, "Naked in Death"))
    r = a("Vol 1 - 1994 - Wizards First Rule")
    check("ABS folder re-read", (r["index"], r["year"], r["title"]), (1.0, "1994", "Wizards First Rule"))
    r = a("Book 3 - Hit List")
    check("old 'Book N' folder re-read", (r["index"], r["title"]), (3.0, "Hit List"))

    e = ss.parse_ebook_name("The Fifth Season (The Broken Earth Book 1) - N. K. Jemisin")
    check("ebook name", (e["title"], e["authors"], e["series"], e["index"]),
          ("The Fifth Season", ["N. K. Jemisin"], "The Broken Earth", 1.0))

    for stem, want in [("Ugly Love 1 of 8", ("Ugly Love", 1.0, 8.0)),
                       ("Badass Habits-Part01", ("Badass Habits", 1.0, None)),
                       ("Rich People Problems [06-13]", ("Rich People Problems", 6.0, 13.0)),
                       ("Hit List-01-Hit List", ("Hit List", 1.0, None)),
                       ("Dune", ("Dune", None, None))]:
        check(f"part number: {stem}", ss.split_part(stem)[:3], want)

    check("'Title, The'", ss.clean_title("Martian, The"), "The Martian")
    check("reserved Windows name", ss.safe_name("CON"), "CON_")
    for name, want in [("Steven Levy", True), ("Ursula K. Le Guin", True),
                       ("Steven Levy - Hackers", False), ("A", False)]:
        check(f"is a person: {name}", ss.looks_like_person(name), want)

    same = [("The Martian", "Martian, The"), ("Don't Look Back", "Dont Look Back"),
            ("Wizard's First Rule", "Wizards First Rule: A Novel"), ("Stand & Deliver", "Stand and Deliver")]
    for x, y in same:
        check(f"same book: {x} / {y}", ss.dup_key(x), ss.dup_key(y))
    check("different books", ss.dup_key("The Stand") == ss.dup_key("Stand & Deliver"), False)


# ---------------------------------------------------------------- duplicates
def build_messy(root, lib):
    s = os.path.join(root, "Audiobook Collection 3")
    for i in range(1, 6):                                   # complete MP3 set
        mk(f"{s}/A/Andy Weir - The Martian/The Martian - {i:02d}.mp3", 1000)
    for i in (1, 2, 4, 5):                                  # bigger, but part 3 is missing
        mk(f"{s}/B/Andy Weir - Martian, The (Unabridged)/Martian - Part {i:02d}.mp3", 3000)
    mk(f"{s}/C/The Martian - Andy Weir.m4b", 4000)          # single file
    for i in (1, 2):
        mk(f"{s}/A/Gregg Hurwitz - Dont Look Back/Dont Look Back {i}.mp3", 500)
        mk(f"{s}/B/Gregg Hurwitz - Don't Look Back/Don't Look Back {i}.mp3", 600)
    mk(f"{s}/A/Stephen King - The Stand/The Stand.m4b", 900)
    mk(f"{s}/B/Stephen King - Stand & Deliver/x.m4b", 5)
    mk(f"{s}/A/Steven Levy - Hackers/Hackers.m4b", 700)
    mk(f"{s}/B/Steven Levy - Hackers - Heroes of the Computer Revolution/Hackers.m4b", 800)
    mk(f"{s}/D/Weird Folder Name/01.mp3")
    mk(f"{s}/D/Weird Folder Name/02.mp3")
    mk(f"{s}/A/Lee Child - Killing Floor (Jack Reacher #1)/Killing Floor.m4b", 50)
    # already in the destination, under an older naming style
    mk(f"{lib}/Stephen King/The Stand/The Stand.m4b", 900)
    mk(f"{lib}/Lee Child/Jack Reacher/Book 1 - Killing Floor/Killing Floor.m4b", 50)
    return s


def test_duplicates(tmp):
    lib = os.path.join(tmp, "Library")
    src = build_messy(os.path.join(tmp, "messy"), lib)
    items = ss.scan([src], "audio", lib, {}, log=quiet)

    martians = [i for i in items if ss.dup_key(i.title) == "martian"]
    kept = [i for i in martians if i.include]
    check("3 copies of The Martian found", len(martians), 3)
    check("exactly one Martian kept", len(kept), 1)
    if kept:
        check("the single-file M4B is the one kept", [os.path.splitext(f)[1] for f in kept[0].sources], [".m4b"])
        check("kept copy says so", any("Best of 3" in f for f in kept[0].flags), True)
    check("spelling variants are one book",
          len([i for i in items if ss.dup_key(i.title) == "dontlookback" and i.include]), 1)
    check("different books by one author are both kept",
          sorted(i.title for i in items if i.include and "Stephen King" in i.authors), ["Stand & Deliver"])
    check("book already in library is not copied again",
          [i.include for i in items if i.title == "Killing Floor"], [False])
    hk = [i for i in items if i.title == "Hackers"]
    check("'Title - Subtitle' copy is the same book (subtitle kept aside)",
          (len(hk), sorted(i.subtitle for i in hk), sum(i.include for i in hk)),
          (2, ["", "Heroes of the Computer Revolution"], 1))
    check("uncertain book is held back", [i.include for i in items if i.title == "Weird Folder Name"], [False])
    dests = [i.dest.lower() for i in items if i.include]
    check("no two books share a folder", len(dests), len(set(dests)))

    # Move: library gets one of each, every spare copy lands in the side folder, nothing is deleted
    before = sum(len(f) for _, _, f in os.walk(src))
    ss.execute(items, lib, {"transfer": "move"}, log=quiet, sources=[src])
    left = sorted(norm(os.path.relpath(os.path.join(d, f), src)) for d, _, fs in os.walk(src) for f in fs)
    check("source holds only the held-back book", left, ["D/Weird Folder Name/01.mp3", "D/Weird Folder Name/02.mp3"])
    side = lib + " - Duplicates"
    spare = sum(len(f) for _, _, f in os.walk(side))
    moved = sum(1 for d, _, fs in os.walk(lib) for f in fs if os.path.splitext(f)[1] in (".mp3", ".m4b")) - 2
    check("no audio file lost", moved + spare + len(left), before)
    check("Martian in library is the M4B",
          sorted(os.listdir(os.path.join(lib, "Andy Weir", "The Martian")))[:1], ["The Martian.m4b"])
    check("side folder sorted by reason", sorted(os.listdir(side)), ["Already in library", "Duplicates"])


# ---------------------------------------------------------------- layouts
def test_layouts(tmp):
    src = os.path.join(tmp, "ab")
    for i in (1, 2, 3):
        mk(f"{src}/Terry Goodkind/Sword of Truth/Book 1 - Wizards First Rule (1994)/Track {i}.mp3", 10)
    mk(f"{src}/Steven Levy - Hackers/Hackers.m4b", 10)
    o1 = os.path.join(tmp, "o1")
    items = ss.scan([src], "audio", o1, {}, log=quiet)
    check("book folder is the title only", sorted(norm(i.dest) for i in items),
          ["Steven Levy/Hackers", "Terry Goodkind/Sword of Truth/Wizards First Rule"])
    check("number is in the series field", [(i.series, i.index) for i in items if i.series], [("Sword of Truth", 1.0)])
    ss.execute(items, o1, {}, log=quiet, sources=[src])
    import json
    with open(os.path.join(o1, "Terry Goodkind", "Sword of Truth", "Wizards First Rule", "metadata.json")) as fh:
        md = json.load(fh)
    check("metadata.json title / series", (md.get("title"), md.get("series")),
          ("Wizards First Rule", ["Sword of Truth #1"]))
    again = ss.scan([o1], "audio", os.path.join(tmp, "o1b"), {}, log=quiet)
    check("number survives a re-run on title-only folders",
          [(i.series, i.index, i.title) for i in again if i.series], [("Sword of Truth", 1.0, "Wizards First Rule")])
    styled = ss.scan([src], "audio", os.path.join(tmp, "o1c"), {"folder_style": "numbered", "seq_word": "Vol"}, log=quiet)
    check("optional Vol style", sorted(norm(i.dest) for i in styled)[1],
          "Terry Goodkind/Sword of Truth/Vol 1 - 1994 - Wizards First Rule")

    eb = os.path.join(tmp, "eb")
    mk(f"{eb}/The Fifth Season (The Broken Earth Book 1) - N. K. Jemisin.mobi", 10)
    mk(f"{eb}/The Fifth Season (The Broken Earth Book 1) - N. K. Jemisin.pdf", 10)
    out = os.path.join(tmp, "o2")
    items = ss.scan([eb], "ebook", out, {}, log=quiet)
    ss.execute(items, out, {}, log=quiet, sources=[eb])
    folder = os.path.join(out, "N. K. Jemisin", "The Broken Earth", "The Fifth Season")
    check("Calibre one-folder-per-book", sorted(os.listdir(folder)) if os.path.isdir(folder) else "missing",
          ["The Fifth Season - N. K. Jemisin.mobi", "The Fifth Season - N. K. Jemisin.pdf", "metadata.opf"])
    opf = open(os.path.join(folder, "metadata.opf"), encoding="utf-8").read() if os.path.isdir(folder) else ""
    check("Calibre series number in metadata.opf", 'name="calibre:series_index" content="1' in opf, True)


# ---------------------------------------------------------------- messy download-pack names (3.2)
def test_messy_names():
    a = ss.parse_audio_name
    cases = [
        # name, (authors, series, index, title, year, narrator) - None = don't care
        ("2014^ - Ann Leckie - Ancillary Justice (Imperial Radch #1 of 3)  [64k 12;39;51 349MB]",
         (["Ann Leckie"], "Imperial Radch", 1.0, "Ancillary Justice", "2014", None)),
        ("Jeffery Deaver LR01 - The Bone Collector", (["Jeffery Deaver"], None, 1.0, "The Bone Collector", None, None)),
        ("Elliott Roosevelt - ER02 - The Hyde Park Murders", (["Elliott Roosevelt"], None, 2.0, "The Hyde Park Murders", None, None)),
        ("#3 2015 Dark Forest", ([], None, 3.0, "Dark Forest", "2015", None)),
        ("Killing Reagan By Bill O'Reilly", (["Bill O'Reilly"], None, None, "Killing Reagan", None, None)),
        ("Ripley, Book 4- The Boy Who Followed Ripley [1980]", ([], "Ripley", 4.0, "The Boy Who Followed Ripley", None, None)),
        ("Necroscope Book 9 - The Lost Years, Volume 1", ([], "Necroscope", 9.0, "The Lost Years, Volume 1", None, None)),
        ("A Chorus of Dragons Book I - The Ruin of Kings", ([], "A Chorus of Dragons", 1.0, "The Ruin of Kings", None, None)),
        ("1994 - Diamond Mask (Avers) 64k 17.55.32 {499mb}", ([], None, None, "Diamond Mask", "1994", "Avers")),
        ("Fyodor Dostoyevsky, Constance Garnett - translator - The Possessed (Naxos)",
         (["Fyodor Dostoyevsky"], None, None, "The Possessed", None, None)),
        ("A.E. van Vogt-Enchanted Village (Short)", (["A. E. van Vogt"], None, None, "Enchanted Village", None, None)),
        ("Grunt (Mary Roach)", (["Mary Roach"], None, None, "Grunt", None, None)),
        ("23 - An Echo of Murder - William Monk Series,", ([], "William Monk", 23.0, "An Echo of Murder", None, None)),
        ("Tress of the Emerald Sea by Brandon Sanderson 64k mp3s", (["Brandon Sanderson"], None, None, "Tress of the Emerald Sea", None, None)),
        ("The Love Hypothesis (Updated Version)", ([], None, None, "The Love Hypothesis", None, None)),
        ("Witchmark V1 [128k 08;54;00 489MB]", ([], None, None, "Witchmark", None, None)),
        ("The Convoluted Universe, Book 1", ([], "The Convoluted Universe", 1.0, None, None, None)),
        ("Catch 22", ([], None, None, "Catch 22", None, None)),
        ("2001 A Space Odyssey", ([], None, None, "2001 A Space Odyssey", None, None)),
    ]
    for name, want in cases:
        p = a(name)
        got = (p["authors"], p["series"], p["index"], p["title"], p["year"] or None, p["narrator"] or None)
        check(f"name: {name}", tuple(g if w is not None or i == 0 else None for i, (g, w) in enumerate(zip(got, want))),
              tuple(w if w is not None or i == 0 else None for i, w in enumerate(want)))
    p = a("1980 The Funhouse (read by Martha Harmon Pardee) (writing as Owen West) (LQ Audio)", year_ctx=True)
    check("leading year when the siblings have one", (p["title"], p["year"], p["narrator"]),
          ("The Funhouse", "1980", "Martha Harmon Pardee"))

    for name, want in [("Christine Feehan's Dark Series Audiobooks", ("Christine Feehan", "Dark")),
                       ("Anne Perry  Monk Series Audiobooks", ("Anne Perry", "Monk")),
                       ("Anne Perry - Inspector Thomas Pitt - 1- 32", ("Anne Perry", "Inspector Thomas Pitt")),
                       ("Mickey Spillane - Mike Hammer Series", ("Mickey Spillane", "Mike Hammer")),
                       ("G.K.Chesterton - FATHER BROWN", ("G. K. Chesterton", "Father Brown")),
                       ("L.B. Hathaway Posie Parker Audiobooks", ("L. B. Hathaway", "Posie Parker")),
                       ("Oz Audiobooks  Complete Collection by L. Frank Baum", ("L. Frank Baum", "")),
                       ("James Patterson Audiooks", ("James Patterson", "")),
                       ("Julian May Audiobooks", ("Julian May", "")),
                       ("Kim Stanley Robinson Audiobooks", ("Kim Stanley Robinson", "")),
                       ("Crime Pack July 2025", ("", "")),
                       ("Naxos Audiobooks Non-Fiction Collection", ("", "")),
                       ("Thomas Hardy - BBC Radio Drama Collection", ("Thomas Hardy", ""))]:
        check(f"pack folder: {name}", ss.split_person_series(name), want)

    for stem, want in [("BS01-22 Anne Perry - Belgrave Square", ("Anne Perry - Belgrave Square", 1.0, 22.0)),
                       ("1 - 001 - Introduction", ("Introduction", 1001, None)),
                       ("The Convoluted Universe, Book 1", ("The Convoluted Universe, Book 1", None, None))]:
        check(f"track name: {stem}", ss.split_part(stem)[:3], want)

    for album, want in [("[2004]-Dress Your Family in Corduroy & Denim", ("Dress Your Family in Corduroy & Denim", "", None, "2004")),
                        ("The Freedom Trap - Slade Series, Book 2", ("The Freedom Trap", "Slade", 2.0, "")),
                        ("The Dresden Files 02.0 - Fool Moon", ("Fool Moon", "The Dresden Files", 2.0, "")),
                        ("AD 34 - The Wedding Guest", ("The Wedding Guest", "", 34.0, "")),
                        ("Space Opera (Unabridged)", ("Space Opera", "", None, "")),
                        ("Seven Dials CD-04", ("Seven Dials", "", None, ""))]:
        r = ss.parse_album(album)
        check(f"album tag: {album}", (r["title"], r["series"], r["index"], r["year"]), want)


def test_messy_tree(tmp):
    src = os.path.join(tmp, "Audiobook Collection 9")
    for i in (1, 2):
        mk(f"{src}/Mickey Spillane - Mike Hammer Series/0{i} - Book {i}/0{i}.mp3")
    mk(f"{src}/Brad Thor Audiobooks/Harvath 1 - the Lions of Lucerne.mp3")
    mk(f"{src}/Brad Thor Audiobooks/Harvath 2 - Path of the Assassin.mp3")
    for y, t in (("1987", "Watchers"), ("1989", "Midnight"), ("1983", "Phantoms")):
        for n in (1, 2):
            mk(f"{src}/Dean Koontz 2025 Audiobooks/{y} {t} (read by J. Charles)/Chapter {n}.mp3")
    for n in range(1, 23):
        typo = "Belgtave" if n > 19 else "Belgrave"
        mk(f"{src}/Anne Perry - Inspector Thomas Pitt - 1- 32/12 - Belgrave Square - Anne Perry - Thomas Pitt/"
           f"BS{n:02d}-22 Anne Perry - {typo} Square.mp3")
    for n, ch in enumerate(["Opening Credits", "Introduction", "Chapter 1 - Food Fight", "Chapter 2 - Puzzle Rush",
                            "Chapter 3 - Project Dillard", "End Credits"]):
        mk(f"{src}/Gladwell Pack Audiobooks/I Hate the Ivy League (Malcolm Gladwell)/{ch}.mp3")
    mk(f"{src}/Middlegame - Seanan McGuire/Middlegame - 01.mp3", 10)
    mk(f"{src}/Middlegame - Seanan McGuire/Middlegame - 02.mp3", 10)
    mk(f"{src}/Middlegame - Seanan McGuire/0 M4B/Middlegame.m4b", 30)
    items = ss.scan([src], "audio", os.path.join(tmp, "o3"), {"hold_back": False}, log=quiet)
    rows = sorted((i.author, i.series, i.index, i.title, i.include) for i in items)
    want = [("Anne Perry", "Inspector Thomas Pitt", 12.0, "Belgrave Square", True),
            ("Brad Thor", "Harvath", 1.0, "The Lions of Lucerne", True),
            ("Brad Thor", "Harvath", 2.0, "Path of the Assassin", True),
            ("Dean Koontz", "", None, "Midnight", True),
            ("Dean Koontz", "", None, "Phantoms", True),
            ("Dean Koontz", "", None, "Watchers", True),
            ("Malcolm Gladwell", "", None, "I Hate the Ivy League", True),
            ("Mickey Spillane", "Mike Hammer", 1.0, "Book 1", True),
            ("Mickey Spillane", "Mike Hammer", 2.0, "Book 2", True),
            ("Seanan McGuire", "", None, "Middlegame", False),
            ("Seanan McGuire", "", None, "Middlegame", True)]
    check("messy pack: author / series / number / title", rows, want)
    mg = [i for i in items if i.title == "Middlegame" and i.include]
    check("M4B in a format sub-folder is kept over the MP3s", [os.path.splitext(f)[1] for f in mg[0].sources] if mg else [], [".m4b"])
    check("narrator from '(read by ...)'", sorted({i.narrator for i in items if i.author == "Dean Koontz"}), ["J. Charles"])


def test_pack1(tmp):
    """Patterns from 'Audiobook Collection 1' (first real run)."""
    src = os.path.join(tmp, "Audiobook Collection 1")
    big = lambda p, n: mk(p, 1) or open(p, "r+b").truncate(n)
    od = f"{src}/Dean Koontz AudioBooks/DK Audio Folder 3/2001 - Dean Koontz - One Door Away From Heaven"
    for d in range(1, 4):
        for t in range(1, 4):
            mk(f"{od}/One Door Away From Heaven ({d}of17)/{d}-{t:02d} {d:02d}{'abc'[t - 1]}.mp3")
    for n in range(1, 5):
        big(f"{src}/Dean Koontz AudioBooks/DK Audio Folder 1/1983 - Dean Koontz - Phantoms/{n:02d} phantom{n}.m4b", 35_000_000)
    for d in range(1, 4):
        for t in range(1, 3):
            mk(f"{src}/John Grisham Audiobooks/2004 - TheLast Juror/The Last Juror {d:02d}/{t:02d} Track.mp3")
    for r in ("I", "II", "III"):
        big(f"{src}/Michael Crichton Audiobooks/Jurassic Park - Michael Crichton [complete unabridged]/{r}.mp3", 200_000_000)
    for n in range(1, 4):
        mk(f"{src}/John Sandford Audiobooks/John Sandford [Prey 16] Broken Prey/Broken Prey {n:02d}.mp3")
        mk(f"{src}/John Sandford Audiobooks/John Sandford-The Hanged Man_s Song/65511_{n:03d}_C{n:03d}.mp3")
        mk(f"{src}/Robert Ludlum Audiobooks/Robert Ludlum_s [Bourne Series]/Robert Ludlum [Bourne 01] The Bourne Identity/{n:02d}.mp3")
        mk(f"{src}/Robert Ludlum Audiobooks/Robert Ludlum [Novels]/Robert Ludlum [1971] The Scarlatti Inheritance/{n:02d}.mp3")
    mk(f"{src}/Stephen King Audiobooks/2011 - 11.22.63 (read by Craig Wasson)/11.22.63.mp3")
    mk(f"{src}/Stephen King Audiobooks/2004 - Song of Susannah (DT6 - read by George Guidall)/x.mp3")
    mk(f"{src}/Stephen King Audiobooks/1978 - Night Shift (20 short stories)/x.mp3")
    mk(f"{src}/Dick Francis AudioBooks/01 - Dead Cert    (185 MP3s - U)/01.mp3")
    for t in ("The Fellowship of the Ring", "The Two Towers"):
        for n in range(1, 4):
            mk(f"{src}/J. R. R. Tolkien Audiobooks/1954 - The Lord of the Rings - {t}/1_ Book I - Chapter {n:02d} - Ch{n}.mp3")
    for f in ("1_ Ainulindale - The Music of the Ainur", "2_ Valaquenta - Account of the Valar", "4_ Akallabeth - Numenor"):
        mk(f"{src}/J. R. R. Tolkien Audiobooks/1977 - The Silmarillion/{f}.mp3")
    for n in range(1, 4):
        mk(f"{src}/J. R. R. Tolkien Audiobooks/1977 - The Silmarillion/3_ Quenta Silmarillion/3_ QS - Chapter {n:02d} - Q.mp3")
    for t in ("16 I, Alex Cross", "18 Kill Alex Cross", "20 Alex Cross, Run"):
        mk(f"{src}/Alex Cross Audiobooks/{t}/01.mp3")
    items = ss.scan([src], "audio", os.path.join(tmp, "o6"), {"hold_back": False}, log=quiet)
    got = {(i.author, i.series, i.index, i.title, len(i.sources), i.year, i.narrator) for i in items if i.include}
    for want in [("Dean Koontz", "", None, "One Door Away From Heaven", 9, "2001", ""),
                 ("Dean Koontz", "", None, "Phantoms", 4, "1983", ""),
                 ("John Grisham", "", None, "The Last Juror", 6, "2004", ""),
                 ("Michael Crichton", "", None, "Jurassic Park", 3, "", ""),
                 ("John Sandford", "Prey", 16.0, "Broken Prey", 3, "", ""),
                 ("John Sandford", "", None, "The Hanged Man's Song", 3, "", ""),
                 ("Robert Ludlum", "Bourne", 1.0, "The Bourne Identity", 3, "", ""),
                 ("Robert Ludlum", "", None, "The Scarlatti Inheritance", 3, "1971", ""),
                 ("Stephen King", "", None, "11.22.63", 1, "2011", "Craig Wasson"),
                 ("Stephen King", "", 6.0, "Song of Susannah", 1, "2004", "George Guidall"),
                 ("Stephen King", "", None, "Night Shift", 1, "1978", ""),
                 ("Dick Francis", "", 1.0, "Dead Cert", 1, "", ""),
                 ("J. R. R. Tolkien", "The Lord of the Rings", None, "The Fellowship of the Ring", 3, "1954", ""),
                 ("J. R. R. Tolkien", "The Lord of the Rings", None, "The Two Towers", 3, "1954", ""),
                 ("J. R. R. Tolkien", "", None, "The Silmarillion", 6, "1977", "")]:
        check(f"pack 1: {want[3]}", want in got, True)
    # a folder ABOVE the scanned one is not part of the library: "DT" must not be read from "tmp5din7tax"
    above = os.path.join(tmp, "tmp5din7tax", "Stephen King Audiobooks")
    mk(f"{above}/2004 - Song of Susannah (DT6 - read by George Guidall)/x.mp3")
    it2 = ss.scan([above], "audio", os.path.join(tmp, "o6b"), {"hold_back": False}, log=quiet)
    check("pack 1: folders above the scanned one are ignored", [(i.series, i.index, i.title) for i in it2],
          [("", 6.0, "Song of Susannah")])
    titles = sorted(i.title for i in items if "Cross" in i.title)
    check("pack 1: a character's name stays in its titles", titles, ["Alex Cross, Run", "I, Alex Cross", "Kill Alex Cross"])


def test_pack2(tmp):
    """Patterns from 'Audiobook Collection 2' (second real run)."""
    src = os.path.join(tmp, "Audiobook Collection 2")
    big = lambda p, n: mk(p, 1) or open(p, "r+b").truncate(n)
    ex = f"{src}/James S. A. Corey - The Expanse (complete series)/narrated by Jefferson Mays"
    for n, ch in enumerate(["Prologue Holden", "Elvi", "Naomi", "Alex", "Interlude The Dancing"]):
        make_mp3(f"{ex}/8.0 - Tiamat's Wrath/Corey, James S. A. - The Expanse 8.0 - Tiamat's Wrath - {n:02d} {ch}.mp3",
                 {"artist": "James S. A. Corey", "albumartist": "Jefferson Mays", "album": "[The Expanse 8.0] Tiamat's Wrath"})
    for n, ch in enumerate(["Opening Credits", "Main Part", "End Credits"], 1):
        mk(f"{ex}/7.5 - Auberon (novella)/Corey, James S. A. - The Expanse 7.5 - Auberon (novella) - {n:02d} {ch}.mp3")
    for b in ("2 - Dune - Frank Herbert - 1965", "5 - 1984 - George Orwell - 1949", "47 - Red Mars - Kim Stanley Robinson - 1993",
              "60 - Eon - Greg Bear - 1985", "75 - Doomsday Book - Connie Willis - 1992"):
        mk(f"{src}/Top 100 Sci Fi Audiobooks/Top 100 Sci-Fi Books - 1-25/{b}/01.mp3")
    for t in ("1,1 Welcome To Personal Power", "1,2 Introduction"):
        mk(f"{src}/Anthony Robbins/Anthony Robbins - Personal Power Classic/Personal Power - Day 1 - The Key/{t}.mp3")
    for t in ("2,1 Two Forces", "2,2 Why We Fail"):
        mk(f"{src}/Anthony Robbins/Anthony Robbins - Personal Power Classic/Personal Power - Day 2 - Pain/{t}.mp3")
    for t in ("3,1 Associations", "3,2 Destiny"):
        mk(f"{src}/Anthony Robbins/Anthony Robbins - Personal Power Classic/Personal Power - Day 3 - Assoc/{t}.mp3")
    for d in (1, 2):
        mk(f"{src}/David Baldacci/David Baldacci - Deliver Us From Evil/D{d:02d}/David Baldacci - Deliver Us From Evil - D{d:02d}.01-13.mp3")
        mk(f"{src}/David Baldacci/David Baldacci - Stone Cold (Unabridged)/StoneColdUnabridgedPart{d}/StoneColdUnabridgedPart{d}-001.mp3")
    for n, t in ((1, "Sandstorm"), (2, "Map of Bones"), (3, "Black Order")):
        big(f"{src}/James Rollins - Sigma Force/Sigma Force - {n:02d} - {t}.m4b", 420_000_000)
    big(f"{src}/James Rollins - Sigma Force/Sigma Force - 06.5 - The Skeleton Key.m4b", 31_000_000)
    for n, t in ((1, "Darkly dreaming dexter"), (2, "Dearly devoted dexter"), (3, "Dexter in dark")):
        big(f"{src}/Dexter + Twilight/Dexter complete audiobooks collection [EarReaders]/{n} {t} [EarReaders].mp3", 250_000_000)
    for t in ("CanneryRow", "TheGrapesofWrathPart1", "TheGrapesofWrathPart2", "OnceThereWasaWar"):
        mk(f"{src}/John Steinbeck AUDIObooks Collection/{t}_mp332.mp3")
    for t in ("Nora Roberts Trilogy Chesapeake 1-Sea Swept", "Nora Roberts Trilogy Dream -2 Holding The Dream",
              "Nora Roberts Trilogy the O'hurley saga 3 - Skin Deep", "Nora Roberts Trilogy Key - 1 Key Of Light",
              "Nora Roberts Trilogy Irish Series-Gallaghers of Ardmore-1Jewels of the Sun"):
        mk(f"{src}/Nora Roberts 55 Audiobooks Collection/{t}.mp3")
    ln = f"{src}/Larry Niven AUDIObooks"
    for n in range(1, 4):
        mk(f"{ln}/Larry Niven-Moties[1-2]/Larry Niven-Moties-#1-The Mote in God's Eye/{n:02d} The Mote in God's Eye.mp3")
        mk(f"{ln}/Larry Niven-Known Space Universe (KSU) [1-15]/Larry Niven-KSU#4-Collection-Neutron Star/{n:02d} End.mp3")
    for n, t in enumerate(["All the Myriad Ways", "Unfinished Story No. 1", "Unfinished Story No. 2", "Inconstant Moon"], 1):
        mk(f"{ln}/Larry Niven-Collection-Madness From The Inconstant Moon/{n:02d} {t}.mp3")
    osc = f"{src}/Orson Scott Card AudioBook Collection"
    for n in range(1, 3):
        mk(f"{osc}/Orson Scott Card - Alvin Maker AudioBooks/Orson Scott Card - Alvin Maker - Book 6 - The Crystal City/CC-{n:03d} of 114.mp3")
        mk(f"{osc}/Enderverse/Shadow Puppets/Shadow {n}.mp3")
    for n in range(1, 3):
        mk(f"{src}/DragonLance/DragonLance - Preludes 2 - Vol. 3 - Tanis, The Shadow Years/Tanis - {n:02d} of 27.mp3")
        mk(f"{src}/JD Robb In Death 1-17/JD Robb - In Death 10 Loyalty in Death 1999/{n:02d}.mp3")
    for t in ("Temperance Brennan Bare Bones", "Temperance Brennan Deja Dead", "Temperance Brennan Grave Secrets",
              " Tory Brennan 01 - Virals"):
        mk(f"{src}/Kathy Reichs/{t}.mp3")
    mk(f"{src}/Kathy Reichs Audiobooks/Kathy Reichs [Temperance Brennan 06] Bare Bones.mp3")
    for t in ("Sue Grafton A is for Alibi", "Sue Grafton B is for Burglar"):
        mk(f"{src}/Sue Grafton Audiobooks Collection A-Z/{t}.mp3")
    items = ss.scan([src], "audio", os.path.join(tmp, "o7"), {"hold_back": False}, log=quiet)
    got = {(i.author, i.series, i.index, i.title, len(i.sources)) for i in items if i.include}
    for want in [("James S. A. Corey", "The Expanse", 8.0, "Tiamat's Wrath", 5),
                 ("James S. A. Corey", "The Expanse", 7.5, "Auberon", 3),
                 ("Frank Herbert", "", 2.0, "Dune", 1), ("George Orwell", "", 5.0, "1984", 1),
                 ("Kim Stanley Robinson", "", 47.0, "Red Mars", 1), ("Connie Willis", "", 75.0, "Doomsday Book", 1),
                 ("Anthony Robbins", "", None, "Personal Power Classic", 6),
                 ("David Baldacci", "", None, "Deliver Us From Evil", 2), ("David Baldacci", "", None, "Stone Cold", 2),
                 ("James Rollins", "Sigma Force", 1.0, "Sandstorm", 1), ("James Rollins", "Sigma Force", 3.0, "Black Order", 1),
                 ("James Rollins", "Sigma Force", 6.5, "The Skeleton Key", 1),
                 ("John Steinbeck", "", None, "Cannery Row", 1), ("John Steinbeck", "", None, "The Grapes of Wrath", 2),
                 ("John Steinbeck", "", None, "Once There Was a War", 1),
                 ("Nora Roberts", "Chesapeake", 1.0, "Sea Swept", 1), ("Nora Roberts", "Dream", 2.0, "Holding The Dream", 1),
                 ("Nora Roberts", "O'Hurley", 3.0, "Skin Deep", 1), ("Nora Roberts", "Key", 1.0, "Key Of Light", 1),
                 ("Nora Roberts", "Gallaghers of Ardmore", 1.0, "Jewels of the Sun", 1),
                 ("Larry Niven", "Moties", 1.0, "The Mote in God's Eye", 3),
                 ("Larry Niven", "Known Space Universe", 4.0, "Neutron Star", 3),
                 ("Larry Niven", "", None, "Madness From The Inconstant Moon", 4),
                 ("Orson Scott Card", "Alvin Maker", 6.0, "The Crystal City", 2),
                 ("Orson Scott Card", "Enderverse", None, "Shadow Puppets", 2),
                 ("J. D. Robb", "In Death", 10.0, "Loyalty in Death", 2),
                 ("Kathy Reichs", "Temperance Brennan", 6.0, "Bare Bones", 1),
                 ("Kathy Reichs", "Tory Brennan", 1.0, "Virals", 1),
                 ("Sue Grafton", "", None, "A is for Alibi", 1)]:
        check(f"pack 2: {want[3]}", want in got, True)
    ss.set_aside_unsortable(items)
    dl = [(i.author, i.series, i.index, i.title, i.status) for i in items if i.title == "Tanis, The Shadow Years"]
    check("pack 2: 'DragonLance' is not a person - held for a check", dl, [("DragonLance", "Preludes", 2.3, "Tanis, The Shadow Years", "held for review")])
    dex = sorted((i.index, i.title) for i in items if "Dexter" in i.title and i.include)
    check("pack 2: whole-book mp3s stay separate", len(dex), 3)
    nar = {i.narrator for i in items if i.title == "Tiamat's Wrath"}
    check("pack 2: album artist that is the narrator", nar, {"Jefferson Mays"})


def test_pack5(tmp):
    """Patterns from 'Audiobook Collection 5' (third real run)."""
    src = os.path.join(tmp, "Audiobook Collection 5")
    xa = f"{src}/Piers Anthony - Xanth"
    for n, t in ((1, "A Spell for Chameleon"), (2, "The Source of Magic"), (3, "Castle Roogna")):
        mk(f"{xa}/Piers Anthony. Xanth #{n}. {t}.mp3")
    sot = f"{src}/Terry Goodkind - Sword of Truth"
    for n, t in ((1, "Wizard's First Rule"), (2, "Stone of Tears")):
        for d in (1, 2):
            mk(f"{sot}/SoT {n:02d} - {t}/SoT {n:02d} - {t} - {d:02d}.mp3")
    dt = f"{src}/Stephen King - The Dark Tower"
    mk(f"{dt}/The Dark Tower 4.5 - The Wind Through the Keyhole.m4b")
    mk(f"{dt}/The Dark Tower 1 - The Gunslinger.m4b")
    rv = f"{src}/Tom Clancy"
    mk(f"{rv}/Ryanverse 04 - Tom Clancy - Patriot Games.m4b")
    mk(f"{rv}/Ryanverse 05 - Tom Clancy - The Hunt for Red October.m4b")
    dz = f"{src}/R.A. Salvatore - Legend of Drizzt"
    for n, sub, t in ((1, "The Dark Elf Trilogy", "Homeland"), (2, "The Dark Elf Trilogy", "Exile")):
        for p in (1, 2):
            mk(f"{dz}/Book {n:02d} - {sub} - {t}/Legend of Drizzt - Part {p}.mp3")
    rb = f"{src}/Dick Francis/Dead Cert/Read by Tony Britton"
    for n in (1, 2, 3):
        mk(f"{rb}/Dead Cert {n:02d}.mp3")
    cu = f"{src}/Clive Cussler/Dirk Pitt 01 - The Mediterranean Caper"
    for n, part in ((1, "Part I - Arrival"), (2, "Part II - Search")):
        mk(f"{cu}/{n}_ {part}/Track 01.mp3")
        mk(f"{cu}/{n}_ {part}/Track 02.mp3")
    mk(f"{src}/Claudia Gray/Lost Stars # Claudia Gray.m4b")
    mk(f"{src}/Mark Greaney/The Gray Man [Mark Greaney.2009].m4b")
    mk(f"{src}/Nicholas Sparks/The Notebook (Unabridged) read by Barry Bostwick.m4b")
    mk(f"{src}/Brian Daley/Han Solo at Stars' End/Extras/Interview.mp3")
    for n in (1, 2, 3):
        mk(f"{src}/Brian Daley/Han Solo at Stars' End/Han Solo at Stars' End - {n:02d}.mp3")
    items = ss.scan([src], "audio", os.path.join(tmp, "o8"), {"hold_back": False}, log=quiet)
    got = {(i.author, i.series, i.index, i.title, len(i.sources)) for i in items if i.include}
    for want in [("Piers Anthony", "Xanth", 1.0, "A Spell for Chameleon", 1),
                 ("Piers Anthony", "Xanth", 3.0, "Castle Roogna", 1),
                 ("Terry Goodkind", "Sword of Truth", 1.0, "Wizard's First Rule", 2),
                 ("Terry Goodkind", "Sword of Truth", 2.0, "Stone of Tears", 2),
                 ("Stephen King", "The Dark Tower", 4.5, "The Wind Through the Keyhole", 1),
                 ("Tom Clancy", "Ryanverse", 4.0, "Patriot Games", 1),
                 ("R. A. Salvatore", "Legend of Drizzt", 1.0, "Homeland", 2),
                 ("R. A. Salvatore", "Legend of Drizzt", 2.0, "Exile", 2),
                 ("Dick Francis", "", None, "Dead Cert", 3),
                 ("Clive Cussler", "Dirk Pitt", 1.0, "The Mediterranean Caper", 4),
                 ("Claudia Gray", "", None, "Lost Stars", 1),
                 ("Mark Greaney", "", None, "The Gray Man", 1),
                 ("Nicholas Sparks", "", None, "The Notebook", 1),
                 ("Brian Daley", "", None, "Han Solo at Stars' End", 3)]:
        check(f"pack 5: {want[3]}", want in got, True)
    nar = {i.narrator for i in items if i.title == "Dead Cert"}
    check("pack 5: 'Read by' folder is the narrator", nar, {"Tony Britton"})
    bad = [i.title for i in items if re.search(r"\(|read by|narrated|extras", i.title + i.series, re.I)]
    check("pack 5: no (..), read by or Extras in names", bad, [])


def test_audible():
    """Audible lookup, with a canned catalog answer (no internet in tests)."""
    import json
    it = ss.Item(kind="audio", sources=["x.m4b"], authors=["Brandon Sanderson"], title="The Way of Kings")
    other = ss.Item(kind="audio", sources=["y.m4b"], authors=["Brandon Sanderson"], title="A Book Audible Lacks")
    answer = {"products": [
        {"asin": "B0WRONG", "title": "The Way of Kings", "authors": [{"name": "Someone Else"}]},
        {"asin": "B003ZWFO7E", "title": "The Way of Kings", "subtitle": "Book One of the Stormlight Archive",
         "authors": [{"name": "Brandon Sanderson"}], "narrators": [{"name": "Michael Kramer"}, {"name": "Kate Reading"}],
         "series": [{"title": "The Stormlight Archive", "sequence": "1"}], "publisher_name": "Macmillan Audio",
         "release_date": "2010-08-31", "publisher_summary": "<p>Roshar is a world of stone and storms.</p>",
         "category_ladders": [{"ladder": [{"name": "Science Fiction & Fantasy"}, {"name": "Fantasy"}]}]}]}
    urls = []
    def fetch(u):
        urls.append(u)
        return json.dumps(answer if "Way" in u else {"products": answer["products"][1:]})
    ss.audible_lookup([it, other], "UK", log=quiet, fetch=fetch)
    check("audible: series", (it.series, it.index), ("The Stormlight Archive", 1.0))
    check("audible: narrator, year", (it.narrator, it.year), ("Michael Kramer, Kate Reading", "2010"))
    check("audible: asin, publisher", (it.extra.get("asin"), it.extra.get("publisher")), ("B003ZWFO7E", "Macmillan Audio"))
    check("audible: description", it.extra.get("description"), "Roshar is a world of stone and storms.")
    check("audible: region host", urls[0].startswith("https://api.audible.co.uk/"), True)
    check("audible: weak match ignored", (other.series, other.extra.get("asin")), ("", None))
    check("audible: name unchanged", it.title, "The Way of Kings")
    hub = ss.Item(kind="audio", sources=["z.mp3"], authors=["L. Ron Hubbard"], title="Spy Killer")
    solo = ss.Item(kind="audio", sources=["w.mp3"], authors=["Dean Koontz"], title="Innocence")
    vault = ss.Item(kind="audio", sources=["v.mp3"], authors=["Dean Koontz"], title="Demon Seed")
    canned = {"Spy": {"products": [{"asin": "B1", "title": "Spy Killer", "authors": [{"name": "L. Ron Hubbard"}],
                                    "series": [{"title": "Mystery & Suspense Short Stories Collection", "sequence": "1"}]}]},
              "Innocence": {"products": [{"asin": "B2", "title": "Innocence", "authors": [{"name": "Dean Koontz"}],
                                          "series": [{"title": "Innocence", "sequence": "1"}]}]},
              "Demon": {"products": [{"asin": "B3", "title": "Demon Seed", "authors": [{"name": "Dean Koontz"}],
                                      "series": [{"title": "Dean Koontz: From the Vault", "sequence": ""}]}]}}
    ss._AUDIBLE_CACHE.clear()
    ss.audible_lookup([hub, solo, vault], "US", log=quiet,
                      fetch=lambda u: json.dumps(next(v for k, v in canned.items() if k in u)))
    check("audible: genre shelves are not series", (hub.series, hub.index), ("", None))
    check("audible: a one-book series named like the book is dropped", solo.series, "")
    check("audible: author removed from series", vault.series, "From the Vault")


def test_pack5_review(tmp):
    """Second look at 'Audiobook Collection 5': Author / Series / Title only, and books that can't be sorted set aside."""
    src = os.path.join(tmp, "Audiobook Collection 5 again")
    sw = f"{src}/Star Wars AudioBooks"
    rem = f"{sw}/Legends/Unabridged (Talking Books)/The New Jedi Order Series/15 - Remnant"
    for t in ("15 About the Authors", "15 Dedication", "15 Part One-Intersection", "15 Part Two-Destination", "15 Prologue", "Outro"):
        mk(f"{rem}/{t}.mp3")
    mbg = f"{src}/Clive Barker AUDIObooks/Barker, Clive - Mister B. Gone/Mister B. Gone"
    for d, t, name in ((1, 1, "Harper Audio Presents"), (1, 2, "Her words brought another"), (2, 1, "So there you are"), (2, 2, "Fire")):
        mk(f"{mbg}/D{d}-{t:02d} - {name}.mp3")
    inh = f"{src}/Clive Barker AUDIObooks/Barker, Clive - The Inhuman Condition"
    for t in ("Age of Desire", "Down Satan", "Inhuman Condition, The", "Revelation"):
        mk(f"{inh}/{t}.mp3")
    for n in range(1, 7):
        mk(f"{src}/Clive Barker AUDIObooks/Barker, Clive - Cabal/Clive Barker - Cabal {n}.mp3")
    mk(f"{src}/Clive Barker AUDIObooks/Barker, Clive - Cabal/Clive Barker - Cabal 7 the end.mp3")
    for r in ("NA", "Polk"):
        mk(f"{src}/Gene Wolfe/2002 - Mute ({r}) 64k 00.24.50 {{11.7mb}}.mp3", 20 if r == "Polk" else 10)
    for n, t in ((1, "Foundation"), (2, "Foundation and Empire"), (3, "Second Foundation")):
        mk(f"{src}/Isaac Asimov Foundation Audiobooks/Book {n} - {t}/01.mp3")
        mk(f"{src}/Isaac Asimov Foundation Audiobooks/Book {n} - {t}/02.mp3")
    for t in ("The Notebook", "Dear John"):
        mk(f"{src}/Nicholas Spark AUDIObooks/{t} by Nicholas Sparks.mp3")
    mk(f"{src}/Piers Anthony Xanth Audiobooks/Piers Anthony. Xanth #30. Stork Naked full.mp3")
    mk(f"{src}/Piers Anthony Xanth Audiobooks/Piers Anthony. Xanth #29. Pet Peeve.mp3")
    fj = f"{sw}/Legends/Unabridged (Random House)/Fate of the Jedi Series"
    make_mp3(f"{fj}/Star Wars Fate of the Jedi Abyss (Unabridged).mp3", {"artist": "Troy Denning"})
    make_mp3(f"{fj}/Star Wars Fate of the Jedi Backlash (Unabridged).mp3", {"artist": "Aaron Allston"})
    cn = f"{sw}/Legends/Unabridged (Talking Books)/Coruscant Nights Trilogy/Star Wars Coruscant Nights II, Street of Shadows"
    make_mp3(f"{cn}/Reaves, Michael - Star Wars Coruscant Nights II, Street of Shadows Part 01.mp3", {"artist": "Michael Reaves"})
    make_mp3(f"{cn}/Reaves, Michael - Star Wars Coruscant Nights II, Street of Shadows Part 02.mp3", {"artist": "Michael Reaves"})
    th = f"{sw}/Legends/Unabridged (Talking Books)/The Thrawn Trilogy/Book 1 - Heir To The Empire (Unabridged - Larry McKeever)"
    make_mp3(f"{th}/01.mp3", {"artist": "Timothy Zahn"})
    make_mp3(f"{th}/02.mp3", {"artist": "Timothy Zahn"})
    for t in ("Lineage", "Tears"):
        mk(f"{sw}/Fan Made/{t}.mp3")
    for t in ("Star_Wars_Droid_World", "Droid_World_A", "Droid_World_B"):
        mk(f"{sw}/Legends/Read-Along Books/Droid_World/{t}.mp3")
    mk(f"{sw}/Legends/Read-Along Books/The_Ewoks_Join_The_Fight/Side 1.mp3")
    mk(f"{sw}/Legends/Read-Along Books/The_Ewoks_Join_The_Fight/Side 2.mp3")
    gal = f"{src}/Kurt Vonnegut Audiobooks/1989 - Galapagos"
    mk(f"{gal}/Galapagos.mp3")
    for n in range(1, 4):
        mk(f"{gal}/1987 - Bluebeard (Bramhall )/{n:02d}. Bluebeard.mp3")
    items = ss.scan([src], "audio", os.path.join(tmp, "o9"), {"hold_back": True, "check_library": False}, log=quiet)
    inc = {(i.author, i.series, i.index, i.title, len(i.sources)) for i in items if i.include}
    for want in [("Clive Barker", "", None, "Mister B. Gone", 4),
                 ("Clive Barker", "", None, "The Inhuman Condition", 4),
                 ("Clive Barker", "", None, "Cabal", 7),
                 ("Isaac Asimov", "Foundation", 2.0, "Foundation and Empire", 2),
                 ("Isaac Asimov", "Foundation", 3.0, "Second Foundation", 2),
                 ("Nicholas Sparks", "", None, "The Notebook", 1),
                 ("Piers Anthony", "Xanth", 30.0, "Stork Naked", 1),
                 ("Troy Denning", "Fate of the Jedi", None, "Abyss", 1),
                 ("Michael Reaves", "Coruscant Nights Trilogy", 2.0, "Street of Shadows", 2),
                 ("Timothy Zahn", "The Thrawn Trilogy", 1.0, "Heir To The Empire", 2),
                 ("Kurt Vonnegut", "", None, "Bluebeard", 3),
                 ("Kurt Vonnegut", "", None, "Galapagos", 1)]:
        check(f"pack 5 again: {want[3]}", want in inc, True)
    rm = [i for i in items if "Remnant" in i.sources[0]]
    check("pack 5 again: Remnant with its front matter and Outro is one book", (len(rm), len(rm[0].sources) if rm else 0), (1, 6))
    check("pack 5 again: two readers of one story are copies", sum(i.include for i in items if i.title == "Mute"), 1)
    nar = {i.narrator for i in items if i.title == "Heir To The Empire"}
    check("pack 5 again: '(Unabridged - Larry McKeever)' is the reader", nar, {"Larry McKeever"})
    st = {i.title: i.status for i in items}
    check("pack 5 again: 'Fan Made' is not an author", (st.get("Lineage"), [i.authors for i in items if i.title == "Lineage"]),
          ("held for review", [[]]))
    dw = sorted((i.title, i.status) for i in items if "Droid_World" in i.sources[0])
    check("pack 5 again: read-along sides A / B can't be sorted", [x for x in dw if x[0] in ("A", "B")], [("A", "can't sort"), ("B", "can't sort")])
    ew = [(i.title, len(i.sources), i.status) for i in items if "Ewoks" in i.sources[0]]
    check("pack 5 again: 'Side 1' + 'Side 2' are one book, held (no author)", ew, [("The Ewoks Join The Fight", 2, "held for review")])
    check("pack 5 again: can't-sort books are left out", all(not i.include for i in items if i.status == "can't sort"), True)
    check("pack 5 again: no comma-jumbled titles", [i.title for i in items if i.title.count(",") >= 2], [])
    one = ss.Item(kind="audio", sources=["/x/Fan Made/a.mp3"], authors=["Movie Novelizations"], title="Rogue One")
    check("can't sort: folder name as author", bool(ss.cant_sort_reason(one)), True)
    ok = ss.Item(kind="audio", sources=["/x/a.mp3"], authors=["Stephen King"], title="11.22.63")
    check("can't sort: a real title made of numbers is fine", ss.cant_sort_reason(ok), "")


def test_pack18(tmp):
    """'Audiobook Collection 18': L. Ron Hubbard radio stories, James Axler's Deathlands, GraphicAudio part folders."""
    src = os.path.join(tmp, "Audiobook Collection 18")
    hub = f"{src}/L. Ron Hubbard Radio Stories"
    for code, t in (("0801", "Under the Black Ensign"), ("0803", "Branded Outlaw"), ("1109", "Shadows From Boot Hill")):
        for i in (1, 2):
            make_mp3(f"{hub}/L Ron Hubbard - {code} {t} {i}of2.mp3", {"artist": "L. Ron Hubbard", "title": f"{t} 0{i}",
                                                                      "album": f"20{code[:2]} - {code[2:]} - {t}" if code == "1109" else ""})
    ax = f"{src}/Graphic Audio Collection/James Axler/Deathlands Complete Audiobook Collection as of 3-25.2008-2025.MP3 and M4A"
    for n, t in ((0, "Encounter"), (1, "Pilgrimage To Hell"), (2, "Red Holocaust")):
        mk(f"{ax}/Deathlands 000-020 @ 320kbps/{n:03d} {t}.mp3", 400_000_000)
    mk(f"{ax}/Deathlands 062-082 @ 320kbps/063 Devil Riders (Scorpion God #1).mp3", 400_000_000)
    mk(f"{ax}/Deathlands 062-082 @ 320kbps/064 Bloodfire (Scorpion God #2).mp3", 400_000_000)
    mk(f"{ax}/Deathlands 062-082 @ 320kbps/065 Hellbenders.mp3", 400_000_000)
    for p in (1, 2):
        mk(f"{ax}/Deathlands 129-150 @ 256kbps-320kbps/Deathlands 131 - Freak Pharm/DL131P0{p}.mp3", 100_000_000)
    sl = f"{src}/Graphic Audio Collection/Brandon Sanderson/The Stormlight Archive"
    for part in (1, 2, 3):
        for f in (1, 2):
            mk(f"{sl}/The Stormlight Archive [01] The Way Of Kings [0{part}]/The Stormlight Archive [01] The Way Of Kings [0{part}-0{f}].mp3", 50_000_000)
    rr = f"{src}/Graphic Audio Collection/Pierce Brown/Graphic Audio - Red Rising Saga/01 - Red Rising"
    mk(f"{rr}/Red Rising (Part 1 of 2).m4b", 300_000_000)
    mk(f"{rr}/Red Rising (Part 2 of 2).m4b", 300_000_000)
    for t, n in (("Carnage", 1), ("Chaos", 2)):
        mk(f"{src}/Sarah Bailey Audiobooks/{t} Four Horsemen, Book {n}.mp3", 300_000_000)
    for n, d in enumerate(("01", "02", "03")):
        for f in (1, 2):
            mk(f"{src}/Dean Koontz 2025 Audiobooks/1996 TickTock (read by Paul Michael)/{d}/{n * 2 + f:02d}.mp3", 30_000_000)
    mk(f"{src}/Dean Koontz 2025 Audiobooks/1997 Sole Survivor (read by David Birney)/01 of 16.mp3", 300_000_000)
    jh = f"{src}/Dean Koontz 2025 Audiobooks/Jane Hawk Series"
    mk(f"{jh}/2017 (1) The Silent Corner - A Jane Hawk Novel/The Silent Corner.mp3", 300_000_000)
    mk(f"{jh}/2018 (3) The Crooked Staircase - A Jane Hawk Novel (Unabridged)/The Crooked Staircase.mp3", 300_000_000)
    for t, y in (("Forever Odd", 2005), ("Brother Odd", 2006)):
        mk(f"{src}/Dean Koontz 2025 Audiobooks/Odd Thomas Series/{y} {t} (read by David Aaron Baker)/01.mp3", 300_000_000)
    mk(f"{src}/Graphic Audio Collection/Barry J hutchison/Space Team [Graphic Audio] - Barry J. Hutchison/02 - The Wrath of Vajazzle.mp3", 300_000_000)
    ra = f"{src}/Graphic Audio Collection/Alex Archer/rogueangel"
    for n, t in ((1, "Destiny"), (10, "Serpent's Kiss")):
        make_mp3(f"{ra}/{n}. Alex Archer - Rogue Angel {n:02d} {t}.mp3", {"artist": "Alex Archer", "album": "Rogue Angel"})
    make_mp3(f"{ra}/2. Alex Archer - Rogue Angel 02 Solomon's Jar.mp3", {"artist": "Alex Archer", "album": "Rogue Angel"})
    for f in os.listdir(ra):
        os.truncate(os.path.join(ra, f), 300_000_000)    # whole books, one file each
    nec = f"{src}/Brian Lumley Necroscope Audiobooks"
    make_mp3(f"{nec}/Necroscope Book 1 - Necroscope.mp3", {"artist": "Brian Lumley", "album": "Necroscope Series"})
    make_mp3(f"{nec}/Necroscope Book 2 - Vamphyri.mp3", {"artist": "Brian Lumley", "album": "Necroscope Series"})
    for n, t in ((1, "the lions of lucerne"), (2, "path of the assassin")):
        mk(f"{src}/Brad Thor Audiobooks/harvath {n} - {t}.m4b", 300_000_000)
    lc = f"{src}/John le Carre Audiobooks 2025"
    for f in (1, 2):
        mk(f"{lc}/Audiobooks/John le Carré - The Russia House/The Russia House - 00{f}.mp3", 40_000_000)
        mk(f"{lc}/BBC Radio Drama/John le Carré - The Russia House - BBC/The Russia House - 00{f}.mp3", 20_000_000)
    items = ss.scan([src], "audio", os.path.join(tmp, "o18"), {"hold_back": True, "check_library": False}, log=quiet)
    inc2 = {(i.author, i.series, i.index, i.title) for i in items if i.include}
    for want in [("Alex Archer", "Rogue Angel", 1.0, "Destiny"), ("Alex Archer", "Rogue Angel", 10.0, "Serpent's Kiss"),
                 ("Brian Lumley", "Necroscope", 1.0, "Necroscope"), ("Brad Thor", "Harvath", 1.0, "The Lions of Lucerne"),
                 ("John le Carré", "", None, "The Russia House"), ("John le Carré", "", None, "The Russia House - BBC")]:
        check(f"pack 18 (real run): {want[3]}", want in inc2, True)
    inc = {(i.author, i.series, i.index, i.title, len(i.sources)) for i in items if i.include}
    for want in [("L. Ron Hubbard", "", None, "Under the Black Ensign", 2),
                 ("L. Ron Hubbard", "", None, "Branded Outlaw", 2),
                 ("L. Ron Hubbard", "", None, "Shadows From Boot Hill", 2),
                 ("James Axler", "Deathlands", 0.0, "Encounter", 1),
                 ("James Axler", "Deathlands", 2.0, "Red Holocaust", 1),
                 ("James Axler", "Deathlands", 63.0, "Devil Riders", 1),
                 ("James Axler", "Deathlands", 131.0, "Freak Pharm", 2),
                 ("Brandon Sanderson", "The Stormlight Archive", 1.0, "The Way Of Kings", 6),
                 ("Pierce Brown", "Red Rising Saga", 1.0, "Red Rising", 2),
                 ("Sarah Bailey", "Four Horsemen", 2.0, "Chaos", 1),
                 ("Dean Koontz", "", None, "TickTock", 6),
                 ("Dean Koontz", "Jane Hawk", 1.0, "The Silent Corner", 1),
                 ("Dean Koontz", "Jane Hawk", 3.0, "The Crooked Staircase", 1),
                 ("Dean Koontz", "Odd Thomas", None, "Forever Odd", 1),
                 ("Dean Koontz", "", None, "Sole Survivor", 1)]:
        check(f"pack 18: {want[3]}", want in inc, True)
    check("pack 18: 'Barry J hutchison' folder", {i.author for i in items if "Vajazzle" in i.title}, {"Barry J. Hutchison"})
    hb = next(i for i in items if i.title == "Branded Outlaw")
    check("pack 18: Hubbard track names", ss.audio_track_names(hb), ["Branded Outlaw - 01.mp3", "Branded Outlaw - 02.mp3"])


def make_mp3(path, tags):
    """A tiny but valid MP3 (silent MPEG frames) carrying the given ID3 frames."""
    from mutagen.id3 import ID3, TALB, TPE1, TPE2, TCOM, TDRC, COMM, TXXX
    os.makedirs(os.path.dirname(path), exist_ok=True)
    frame = b"\xff\xfb\x90\x00" + b"\x00" * 413                   # MPEG-1 layer III, 128 kbps, 44.1 kHz
    with open(path, "wb") as fh:
        fh.write(frame * 40)
    t = ID3()
    kinds = {"album": TALB, "artist": TPE1, "albumartist": TPE2, "composer": TCOM, "year": TDRC}
    for k, v in tags.items():
        if k in kinds:
            t.add(kinds[k](encoding=3, text=v))
        elif k == "comment":
            t.add(COMM(encoding=3, lang="eng", desc="", text=v))
        else:
            t.add(TXXX(encoding=3, desc=k, text=v))
    t.save(path)


def test_tags(tmp):
    if ss.MutagenFile is None:
        print("  (mutagen not installed - tag checks skipped)")
        return
    src = os.path.join(tmp, "Tagged Audiobooks")
    for n in (1, 2):           # unhelpful names; the tags know everything
        make_mp3(f"{src}/Crime Pack July 2025/XQ5F~1/{n:02d}.mp3",
                 {"album": "The Freedom Trap - Slade Series, Book 2", "artist": "Desmond Bagley", "year": "1971",
                  "comment": "Read by Gareth Armstrong", "AUDIBLE_ASIN": "B00ABCDEF1"})
    for n in (1, 2):           # rip with the narrator as artist and the author as composer
        make_mp3(f"{src}/Jim Butcher - Dresden Files/02 - Fool Moon/Fool Moon {n}.mp3",
                 {"album": "The Dresden Files 02.0 - Fool Moon", "artist": "James Marsters", "composer": "Jim Butcher"})
    for b in ("01 Along Came a Spider", "02 Kiss the Girls", "03 Jack & Jill"):
        for n in (1, 2):
            make_mp3(f"{src}/Alex Cross Audiobooks/{b}/{n:02d}.mp3", {"album": b[3:], "artist": "James Patterson"})
    out = os.path.join(tmp, "o4")
    items = ss.scan([src], "audio", out, {"hold_back": False}, log=quiet)
    rows = sorted((i.author, i.series, i.index, i.title, i.narrator, i.year) for i in items if "Patterson" not in i.author)
    check("tags outvote a character-named folder", sorted((i.author, i.series, i.index) for i in items if "Patterson" in i.author),
          [("James Patterson", "Alex Cross", 1.0), ("James Patterson", "Alex Cross", 2.0), ("James Patterson", "Alex Cross", 3.0)])
    check("tags fill author / series / title / narrator / year", rows,
          [("Desmond Bagley", "Slade", 2.0, "The Freedom Trap", "Gareth Armstrong", "1971"),
           ("Jim Butcher", "Dresden Files", 2.0, "Fool Moon", "James Marsters", "")])
    ss.execute(items, out, {}, log=quiet, sources=[src])
    import json
    with open(os.path.join(out, "Desmond Bagley", "Slade", "The Freedom Trap", "metadata.json"), encoding="utf-8") as fh:
        md = json.load(fh)
    check("metadata.json carries narrator / ASIN / series", (md.get("narrators"), md.get("asin"), md.get("series")),
          (["Gareth Armstrong"], "B00ABCDEF1", ["Slade #2"]))
    items = ss.scan([src], "audio", os.path.join(tmp, "o5"), {"hold_back": False, "read_tags": False}, log=quiet)
    check("tags can be switched off (title then comes from the folder)", "The Freedom Trap" in [i.title for i in items], False)


def main():
    tmp = tempfile.mkdtemp(prefix="shelf_sweeper_test_")
    try:
        for t in (test_names, lambda: test_duplicates(tmp), lambda: test_layouts(tmp), test_messy_names,
                  lambda: test_messy_tree(tmp), lambda: test_tags(tmp), lambda: test_pack1(tmp),
                  lambda: test_pack2(tmp), lambda: test_pack5(tmp), lambda: test_pack5_review(tmp), lambda: test_pack18(tmp), test_audible):
            try:
                t()
            except Exception as ex:      # a crash is a failure too
                import traceback
                FAILS.append("CRASH: " + "".join(traceback.format_exception(type(ex), ex, ex.__traceback__)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"Shelf Sweeper {ss.APP_VERSION}: {COUNT[0] - len(FAILS)} of {COUNT[0]} checks passed")
    for f in FAILS:
        print("  FAILED:", f)
    return 1 if FAILS else 0


if __name__ == "__main__":
    code = main()
    if sys.stdin and sys.stdin.isatty() and os.name == "nt":
        input("Press Enter to close")
    sys.exit(code)
