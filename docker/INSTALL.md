# Shelf Sweeper – Docker / NAS edition

The web version of Shelf Sweeper. It runs in a container on your NAS or server, and you use it from a browser.

## 1. Edit `docker-compose.yml`

| Line | Change it to |
|---|---|
| `/path/to/messy-audiobooks` | the folder with the books to sort |
| `/path/to/clean-library` | where Author / Series / Title should be written |
| `PUID` / `PGID` | your NAS user (run `id` over SSH), so Audiobookshelf can read the books |
| `TZ` | your time zone |
| `APP_PASSWORD` | optional: remove the `#` to ask for a password |

The messy folder is mounted **read-only** (`:ro`). Copy (the default) only reads it.
Remove `:ro` only if you want to use **Move**, which deletes each original after its new copy is checked.

## 2. Start it

From this folder:

```
docker compose up -d
```

This pulls the ready-made image `ghcr.io/gmwestrup/shelf-sweeper`.
To build it from these files instead, remove the `#` in front of `build: .` in `docker-compose.yml` and run:

```
docker compose up -d --build
```

**Portainer:** Stacks → Add stack → paste `docker-compose.yml` → Deploy.

## 3. Open it

`http://<nas-ip>:8066`

1. Choose **Audiobooks** or **Ebooks**, browse into `/library`, and press **+ Add** on each folder to sort.
2. Pick the folder inside `/clean` where the books should go.
3. Press **Scan**. Nothing is written yet. Click a row to fix it; tick or untick rows.
4. Press **Copy books**. A CSV report is saved in the clean folder.

**Keep it on your home network.** Do not port-forward it or expose it to the internet. See `SECURITY.md` in the repository.
