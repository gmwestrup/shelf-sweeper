# Shelf Sweeper – Windows edition

The desktop app. Everything happens on your PC; nothing is uploaded.

## Run it

**No Python?** Download `ShelfSweeper.exe` from the
[latest release](https://github.com/gmwestrup/shelf-sweeper/releases/latest) and double-click it.

**With Python 3.10 or newer** ([python.org](https://www.python.org/downloads/)):

1. Double-click `install-requirements.bat` once. It installs `mutagen`, which reads audio tags and running times. Optional, but recommended.
2. Double-click `shelf_sweeper.pyw`.

**Build your own exe:** double-click `build_exe.bat`. The result is `dist\ShelfSweeper.exe`.

## Use it

1. Choose **Audiobooks** or **Ebooks** and add the messy folders.
2. Choose an empty destination folder.
3. Press **Scan**. Nothing is written yet. Check the preview, double-click a row to fix it.
4. Press **Copy**. Your originals are only read.

Step-by-step help, every option, and the full history of fixes: [`USER_GUIDE.txt`](USER_GUIDE.txt).
