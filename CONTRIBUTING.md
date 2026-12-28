# Contributing

Thanks for looking at this. Shelf Sweeper's name parsing was shaped almost entirely by real, messy
libraries, and that is still the most valuable kind of contribution it can get.

## The single most useful thing you can do

Open a **Wrong author / series / title** issue with a real folder layout that gets sorted wrong:

1. What the folder and file names looked like. Rename anything private, but keep the *shape* exactly:
   number placement, separators, capitalization, brackets, extra words.
2. What Shelf Sweeper produced (author / series / # / title, or the note it showed).
3. What it should have produced.

A plain-text listing (`dir /s /b` on Windows, `find . -type f` on a NAS) is ideal: it can go straight into a
test. The preview CSV ("Save preview…" or **Download CSV**) is just as good.

## Code contributions

- `windows/shelf_sweeper.pyw` is the whole engine plus the Windows window. `docker/shelf_sweeper_web.py`
  is the web app around the same engine, and `docker/web/index.html` is the browser page.
- Run `python tests/test_smoke.py` before opening a pull request. CI runs it on Python 3.10 and 3.12.
- Any parser change needs a test: add a case to `tests/test_regressions.py` built from the layout that was
  wrong (the tests make tiny fake files in a temporary folder).

## Hard rules a contribution must never break

1. **The two copies of the engine are identical.** `windows/shelf_sweeper.pyw` and
   `docker/shelf_sweeper.pyw` must match byte for byte. Make the change once, copy the file to both folders.
   The smoke test fails otherwise.
2. **Scan writes nothing.** Not to the source, not to the destination.
3. **Copy never changes or deletes a source file.**
4. **Move deletes an original only after its new copy is complete and the same size**, and never deletes
   spare copies: they go to the `- Duplicates` folder.
5. **Nothing uncertain is filed silently.** Books whose author or title is a guess stay Held or Can't sort,
   unticked, until a person decides.
6. **Different books are never merged as duplicates**, even when their files have identical names.
7. **No network access unless the user turns on the Audible lookup.**
8. **Only folders inside the one being scanned are read** for names; never the folders above it.
9. **The engine needs only the Python standard library**, plus `mutagen` as an optional extra, and runs on
   Python 3.10 or newer.
10. **Version numbers agree everywhere.** Use `python tools/bump_version.py X.Y.Z`.

## What NOT to send

- Real audio or ebook files, or anything copyrighted, as test data. Tests use tiny fake files.
- Personal paths, NAS names, IP addresses, user names or e-mail addresses, in code, tests or issues.
- Changes that turn the online lookup on by default, or add another online service without an off switch.
- Changes that make Move, or anything else, delete files without the safety checks above.
- New required dependencies for the engine.

## Questions and ideas

Open an issue. For a feature idea, a short description of the real library problem it would solve is more
useful than a full specification.
