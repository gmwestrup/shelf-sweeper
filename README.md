<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
    <img src="assets/logo-light.png" alt="Shelf Sweeper" width="600">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/gmwestrup/shelf-sweeper/actions/workflows/tests.yml"><img src="https://github.com/gmwestrup/shelf-sweeper/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="https://github.com/gmwestrup/shelf-sweeper/actions/workflows/docker-publish.yml"><img src="https://github.com/gmwestrup/shelf-sweeper/actions/workflows/docker-publish.yml/badge.svg" alt="Docker image"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT license"></a>
</p>

<p align="center">
  Turns messy audiobook and ebook folders into a clean <b>Author / Series / Title</b> library<br>
  for <a href="https://www.audiobookshelf.org/">Audiobookshelf</a> and <a href="https://calibre-ebook.com/">Calibre</a>.
</p>

---

Shelf Sweeper reads folder names, file names and embedded tags (and, if you want, Audible's catalogue) to
work out who wrote each book, which series it belongs to and its number in that series. It shows you
everything first. Nothing is written until you press **Copy**, and the originals are never changed
unless you choose **Move**.

It comes in two forms that share one engine:

| | Desktop (Windows) | Web (Docker) |
|---|---|---|
| Runs on | your PC | a NAS or server, in your browser |
| File | `shelf_sweeper.pyw` / `ShelfSweeper.exe` | `ghcr.io/gmwestrup/shelf-sweeper` |
| Best for | folders on your PC, mapped drives, Google Drive | libraries that already live on the NAS |

![Before and after](docs/images/before-after.png)

## How it looks

Pick the folders, press **Scan**, and check the preview. Every book shows where it will go and why. Rows are
coloured by what needs your attention: **Held** (yellow) books need a quick look, **Can't sort** (lavender)
books are left out, and **Duplicates** (grey) are skipped in favour of the best copy.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/web-preview-dark.png">
  <img src="docs/images/web-preview.png" alt="Preview of a scan in the web version">
</picture>

Click any row to fix it. Type the author, series, number or title, and the destination updates at once.

<p align="center"><img src="docs/images/web-edit.png" alt="Edit book dialog" width="560"></p>

The Windows desktop app has the same steps and the same preview table, with folder pickers for your PC's
drives.

## What you get

```
Audiobooks   Author/Series/Title/            (standalone: Author/Title/)
               01 - <chapter>.mp3 ...         tracks renumbered in play order
               cover.jpg
               metadata.json + metadata.opf   title, authors, series + number, narrator, year...
Ebooks       Author/Series/Title/
               Title - Author.epub (+ .mobi / .pdf of the same book)
               metadata.opf + cover.jpg       series and number for Calibre
```

Book folders hold only the title. The series number goes into `metadata.json` / `metadata.opf`, where
Audiobookshelf and Calibre read it ("Sword of Truth #1").

## What it handles

- Series and numbers from all kinds of names: `Deathlands 000-020 @ 320kbps/000 Encounter.mp3`,
  `Piers Anthony. Xanth #1. A Spell for Chameleon`, `Shadow Saga [01] Shadow's Son`,
  `The Silent Corner - A Jane Hawk Novel`, `Carnage Four Horsemen, Book 1`, `harvath 3 - state of the union`
- Disc and part folders joined into one book: `CD1`/`CD2`, `The Way Of Kings [01]` ... `[05]`,
  `Red Rising (Part 1 of 2).m4b`
- Junk removed from names: bitrates, `(Unabridged)`, `read by ...`, `[GA]`, `(GraphicAudio)`, the author's
  name repeated in the title
- Author names tidied: `Rowling, J.K.` → `J. K. Rowling`, `Barry J hutchison` → `Barry J. Hutchison`
- Duplicates found: the best copy is kept, and a BBC radio drama is kept apart from the full reading
- Missing tracks caught, and audio shorter than the runtime in the folder name
- Books it can't name are not filed. **Held** books need a quick check, and **Can't sort** books (a folder
  name as the author, a "Side A" as the title) are left unticked so nothing lands in the wrong place

## Desktop (Windows)

1. Install Python 3.9 or newer from [python.org](https://www.python.org/downloads/).
2. `py -m pip install mutagen` (reads audio tags and running times; recommended).
3. Double-click `shelf_sweeper.pyw`.

To make a single `ShelfSweeper.exe` with the icon, double-click `build_exe.bat`.

**Or skip Python:** each [release](https://github.com/gmwestrup/shelf-sweeper/releases) has `ShelfSweeper.exe`
on its own, and `shelf-sweeper-windows-vX.Y.zip` with the exe, the user guide and the script.
A `shelf-sweeper-docker-vX.Y.zip` with the Docker files is there too.

Step by step instructions: [docs/USER_GUIDE.txt](docs/USER_GUIDE.txt).

## Web version (Docker)

The container shows the same scan → preview → copy workflow in a browser on port **8066**.

```yaml
services:
  shelf-sweeper:
    image: ghcr.io/gmwestrup/shelf-sweeper:latest
    container_name: shelf-sweeper
    restart: unless-stopped
    ports:
      - "8066:8066"
    environment:
      - PUID=1000          # the copied books will belong to this user
      - PGID=100
      - UMASK=002
      - TZ=Etc/UTC                 # your time zone, e.g. America/Chicago
      # - APP_PASSWORD=change-me
    volumes:
      - /path/to/messy-audiobooks:/library   # messy folders (add :ro if you only copy)
      - /path/to/clean-library:/clean         # the clean library is written here
      - ./config:/config                            # remembers your options
```

**Portainer:** Stacks → Add stack → paste the file above → Deploy. Then open `http://<nas-ip>:8066`.

| Setting | Default | |
|---|---|---|
| `/library` | | the messy folders to sort. Mount read-only (`:ro`) unless you use Move |
| `/clean` | | where Author / Series / Title is written. Point Audiobookshelf at it |
| `/config` | | saved options |
| `PORT` | `8066` | web port inside the container |
| `PUID` / `PGID` | `0` | owner of the copied files. Use your NAS user so Audiobookshelf can read them |
| `UMASK` | `002` | permissions for new files |
| `APP_PASSWORD` | | if set, the browser asks for it (any user name) |

Using it:

1. Choose **Audiobooks** or **Ebooks**. Browse into `/library` and press **+ Add** on each folder to sort.
2. Pick the folder inside `/clean` where the books should go.
3. Press **Scan**. Click a row to fix its author, series, number or title. Tick or untick rows, or
   filter by **Held**, **Can't sort** or **Duplicates**.
4. Press **Copy books**. A CSV report is saved in the clean folder, and **Download CSV** gets the preview
   at any time.

Build it yourself instead of pulling: remove the `#` before `build: .` in `docker-compose.yml` and run
`docker compose up -d --build`. The Docker zip on each release has everything needed for that.

## Repository

```
shelf_sweeper.pyw        engine + desktop app (Tkinter)
shelf_sweeper_web.py     web version (Flask), uses the same engine
web/index.html           the web page
assets/                  logo and icons (SVG sources, PNG, ICO)
docs/                    user guide and the pictures in this README
tests_shelf_sweeper.py   211 checks against made-up folders: python tests_shelf_sweeper.py
Dockerfile, docker-compose.yml, docker-entrypoint.sh
.github/workflows/       tests, Docker image to ghcr.io, exe and zips on each release tag
```

Releases: change `APP_VERSION` in `shelf_sweeper.pyw`, commit, then tag `vX.Y` and push the tag. GitHub
builds `ghcr.io/gmwestrup/shelf-sweeper:latest` and `:X.Y`, and attaches `ShelfSweeper.exe`,
`shelf-sweeper-windows-vX.Y.zip` and `shelf-sweeper-docker-vX.Y.zip` to the release.

## License

MIT. See [LICENSE](LICENSE).
