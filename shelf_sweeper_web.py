#!/usr/bin/env python3
"""
Shelf Sweeper - web version (for Docker / a NAS).

Same engine as the desktop app (shelf_sweeper.pyw), driven from a browser:
pick folders under SOURCE_ROOT, scan, review and fix the preview, then copy
(or move) into DEST_ROOT as Author / Series / Title.

Environment:
  PORT           web port (default 8066)
  SOURCE_ROOT    where the messy library is mounted (default /library)
  DEST_ROOT      where the clean library goes (default /clean)
  CONFIG_DIR     settings are kept here (default /config)
  APP_PASSWORD   optional: ask for this password (user name: anything)
"""

import base64
import hmac
import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile
import threading
import time
from collections import deque

from flask import Flask, Response, abort, jsonify, request, send_file, send_from_directory

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_engine():
    path = os.environ.get("SHELF_SWEEPER_ENGINE") or os.path.join(HERE, "shelf_sweeper.pyw")
    loader = importlib.machinery.SourceFileLoader("shelf_sweeper", path)
    spec = importlib.util.spec_from_loader("shelf_sweeper", loader)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["shelf_sweeper"] = mod
    loader.exec_module(mod)
    return mod


ss = _load_engine()

PORT = int(os.environ.get("PORT", "8066"))
SOURCE_ROOT = os.path.realpath(os.environ.get("SOURCE_ROOT", "/library"))
DEST_ROOT = os.path.realpath(os.environ.get("DEST_ROOT", "/clean"))
CONFIG_DIR = os.environ.get("CONFIG_DIR", "/config")
APP_PASSWORD = os.environ.get("APP_PASSWORD", "")

DEFAULT_OPTS = {
    "write_epub_meta": True, "write_audio_opf": True, "rename_tracks": True, "skip_duplicates": True,
    "seq_word": "", "folder_style": "title", "check_runtime": True, "folder_year": True,
    "author_folder": "main", "transfer": "copy", "ebook_layout": "folder", "hold_back": True,
    "check_library": True, "dup_action": "move", "best_format_only": False, "skip_non_book": True,
    "include_comics": False, "read_tags": True, "audible_lookup": False, "audible_region": "US",
}

app = Flask(__name__, static_folder=os.path.join(HERE, "web"), static_url_path="/static")

# ----------------------------------------------------------------------------
# one job at a time (single user tool)
# ----------------------------------------------------------------------------

STATE = {
    "items": [], "busy": False, "phase": "idle", "progress": [0, 0], "cancel": threading.Event(),
    "sources": [], "dest": "", "mode": "audio", "opts": dict(DEFAULT_OPTS), "error": "", "report": "",
    "version": 0,               # bumps whenever the item list changes
}
LOG = deque(maxlen=4000)
LOG_SEQ = [0]
LOCK = threading.Lock()


def log(msg):
    with LOCK:
        LOG_SEQ[0] += 1
        LOG.append((LOG_SEQ[0], time.strftime("%H:%M:%S"), str(msg)))


def progress(a, b):
    STATE["progress"] = [int(a or 0), int(b or 0)]


def settings_path():
    return os.path.join(CONFIG_DIR, "settings.json")


def load_settings():
    try:
        with open(settings_path(), encoding="utf-8") as fh:
            data = json.load(fh)
        STATE["opts"].update({k: v for k, v in data.get("opts", {}).items() if k in DEFAULT_OPTS})
        STATE["mode"] = data.get("mode", STATE["mode"])
        STATE["sources"] = data.get("sources", [])
        STATE["dest"] = data.get("dest", "")
    except Exception:
        pass


def save_settings():
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(settings_path(), "w", encoding="utf-8") as fh:
            json.dump({"opts": STATE["opts"], "mode": STATE["mode"], "sources": STATE["sources"],
                       "dest": STATE["dest"]}, fh, indent=1)
    except Exception:
        pass


# ----------------------------------------------------------------------------
# paths: everything stays inside the two mounted roots
# ----------------------------------------------------------------------------

def resolve(root, rel):
    rel = (rel or "").replace("\\", "/").lstrip("/")
    full = os.path.realpath(os.path.join(root, rel))
    if full != root and not full.startswith(root + os.sep):
        abort(400, "That folder is outside the mounted library")
    return full


def rel_of(root, full):
    r = os.path.relpath(full, root)
    return "" if r == "." else r.replace(os.sep, "/")


def shown(path):
    """Paths as the user thinks of them: /library/..., /clean/..."""
    p = ss.disp(path or "")
    for root, label in ((SOURCE_ROOT, "library"), (DEST_ROOT, "clean")):
        if p == root or p.startswith(root + os.sep):
            return "/" + label + p[len(root):]
    return p


# ----------------------------------------------------------------------------
# optional password
# ----------------------------------------------------------------------------

@app.before_request
def check_password():
    if not APP_PASSWORD or request.path == "/healthz":
        return None
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Basic "):
        try:
            _, pw = base64.b64decode(auth[6:]).decode("utf-8", "replace").split(":", 1)
            if hmac.compare_digest(pw, APP_PASSWORD):
                return None
        except Exception:
            pass
    return Response("Password required", 401, {"WWW-Authenticate": 'Basic realm="Shelf Sweeper"'})


