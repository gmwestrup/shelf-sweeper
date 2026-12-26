# Changelog

All notable changes to Shelf Sweeper are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses
[Semantic Versioning](https://semver.org/) from 3.9.1 on. Versions before 3.5 were released without recorded dates.

## [Unreleased]

### Added
- The repository is now laid out in two editions that share one engine: `windows/` (desktop app, exe build) and `docker/` (web version, Dockerfile, compose). `tests/test_smoke.py` checks that the shared files are identical.
- Automatic releases: changing the version and pushing to `main` builds `shelf-sweeper-vX.Y.Z.zip`, `shelf-sweeper-windows-vX.Y.Z.zip`, `shelf-sweeper-docker-vX.Y.Z.zip` and `ShelfSweeper.exe`, creates the GitHub release from this changelog, and publishes the Docker image. No manual tagging.
- CI on Python 3.9 and 3.12 for every push and pull request.
- `tools/bump_version.py` (updates every version spot and this changelog) and `tools/changelog_section.py`.
- `CONTRIBUTING.md`, `SECURITY.md`, `RELEASING.md`, issue templates (bug, feature, wrong author / series / title) and a pull request template.
- Workflow diagram and example output images in `assets/`.
- `docker/INSTALL.md`: short setup guide for the Docker edition.

### Changed
- `docker-compose.yml` mounts the messy folder read-only (`:ro`). Remove `:ro` only to use Move.
- The user guide moved to `windows/USER_GUIDE.txt`; the regression checks moved to `tests/test_regressions.py`.

### Removed
- The `tests.yml` and `release-exe.yml` workflows (replaced by `ci.yml` and `release.yml`).

### Fixed
- The regression suite's crash report works on Python 3.9.

## [3.9.1] - 2026-12-25

### Fixed
- Folders above the one you scan are no longer read for series names. A "(DT6 - read by ...)" folder could pick up a series from a parent folder outside the scan.

### Changed
- GitHub workflows use the current (Node 24) versions of their actions.
- Each release also gets a Windows zip and a Docker zip, and `docker-compose.yml` can build the image itself (`build: .`).
- Real-looking NAS paths and drive letters in the docs replaced with placeholders.

## [3.9] - 2026-12-25

### Added
- Web version (shelf_sweeper_web.py) for a NAS: run the Docker image ghcr.io/gmwestrup/shelf-sweeper and open http://<nas>:8066. Same engine as the desktop app: pick folders, Scan, fix rows in the preview, Copy or Move, download the CSV. See `docker/INSTALL.md` for docker-compose / Portainer setup.
- New logo and app icon: shown in the window and taskbar, and built into ShelfSweeper.exe by build_exe.bat.

### Fixed
- Track names: "L Ron Hubbard - 0802 Spy Killer 1of2.mp3" now becomes "Spy Killer - 01.mp3" (the author's name without dots is recognised).

## [3.8] - 2026-12-08

_From a real run of 3.7 on "Audiobook Collection 18"_

- Series and title no longer swap when the album tag is just the series name: Rogue Angel #1 Destiny (was series "Destiny", title "Rogue Angel"), Space Team Universe #2 The Wrath of Vajazzle, Galactic Football League - The Rider, Goblin War (was titled "The Goblin Trilogy").
- Necroscope #1 keeps its title "Necroscope" (an album tag "Necroscope Series" no longer replaces it).
- Audible lookup no longer fills in genre shelves as a series ("Western Short Stories Collection" on the Hubbard stories), nor a one-book "series" named like the book ("Innocence", "What the Night Knows"), and the author is removed from Audible series names ("Dean Koontz: From the Vault").
- A BBC radio drama / dramatization is kept apart from the full reading of the same book instead of being skipped as a duplicate: "The Russia House" and "The Russia House - BBC", "Ripley's Game - BBC".
- All-lowercase series names are capitalised ("harvath" -> Harvath).
- "Choice Of The Cat Book (1 of 2)" -> Choice Of The Cat.

## [3.7] - 2026-12-08

_Fixes from "Audiobook Collection 18"_

- James Axler's Deathlands: folders like "Deathlands 000-020 @ 320kbps" hold one whole book per file (000 Encounter.mp3, 001 Pilgrimage To Hell.mp3...). Each file is now its own book: James Axler / Deathlands / #0 Encounter. Bitrates ("@ 320kbps") and number ranges ("129-150") are no longer part of series names, and "(Scorpion God #1)" sub-series give way to the folder's series.
- L. Ron Hubbard: "L. Ron Hubbard Radio Stories" is the author's folder (not author "L. Ron" with series "Hubbard Stories"). The 4-digit codes ("0803 Branded Outlaw") are dropped from titles, and album tags like "2011 - 09 - Shadows from Boot Hill" no longer turn the title into "09".
- GraphicAudio releases split into part folders or files are joined into one book: "The Way Of Kings [01]" ... "[05]", "The Stone Wolves 1 of 2" / "2 of 2", "Red Rising (Part 1 of 2)" / "(Part 2 of 2)", "The Way Of The Wolf 01" / "02", "EMPYREAN0101" / "EMPYREAN0102".
- "GA - ", "[GA]", "(GraphicAudio)" and "Graphic Audio - " are dropped from names; GraphicAudio is never taken as the author.
- Series markers read from names: "Shadow Saga [01] Shadow's Son", "Galactic Football League [01-02]", "Throne of Glass 0.1 - 0.5 - ...", "Book .5 - Goblin Tales", "#1 All Systems Red", "The Silent Corner - A Jane Hawk Novel", "2017 (1) The Silent Corner", "1998 01 Fear Nothing", "Vampire Earth 5 - Valentine's Exile" (series, not author), "Galactic Football League Novella [The Detective]", "Carnage Four Horsemen, Book 1" -> Four Horsemen #1 Carnage.
- "Odd Thomas Series" folder: the books inside get series Odd Thomas.
- "Alt. Version" / "Alternate Version" folders are other copies, not a series.
- Numbered disc folders "01", "02"... inside a book folder are discs (TickTock).
- "(Parts 02)" is a part count, not a book number (Demon Cycle).
- Year-prefixed titles among year-named folders lose the year ("2017 The Bone Farm").
- Dotted folder names read correctly ("Tana.French.-.Dublin.Murder.Squad.5.-.The.Secret.Place").
- "Barry J hutchison" -> Barry J. Hutchison; "E. E. Knight" is recognised as a name; "Carré" and "Carre" are the same author.

## [3.6] - 2026-12-06

_Second look at "Audiobook Collection 5"_

- New "CAN'T SORT" category. A book that can't be named Author / Series / Title in any close form is marked CAN'T SORT, shown in lavender and left unticked. Examples: the "author" is really a folder ("Fan Made", "Movie Novelizations", "Read-Along Books"), or the "title" is really a track or side ("Side A", "Chapters", "Sample", "Disney-French, ANH-A"). The note says why. Tick one to copy it anyway, or double-click to fix it first. Books that are close but need a check (no author found, or an author that isn't a person's name, like "DragonLance") are still HELD FOR REVIEW as before. The summary line counts both. Both are part of the "Hold back books with uncertain author/title" option.
- Folder names are no longer used as authors: "Fan Made", "Movie Novelizations", "Aftermath Trilogy", "Abridged", "Unabridged (Random House)"... A series-like name ("... Trilogy", "... Series") becomes the series instead.
- Series names repeated in titles are removed: "Star Wars Fate of the Jedi Abyss" -> Fate of the Jedi / Abyss; "Coruscant Nights II, Street of Shadows" -> #2 Street of Shadows; "The High Republic - Tempest Runner" in a "The High Republic" folder. "Star Wars" is dropped from the start/end of titles ("The Science of Star Wars" keeps it).
- Front matter stays with its book: "15 Prologue", "15 Part One-Intersection", "Outro.mp3"... are one book (The New Jedi Order 15 - Remnant), not 16. "D1-01 - Harper Audio Presents" ... "D6-08" is one book (Mister B. Gone). A folder named after one of its stories is one book (The Inhuman Condition). "Cabal 1-8" + "Cabal 9 the end" is one book.
- The same short story read by different people is a duplicate again (Gene Wolfe's "Mute (NA)" and "Mute (Polk)"): reader, bitrate, running time and size are not part numbers.
- "Isaac Asimov Foundation Audiobooks" -> Isaac Asimov / Foundation. "Nicholas Spark AUDIObooks" (misspelt author) is no longer used as a series. "Galapagos" is no longer the series of the "Bluebeard" folder inside it.
- "Star_Wars_Droid_World" is no longer turned into "Star, Wars, Droid, World".
- "(Unabridged - Larry McKeever)" and "(unabridged) Chuck Benson" are taken as the narrator.
- "Alphabet Squadron - Book 3 - Victory's Price": the first part is the series, not the author.
- Untitled trailing words dropped: "Stork Naked full" -> Stork Naked.

## [3.5] - 2026-11-22

_Audible lookup + fixes from "Audiobook Collection 5"_

- Audible lookup (Options, off by default, needs internet): after the scan each audiobook is searched on Audible's public catalog by title + author (pick your Audible region in the box next to it; US by default). Only a confident match is used - same author and near-identical title. It fills in what is missing: series and book number, narrator, year, publisher, ASIN, description and genre, written into metadata.json / metadata.opf. It never renames a book on a weak match and never replaces a name already found; matched books show "Audible match <ASIN>". Expect roughly a second per book.
- Names are just Author / Series / Title: anything in ( ) or [ ] is dropped once useful information (year, book number, narrator) has been taken out of it; "read by ...", "narrated by ...", "Narrated", "Unabridged", "Audiobook Full" no longer end up in names.
- The author's name is removed from series and titles ("Piers Anthony Xanth" -> Xanth, "Lost Stars # Claudia Gray" -> Lost Stars, "The Gray Man [Mark Greaney.2009]").
- "Read by Tony Britton" / "Narrated by ..." folders are recognised: the book is the folder above and the name becomes the narrator. "Extras" folders are skipped.
- Books that share a file name are no longer marked as duplicates when their book numbers differ (R. A. Salvatore's Legend of Drizzt, parts 1/2 of the same book in one folder).
- Inconsistent book numbering: "Piers Anthony. Xanth #1. A Spell for Chameleon", "SoT 01 - ..." (Sword of Truth), "The Dark Tower 4.5 - ...", "Ryanverse 04 - Tom Clancy - Patriot Games", "Book 01 - The Dark Elf Trilogy - Homeland" (series folder wins over the sub-series), "(bk1)", "Episode 3", "03A" tracks.
- Part sub-folders ("1_ Part I - Arrival", "2_ Part II - ...") join into one book (Clive Cussler).
- Franchise top folders ("Star Wars AudioBooks") are not taken as an author or series.

## [3.4]

_Fixes from the second run on "Audiobook Collection 2"_

- One book per folder, not one per track: "Tiamat's Wrath - 00 Prologue Holden" ... "51 Epilogue", "Auberon - 01 Opening Credits / 02 Main Part / 03 End Credits", "01 All the Myriad Ways" ... "07 Unfinished Story No. 1" (a story collection), "4,6 Step 3 - ..." (day 4, track 6).
- Course and disc folders are joined: "Day 1 ... Day 7", "Komplett\1 ... 6", "D01 ... D12", "StoneColdUnabridgedPart1/2", "Ultimate.Relationship.Program.CD1", "(Disc 2)".
- Whole books are never merged: "Sigma Force - 01 - Sandstorm.m4b", "1 Darkly dreaming dexter.mp3", the Harry Potter mp3s - one book each, with the series number from the name.
- "narrated by Jefferson Mays" folders are skipped as structure; an album-artist tag that is really the narrator no longer replaces the author. Album tags like "[The Expanse 8.0] Tiamat's Wrath", "HP-2 Harry Potter ...", "Dexter 07", "10 - I, Robot - Isaac Asimov - 1950" are understood.
- Numbered lists: "2 - Dune - Frank Herbert - 1965" -> Frank Herbert\Dune (year 1965); "5 - 1984 - George Orwell - 1949" keeps 1984 as the title. When both halves could be names ("Red Mars - Kim Stanley Robinson") the order the sibling folders use decides.
- Tight names: "Larry Niven-Moties-#1-The Mote in God's Eye", "Larry Niven-KSU#4-Collection-Neutron Star" -> series Moties #1 / Known Space Universe #4 ("KSU" expanded from the folder above).
- "Nora Roberts Trilogy Chesapeake 1-Sea Swept", "...the O'hurley saga 3 - Skin Deep", "...Irish Series-Gallaghers of Ardmore-1Jewels of the Sun" -> author / series #n / title.
- "Orson Scott Card - Alvin Maker - Book 6 - The Crystal City", "Twilight Saga 02 - New Moon", "JD Robb - In Death 10 Loyalty in Death 1999", "DragonLance - Preludes 2 - Vol. 3 - Tanis" (-> Preludes #2.3), "Temperance Brennan Bare Bones" (series prefix without a number).
- Scene names: "TheGrapesofWrathPart1_mp332" -> "The Grapes of Wrath" (parts joined), "OnceThereWasaWar" -> "Once There Was a War". ALL-CAPS titles are tidied ("SANCTUARY").
- Junk removed: "(3 Parts - U)", "(4 Discs - A)", "(complete series)", "(Merged mp3s)", "Komplett", " - Unb", "audiobook by J.K. Rowling", "Audiobook 1" (not a series), "A-Z".
- Author fixes: "J.K. Rownling" -> J.K. Rowling, "Niven & Pournelle" -> Larry Niven, "Robert A Heinlein" and "E E 'Doc' Smith" are names; "Cat's Cradle" and "Sci Fi" are not. "Dexter + Twilight" (a mixed pack) is never an author; "Tory Brennan" is not merged into "Temperance Brennan"; "Raistlin Chronicles" is not merged into "Chronicles".
- Tags are read even from MP3s whose audio header is damaged.
- Initials always get a period and a space: "J.K. Rowling", "JK Rowling" -> "J. K. Rowling", "James S.A. Corey" -> "James S. A. Corey", "Robert A Heinlein" -> "Robert A. Heinlein", "J.R.R. Tolkien" -> "J. R. R. Tolkien" (author folders, metadata.json/.opf, narrators, ebooks). Books already in your library under "J.K. Rowling" are still recognised as the same author.

## [3.3]

_Fixes from the first run on "Audiobook Collection 1"_

- Disc folders are joined into one book: "One Door Away From Heaven (1of17)" ... "(17of17)", "The Last Juror 01" ... "10", and numbered part folders like "3_ Quenta Silmarillion". (Dean Koontz's One Door Away From Heaven was 17+ separate "books"; now one book, 324 tracks.)
- Small numbered M4B files are parts of one book ("01 phantom1.m4b" ... "12 phantom12.m4b").
- Track names: "I.mp3 / II.mp3", "Part  III.mp3", "pt. 1 of 2", "65511_001_IN.mp3" (catalogue number), "Audio Books - Dan Brown - Digital Fortress 01", "1_ Book I - Chapter 01 - ...".
- Brackets are read, not thrown away: "[Prey 16]" / "[Bourne 01]" -> series + number, "[1971]" -> year, "Robert Ludlum's [Bourne Series]" -> series Bourne, "[Novels]" ignored.
- "(DT6 - read by George Guidall)", "(with Peter Straub - read by ...)" -> narrator (+ number); "(20 short stories)", "(185 MP3s - U)", "(Complete and Uncut Edition)", "(by uploader)" removed.
- "11.22.63" is a title, not a running time. "77 Shadow Street" keeps its 77. "TheBroker" -> "The Broker".
- "The Lord of the Rings - The Two Towers" (shared by several books) -> series + title.
- A folder named after a character ("Alex Cross Audiobooks"): when the audio tags of most of its books name someone else (James Patterson), the tags win and the folder name becomes the series. Titles that contain the name ("I, Alex Cross", "Kill Alex Cross") are left whole.
- "Narnia AudioBooks\01 The Magician's Nephew": series Narnia even when the author is unknown.
- A series that is just the author's name ("Robert Ludlum [Novels]") is dropped.

## [3.2]

_Reads the audio tags, and much messier names (tested against a large real library)_

Embedded tags (option "Audiobooks: read embedded tags", on by default; needs mutagen)
- One file per book is opened. Its album, artist, composer, series/part, narrator, year, publisher, ASIN and description are used to confirm or complete what the names say: folder "XQ5F~1\01.mp3"  +  album "The Freedom Trap - Slade Series, Book 2" -> Desmond Bagley\Slade\The Freedom Trap   (#2, narrator, year, ASIN in metadata.json)
- Names still win when they are clear. Tags settle doubtful cases: authors guessed from a pack folder ("Crime Pack July 2025"), "Title - Author" order, titles like "01" or "7".
- Rips with the narrator as artist and the author as composer are recognised (Dresden Files).
- Narrator, publisher, ASIN and description go into metadata.json / metadata.opf, so Audiobookshelf shows them without a match. Untick the option for very slow cloud drives.
Pack and folder names
- "Brian Lumley Necroscope Audiobooks", "L.B. Hathaway Posie Parker Audiobooks", "Christine Feehan's Dark Series", "Anne Perry  Monk Series Audiobooks", "Mickey Spillane - Mike Hammer Series", "G.K.Chesterton - FATHER BROWN" -> author + series.
- Collections are never authors: "Crime Pack July 2025", "DC-Complete Graphic Audiobooks", "Naxos Audiobooks Non-Fiction Collection", "Audible Top Thrillers 2019", typos like "Audiooks" / "Paxk", and Windows short names like "AK4FDU~V".
- "Grunt (Mary Roach)", "Oz ... Complete Collection by L. Frank Baum", "Title By Author", "Adrian Tchaikovsky-Cage of Souls", "Tamsyn Muir- Nona the Ninth".
- "Middlegame\0 M4B" or "Book\MP3" sub-folders are another copy of the same book (best kept). "Witchmark V1.mp3" + "Witchmark - C.L. Polk.mp3" in one folder = two copies of one book.
Titles and series
- Codes and numbers become the series number, never part of the title: "LR06 - ", "MO02 - ", "B00 ", "#1 ", "Harvath 1 - The Lions of Lucerne", "Necroscope Book 9 - ...", "A Chorus of Dragons Book I - ...", "Alex Delaware 34 The Wedding Guest", "Maximum Ride 03 Saving the World ... 2007 001-004", "... Inspector Maigret Book 11".
- Years come out of titles into the year field: "1974 After the Last Race" (when the neighbouring folders are dated too), "1994 - Diamond Mask", "... Father Brown, 1911".
- Removed from titles: (read by ...), (writing as ...), (Naxos), (Updated Version), (2024 edition), (LQ Audio), (Short), 22GB, 64k mp3s, V1, "| Audiobook", narrator names repeated on the end of titles ("Burning Angel - Mark Hammer").
- "Killing England - The Brutal Struggle for America" -> title + subtitle (kept in metadata).
- Track files: "BS01-22 ..." (part 1 of 22), "001-End", "1 - 001 - Introduction", cassette "side01", typos in a few track names ("Belgtave Square") no longer split a book.
- Fixed: names with the initial "A." (A.E. van Vogt, A.J. Finn) were not seen as names.
What still needs your eye: graphic-audio collections (Batman, Deadpool... are characters,
not authors - the tags usually fix them), box sets, and books whose only clue is a
character name. They are flagged and held back as before.

## [3.1]

_Book folders are the title only_

Terry Goodkind\Sword of Truth\Wizards First Rule\    (was "Vol 1 - 1994 - Wizards First Rule")
- No number, "Vol", "Book" or year in any folder or title. The number goes in the series number field (metadata.json / metadata.opf for audiobooks; metadata.opf and inside the EPUB for ebooks) and shows in the "#" column of the preview.
- Because the number now lives only in those files, they are always written for series books.
- Re-running on a title-only library keeps the numbers (read back from metadata.json).
- Want the old style? Options > "Book folder name" > Vol / Volume / Book.
- Ebooks with the "Loose files" layout still get "01 - Title.epub", as loose MOBI/PDF files have nowhere else to carry the number.
- Audiobookshelf: Settings > Libraries > edit library > Scanner - keep "metadata.json / OPF" above "Folder structure" (the default) so the series number is picked up.

## [3.0]

_Duplicates, Calibre folders, nothing uncertain gets filed_

Duplicates
- The same book is recognised despite spelling: "The Martian" = "Martian, The (Unabridged)", "Don't Look Back" = "Dont Look Back", "&" = "and", "A Novel" ignored.
- The BEST copy is kept, not the biggest: a complete copy beats one with missing parts or a short runtime, then richer details, then a single .m4b over loose MP3s, then size. The kept row says "Best of 3 copies"; each skipped row says why and where the kept one is.
- "Possible duplicate of 'Hackers' - check" marks near-matches (same author, one title is the other plus a subtitle). Both are kept until you decide.
- "Check destination for books already there": books already in the destination - even under an older naming style ("Book 1 - Title") - are marked ALREADY IN LIBRARY and not copied again.
- Clean-up (Move only): spare copies are moved out of the source into a folder NEXT TO the destination, e.g. "D:\CleanLibrary - Duplicates\", sorted into Duplicates \ Other formats \ Already in library. Nothing is ever deleted - look through it, then delete it yourself. With Copy, the source is never changed, so duplicates simply are not copied.
- Two different books can never land in one folder (the second gets " (2)" and a note).
Calibre
- One folder per book with every format, metadata.opf and cover.jpg. In Calibre use Add books > "Add from folders and sub-folders" > "Assume one book per folder": it reads the .opf, so author, series and number arrive correct for every format. Prefer plain files? Options > Ebook layout > "Loose files".
- All formats of a book are now kept by default (tick "keep only the best format" for one).
Held for review
- Books whose author or title is a guess ("Author unknown", "may be a series, not the author"...) are left unticked instead of being filed under Unknown Author. Fix the row (double-click) or tick it (space bar) and it goes with the rest. Option can be turned off.
Also
- "Sorted\Terry Goodkind\Sword of Truth\..." - a plain container folder is no longer taken for the author. Index folders (A, B, A-C, #) are ignored. "Title, The" is put right.
- Windows' forbidden names (CON, NUL, AUX...) are made safe. Options are remembered.
- tests_shelf_sweeper.py: double-click (or "py tests_shelf_sweeper.py") to self-check the program on pretend folders (210 checks in 3.9, incl. tagged MP3s). Nothing of yours is touched.
- Details are worked out from your files and folders only. Nothing is looked up online.
RE-RUN TIP: point a 3.0 run at a NEW, empty destination rather than on top of an older one.

## [1.6]

- Fixed "Scan failed: max() iterable argument is empty" at the end of big scans. The final tidy-up steps can no longer lose a finished scan - a step that hits something odd is skipped and noted in the log.
- Track names with the number in the middle are understood: "World of Warcraft Traveler, Book 03 - Shining Blade - 02 - Chapter One.mp3" (was split into 42 books; now one book with chapter names kept).
- "Series, Book 02 - Title", "...UnabridgedPart1.mp3", folders like "World of Warcraft Traveler - Greg Weisman" (series + author), "Warcraft Audio" / "BBC Radio" folders (collections, not authors), "Michael Connelly Audiobooks 2026".
- Books whose author came only from the name (e.g. "Jaina Proudmoore - Tides of War") are double-checked against the audio file's author tag.

MAIN AUTHOR (new in 1.5)
Option "Author folder name":
Main author only (default)  James Patterson\Private Tokyo
All authors                 James Patterson & Adam Hamdy\Private Tokyo
The main author is the first-listed one - unless a co-author is clearly the one you
collect (3+ of your books and at least twice as many), e.g. "Black House" by Peter
Straub & Stephen King files under Stephen King. Every author is still written into the
book's metadata, so Calibre and Audiobookshelf show them all. In the edit window the
first author you type is the main one.

MESSY DOWNLOAD FOLDERS (new in 1.4)
- Loose books in one folder are split apart: "Ugly Love 1 of 8.mp3", "Badass Habits-Part01.mp3", "Rich People Problems [06-13].mp3", "Dune.m4b"... each becomes its own book. Parts of one book spread over two folders are joined.
- Part numbers in any style: 1 of 8, Part01, [06-13], CD 05, chapter 47, disc-track (1-08, 10-14), 001.mp3. Gaps are flagged, e.g. "Missing parts: 2, 5 (of 8)".
- Duplicate downloads ("...1 of 5(1).mp3") are skipped.
- "Title - Author" is recognised as well as "Author - Title". When a name could go either way, the author you have on other books wins.
- Series from names like "Stephen Leather - Jack Nightingale 01 - Nightfall", "Matt Standing 03 Still Standing (2023)", "02 Soft Target" in a numbered series folder, "( Orphan X 1.5 )", "Hurwitz, Gregg - Rackley 04".
- Author packs: a source named "Stephen Leather Audiobooks" names the author; "Dan Shepherd Series" folders become the series.
- Track names cleaned: "Stephen Leather - Still Standing - 31 of 39 - Chapter 31.mp3" becomes "31 - Chapter 31.mp3"; real chapter titles are kept.
- Ebooks: MOBI/AZW3 files' built-in title and author are read. EPUB/Kindle/PDF copies of one book share series details (since 3.0 all formats are kept unless you tick "keep only the best format": EPUB > AZW3 > MOBI > PDF).
- Folders of Canva templates, fonts, PLR, courses, prompts, stock photos, comics and magazines are skipped (option). Comics (.cbz/.cbr) are left out unless ticked.

[Unreleased]: https://github.com/gmwestrup/shelf-sweeper/compare/v3.9.1...HEAD
[3.9.1]: https://github.com/gmwestrup/shelf-sweeper/releases/tag/v3.9.1
