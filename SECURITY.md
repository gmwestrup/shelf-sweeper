# Security

## What Shelf Sweeper changes

| Action | What it writes or changes |
|---|---|
| **Scan** | Nothing. The preview is built in memory. |
| **Copy** (default) | Creates folders and files only in the destination you choose: the copied books, `metadata.json` / `metadata.opf`, `cover.jpg`, and a `_shelf_sweeper_report_<date>.csv`. Copied tracks are renamed and copied EPUBs get updated metadata inside them. Your originals are only read. |
| **Move** (opt-in) | Everything Copy does, then **deletes each original** once its new copy is complete and the same size, and removes source folders left empty. Spare copies (duplicates, other formats, books already in the library) are moved to a `<destination> - Duplicates` folder, never deleted. |
| **Settings** | Your options are saved in `.shelf_sweeper_settings.json` in your user folder (Windows edition) or `settings.json` in `/config` (Docker edition). |
| **Audible lookup** (off by default) | Sends each book's title and author to Audible's public catalogue API (`api.audible.<region>`). No account or key is used. Nothing else goes online. |

## Reduce the risk

- **Treat Scan as the dry run.** Read the preview before you press Copy; nothing is written before that.
- **Use Copy, not Move**, until you trust the results on your library. Copy never touches the originals.
- **Keep a backup** before any Move, and test on a copy of a few folders first.
- **Write into a new, empty destination**, not into the folder Audiobookshelf or Calibre is already
  managing. Point those programs at the result afterwards, or pause their library scans and folder
  watchers while Shelf Sweeper is writing.
- **Docker:** keep the messy folder mounted read-only (`:ro`, as in the supplied `docker-compose.yml`).
  Set `PUID` / `PGID` to your own NAS user rather than running as root.

## The web edition has no user accounts

The Docker edition's web page has no login, only an optional single password (`APP_PASSWORD`, sent with
plain HTTP Basic authentication, so it is readable on the network). Anyone who can reach port 8066 can
browse the mounted folders and start a copy or move. So:

- Run it on your home network only.
- **Never port-forward it or expose it to the internet.** For remote access, use a VPN or an
  authenticating reverse proxy with HTTPS.
- It can only browse and write inside the folders mounted at `/library` and `/clean`; requests for any
  other path are refused.

The Windows edition is a desktop window and opens no network port.

## Reporting a vulnerability

Please use GitHub's private reporting: **Security → Report a vulnerability** on this repository. Include
what you found and how to reproduce it. Please don't open a public issue for security problems.