# ----------------------------------------------------------------------------
# items <-> JSON
# ----------------------------------------------------------------------------

def item_json(i, it):
    return {
        "id": i, "kind": it.kind, "include": bool(it.include), "status": it.status or "",
        "authors": list(it.authors), "author": it.author, "series": it.series or "",
        "index": ss.fmt_index(it.index), "title": it.title or "", "narrator": it.narrator or "",
        "year": it.year or "", "files": len(it.sources), "dest": it.dest or "",
        "flags": list(it.flags), "source": shown(it.sources[0]) if it.sources else "",
    }


def counts():
    its = STATE["items"]
    return {
        "total": len(its),
        "include": sum(1 for it in its if it.include),
        "flagged": sum(1 for it in its if it.flags),
        "held": sum(1 for it in its if it.status.startswith("held")),
        "cant": sum(1 for it in its if it.status == "can't sort"),
        "dup": sum(1 for it in its if it.status in ("duplicate", "other format")),
        "done": sum(1 for it in its if it.status.startswith(("copied", "moved", "exists"))),
    }


def bump():
    STATE["version"] += 1


# ----------------------------------------------------------------------------
# background jobs
# ----------------------------------------------------------------------------

def run_job(phase, fn):
    if STATE["busy"]:
        abort(409, "Already working - wait for it to finish or press Stop")
    STATE.update(busy=True, phase=phase, error="", progress=[0, 0])
    STATE["cancel"] = threading.Event()

    def worker():
        try:
            fn()
        except Exception as e:  # pragma: no cover - shown to the user
            STATE["error"] = str(e)
            log(f"ERROR: {e}")
        finally:
            bump()
            STATE.update(busy=False, phase="idle")
    threading.Thread(target=worker, daemon=True).start()


@app.post("/api/scan")
def api_scan():
    body = request.get_json(force=True) or {}
    rels = [s for s in body.get("sources", []) if isinstance(s, str)]
    if not rels:
        abort(400, "Pick at least one folder to scan")
    srcs = [resolve(SOURCE_ROOT, r) for r in rels]
    dest = resolve(DEST_ROOT, body.get("dest", ""))
    mode = "ebook" if body.get("mode") == "ebook" else "audio"
    opts = dict(DEFAULT_OPTS)
    opts.update({k: v for k, v in (body.get("opts") or {}).items() if k in DEFAULT_OPTS})
    STATE.update(sources=rels, dest=rel_of(DEST_ROOT, dest), mode=mode, opts=opts, report="")
    save_settings()

    def job():
        log(f"Scanning {len(srcs)} folder(s) for {'ebooks' if mode == 'ebook' else 'audiobooks'}...")
        t0 = time.time()
        items = ss.scan(srcs, mode, dest, opts, log=log, progress=progress, cancel=STATE["cancel"])
        STATE["items"] = items
        c = counts()
        log(f"Scan done in {time.time() - t0:.0f}s: {c['total']} books, {c['include']} to copy, "
            f"{c['held']} held, {c['cant']} can't sort, {c['dup']} duplicates")
    run_job("scan", job)
    return jsonify(ok=True)


@app.post("/api/execute")
def api_execute():
    if not STATE["items"]:
        abort(400, "Scan first")
    body = request.get_json(silent=True) or {}
    opts = dict(STATE["opts"])
    if body.get("transfer") in ("copy", "move"):
        opts["transfer"] = body["transfer"]
    dest = resolve(DEST_ROOT, STATE["dest"])

    def job():
        word = "Moving" if opts["transfer"] == "move" else "Copying"
        log(f"{word} {counts()['include']} book(s) to {shown(dest)} ...")
        try:
            report = ss.execute(STATE["items"], dest, opts, log=log, progress=progress, cancel=STATE["cancel"],
                                sources=[resolve(SOURCE_ROOT, r) for r in STATE["sources"]])
        except ss.DriveLost as e:
            log(str(e))
            raise
        STATE["report"] = report or ""
        log(f"Finished. Report: {shown(report)}" if report else "Finished.")
    run_job("copy", job)
    return jsonify(ok=True)


@app.post("/api/cancel")
def api_cancel():
    STATE["cancel"].set()
    log("Stopping...")
    return jsonify(ok=True)


@app.get("/api/status")
def api_status():
    since = int(request.args.get("since", 0))
    with LOCK:
        lines = [{"n": n, "t": t, "msg": m} for n, t, m in LOG if n > since]
    return jsonify(busy=STATE["busy"], phase=STATE["phase"], progress=STATE["progress"], error=STATE["error"],
                   version=STATE["version"], counts=counts(), log=lines, report=shown(STATE["report"]))


@app.get("/api/items")
def api_items():
    return jsonify(version=STATE["version"], items=[item_json(i, it) for i, it in enumerate(STATE["items"])])


