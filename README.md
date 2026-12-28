<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
    <img src="assets/logo-light.png" alt="Shelf Sweeper" width="600">
  </picture>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-E0A23A"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-1D5662">
  <a href="https://github.com/gmwestrup/shelf-sweeper/actions/workflows/ci.yml"><img alt="CI status" src="https://github.com/gmwestrup/shelf-sweeper/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Windows and Docker" src="https://img.shields.io/badge/editions-Windows%20%7C%20Docker-1D5662">
  <a href="CHANGELOG.md"><img alt="Version 3.9.1" src="https://img.shields.io/badge/version-3.9.1-E0A23A"></a>
</p>

<p align="center">
  Sorts messy audiobook and ebook folders into a clean <b>Author / Series / Title</b> library<br>
  for <a href="https://www.audiobookshelf.org/">Audiobookshelf</a> and <a href="https://calibre-ebook.com/">Calibre</a>.
</p>

---

Shelf Sweeper reads folder names, file names and the tags inside the files (and, only if you turn it on,
Audible's catalogue) to work out who wrote each book, which series it belongs to, its number in that
series and its title. It shows you everything in a preview first. **Nothing is written until you press
Copy**, and Copy only reads your originals.

![How Shelf Sweeper works: messy folders, scan, preview, copy](assets/workflow.svg)

## Two editions, one engine

| | Windows edition | Docker edition |
|---|---|---|
| Runs on | your PC, as a desktop app | a NAS or server; you use it from a browser |
| Folder | [`windows/`](windows/) | [`docker/`](docker/) |
| Download | `ShelfSweeper.exe` or `shelf-sweeper-windows-vX.Y.Z.zip` | image `ghcr.io/gmwestrup/shelf-sweeper` or `shelf-sweeper-docker-vX.Y.Z.zip` |

Both use the same `shelf_sweeper.pyw` engine; the test suite checks the two copies are identical.
Downloads are on the [Releases](https://github.com/gmwestrup/shelf-sweeper/releases) page.

## What you get

![Example: the preview, with books ready to copy, one held for a check, one left out and one duplicate](assets/example-output.svg)

```
Audiobooks   Author/Series/Title/            (standalone: Author/Title/)
               Title - 01.mp3 ...             tracks renumbered in play order
               cover.jpg                      the cover image from the book's folder
               metadata.json + metadata.opf   title, authors, series + number, narrator, year
Ebooks       Author/Series/Title/
               Title - Author.epub (+ .mobi / .pdf of the same book)
               metadata.opf + cover.jpg       series and number for Calibre
             _shelf_sweeper_report_<date>.csv  one row per book: where it went and why
```

Book folders hold only the title. The series number goes into `metadata.json` / `metadata.opf`, where
Audiobookshelf and Calibre read it ("Sword of Truth #1").

## Install

**Windows, no Python:** download `ShelfSweeper.exe` from the
[latest release](https://github.com/gmwestrup/shelf-sweeper/releases/latest) and double-click it.

**Windows, with Python 3.10+:**

```
py -m pip install mutagen
py windows\shelf_sweeper.pyw
```

`mutagen` reads audio tags and running times. It is optional but recommended. To build your own exe,
double-click `windows\build_exe.bat`.

**Docker / NAS:** copy [`docker/docker-compose.yml`](docker/docker-compose.yml), change the two
`/path/to/...` lines to your folders, then:

```
docker compose up -d
```

Open `http://<nas-ip>:8066`. In Portainer: **Stacks → Add stack**, paste the file, **Deploy**.
[`docker/INSTALL.md`](docker/INSTALL.md) explains every setting.

| Setting | Default | |
|---|---|---|
| `/library` | | the messy folders, mounted read-only (`:ro`) |
| `/clean` | | where Author / Series / Title is written; point Audiobookshelf at it |
| `/config` | | saved options |
| `PORT` | `8066` | web port inside the container |
| `PUID` / `PGID` | `0` | owner of the copied files: use your NAS user so Audiobookshelf can read them |
| `UMASK` | `002` | permissions for new files |
| `APP_PASSWORD` | | if set, the browser asks for it (any user name) |

## Usage

1. Choose **Audiobooks** or **Ebooks** and add the messy folders (web: browse into `/library` and press **+ Add**).
2. Choose an empty destination folder (web: a folder inside `/clean`).
3. Press **Scan**. Every book shows where it will go and why. Click (web) or double-click (Windows) a row
   to fix its author, series, number or title; tick or untick rows; filter by **Held**, **Can't sort** or
   **Duplicates**.
4. Press **Copy**. A CSV report of every book is saved in the destination.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/web-preview-dark.png">
  <img src="docs/images/web-preview.png" alt="Screenshot of the web edition after a scan">
</picture>

The full guide to every option is [`windows/USER_GUIDE.txt`](windows/USER_GUIDE.txt).

## How it sorts books

1. **Find the books.** Each folder of audio files is a book. Disc and part folders (`CD1`, `CD2`,
   `Part 1 of 2`, `[01]`…`[05]`) are joined into one book; a folder holding one whole book per file
   (`000 Encounter.mp3`, `001 Pilgrimage To Hell.mp3`) is split. Ebooks are one book per file, with other
   formats of the same book kept together.
2. **Read the names.** Author, series, number and title are worked out from the tags inside the files,
   the folder layout (`Author/Series/Title`), and the folder and file names (`Author - Series 01 - Title`,
   `Series #1. Title`, `Title (Series Book 1)`…). Bitrates,
   "Unabridged", "read by …", publisher tags and the author's name repeated in the title are removed.
   Author names are tidied (`Rowling, J.K.` → `J. K. Rowling`). Optional: confirm series and numbers on
   Audible.
3. **Decide what is safe to file.** A book whose author or title is only a guess is **Held**: left
   unticked until you fix it or tick it. A name nobody could sort (a folder name as the author, "Side A"
   as the title) is **Can't sort** and also left unticked, so nothing lands in the wrong place.
4. **Find duplicates.** Two copies of the same book (same author, title and number) are compared and the
   best one is kept: the complete copy, then the one with full metadata, then the single-file M4B, then
   the larger one. Different books whose files happen to have the same names are never merged. A BBC radio
   drama is kept apart from the full reading of the same book. Books already in the destination are skipped.
5. **Copy.** Each file is written to a temporary `.part` file, its size is checked, and only then is it
   renamed into place. Tracks are renumbered in play order and `metadata.json` / `metadata.opf` are written.

## Safety

- **Scan never writes anything.** The preview is built in memory.
- **Copy only reads your originals.** In Docker the messy folder is mounted read-only.
- **Move is opt-in.** It deletes each original only after its new copy is complete and the same size,
  then removes source folders that are left empty. In Move mode, spare copies (duplicates, other formats,
  books already in the library) are moved to a `<destination> - Duplicates` folder, never deleted.
- **Online lookup is off by default.** When you turn on the Audible lookup, it sends book titles and
  authors to Audible's public catalogue API. Nothing else goes online.
- The web edition has no user accounts. Keep it on your home network; see [SECURITY.md](SECURITY.md).

Before a big Move, test on a copy of a few folders, and keep a backup.

## Repository

```
windows/                 Windows edition: shelf_sweeper.pyw, build_exe.bat, user guide
docker/                  Docker edition: same shelf_sweeper.pyw, web app, Dockerfile, compose
assets/                  logo, icon, workflow diagram and example output
docs/images/             screenshots used in this README
tests/test_smoke.py      run: python tests/test_smoke.py  (also runs tests/test_regressions.py)
tools/                   bump_version.py, changelog_section.py
.github/workflows/       CI, automatic releases, Docker image
```

## Contributing, security and releases

- [CONTRIBUTING.md](CONTRIBUTING.md): the most useful contribution is a real (anonymized) folder layout
  that gets sorted wrong.
- [SECURITY.md](SECURITY.md): what the tool changes, how to keep it safe, how to report a problem.
- [CHANGELOG.md](CHANGELOG.md): what changed in each version.
- [RELEASING.md](RELEASING.md): how a new version is released (automatically, from a version bump).

## License

MIT. See [LICENSE](LICENSE).