def _item(i):
    try:
        return STATE["items"][int(i)]
    except (ValueError, IndexError):
        abort(404, "No such book")


@app.post("/api/items/<int:i>")
def api_edit(i):
    if STATE["busy"]:
        abort(409, "Wait until the current job is done")
    it = _item(i)
    b = request.get_json(force=True) or {}
    if "authors" in b:
        it.authors = [ss.normalize_author(x) for x in str(b["authors"]).split(";") if x.strip()]
    if b.get("standalone"):
        it.series, it.index = "", None
    else:
        if "series" in b:
            it.series = str(b["series"]).strip()
        if "index" in b:
            it.index = ss.to_float(str(b["index"]).strip() or None)
    if str(b.get("title", "")).strip():
        it.title = str(b["title"]).strip()
    if "narrator" in b and it.kind == "audio":
        it.narrator = str(b["narrator"]).strip()
    it.flags = [f for f in it.flags if f.startswith(("Missing", "Runtime", "Duplicate"))]
    if it.status in ("held for review", "can't sort"):
        it.status, it.include = "", True
    it.flags.append("Edited")
    ss.compute_dest(it, STATE["opts"])
    bump()
    return jsonify(item_json(i, it))


@app.post("/api/items/include")
def api_include():
    if STATE["busy"]:
        abort(409, "Wait until the current job is done")
    b = request.get_json(force=True) or {}
    on = bool(b.get("include"))
    for i in b.get("ids", []):
        it = _item(i)
        it.include = on
        if on and it.status in ("held for review", "can't sort", "duplicate", "other format", "already in library"):
            it.status = ""
        if on:
            ss.compute_dest(it, STATE["opts"])
    bump()
    return jsonify(ok=True, counts=counts())


@app.get("/api/report.csv")
def api_report():
    if not STATE["items"]:
        abort(404, "Nothing scanned yet")
    tmp = tempfile.mkdtemp()
    path = ss.write_report(STATE["items"], tmp)
    return send_file(path, as_attachment=True, download_name="shelf_sweeper_preview.csv", mimetype="text/csv")


# ----------------------------------------------------------------------------
# folders, config, page
# ----------------------------------------------------------------------------

@app.get("/api/browse")
def api_browse():
    root = DEST_ROOT if request.args.get("root") == "dest" else SOURCE_ROOT
    here = resolve(root, request.args.get("path", ""))
    if not os.path.isdir(here):
        abort(404, "Folder not found")
    dirs, n_files = [], 0
    try:
        with os.scandir(here) as it:
            for e in it:
                if e.is_dir(follow_symlinks=True):
                    if not ss.skip_dir_name(e.name):
                        dirs.append(e.name)
                else:
                    n_files += 1
    except PermissionError:
        abort(403, "No permission to read that folder")
    dirs.sort(key=ss.natural_key)
    return jsonify(path=rel_of(root, here), dirs=dirs, files=n_files,
                   label="/" + ("clean" if root == DEST_ROOT else "library") + ("/" + rel_of(root, here) if rel_of(root, here) else ""))


@app.post("/api/settings")
def api_settings():
    b = request.get_json(force=True) or {}
    STATE["opts"].update({k: v for k, v in (b.get("opts") or {}).items() if k in DEFAULT_OPTS})
    if b.get("mode") in ("audio", "ebook"):
        STATE["mode"] = b["mode"]
    save_settings()
    return jsonify(ok=True)


@app.get("/api/config")
def api_config():
    return jsonify(name=ss.APP_NAME, version=ss.APP_VERSION, source_root=SOURCE_ROOT, dest_root=DEST_ROOT,
                   opts=STATE["opts"], mode=STATE["mode"], sources=STATE["sources"], dest=STATE["dest"],
                   regions=list(ss.AUDIBLE_HOSTS), mutagen=ss.MutagenFile is not None,
                   source_ok=os.path.isdir(SOURCE_ROOT), dest_ok=os.path.isdir(DEST_ROOT) and os.access(DEST_ROOT, os.W_OK))


@app.get("/healthz")
def healthz():
    return "ok"


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/favicon.ico")
def favicon():
    return send_from_directory(os.path.join(HERE, "assets"), "icon.ico")


@app.get("/assets/<path:name>")
def assets(name):
    return send_from_directory(os.path.join(HERE, "assets"), name)


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(409)
def err(e):
    return jsonify(error=getattr(e, "description", str(e))), e.code


def main():
    load_settings()
    log(f"{ss.APP_NAME} {ss.APP_VERSION} (web) - library {SOURCE_ROOT}, clean output {DEST_ROOT}")
    if not os.path.isdir(SOURCE_ROOT):
        log(f"WARNING: {SOURCE_ROOT} is not mounted")
    if not os.path.isdir(DEST_ROOT):
        log(f"WARNING: {DEST_ROOT} is not mounted")
    try:
        from waitress import serve
        serve(app, host="0.0.0.0", port=PORT, threads=8, ident=None)
    except ImportError:
        app.run(host="0.0.0.0", port=PORT, threaded=True)


if __name__ == "__main__":
    main()
