"""sync.py — the manuscript pipeline orchestrator.

Commands (run from the repo root):

  python3 scripts/mspipeline/sync.py check [DOCX]
      Report structural drift (headings, figures, tables, retracted strings)
      against the registries. Edits nothing.

  python3 scripts/mspipeline/sync.py build IN.docx OUT.docx
      Download-free: apply the guarded steps to IN and write OUT.

  python3 scripts/mspipeline/sync.py download OUT.docx
      Fresh copy of the live Google doc via googledrive (Rscript).

  python3 scripts/mspipeline/sync.py upload CANDIDATE.docx [--fresh-title T]
      Timestamp check, then drive_upload. --fresh-title uploads to a NEW
      Google doc instead of overwriting the live one.

  python3 scripts/mspipeline/sync.py verify DOCX
      The verifier with registry-derived counts.

  python3 scripts/mspipeline/sync.py prose-check ORIGINAL CANDIDATE
      Lightweight-path assertion: the edit touched no numbers, tables, or
      figures. Exits nonzero if table cell text, image parts, or the multiset
      of numeric tokens in the body text differ; also prints the changed
      paragraphs (report-only) for a human to eyeball.

Timestamps: .sync_timestamp stores the modifiedTime of the last upload. At
upload time, if Drive's current modifiedTime is newer, abort — Omar edited on
Drive since our last upload and a drive_update would silently revert his work.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import docx

import docxkit as dk
import steps as st

ROOT = Path(__file__).resolve().parents[2]
DOC_ID_FILE = ROOT / "docs" / "manuscript" / "doc_id.txt"
DEFAULT_DOC_ID = "1qU0OoUbKx_jQ6t1BvkSJ2F2mdbqmJbhqfyRs3SNdrNY"
TIMESTAMP_FILE = ROOT / "docs" / "manuscript" / ".sync_timestamp"
REG_DIR = ROOT / "docs" / "manuscript" / "reorg"


def doc_id() -> str:
    """The manuscript-of-record's Drive ID. doc_id.txt is written when a fresh
    document replaces the live one; fall back to the original ID."""
    if DOC_ID_FILE.exists():
        return DOC_ID_FILE.read_text().strip()
    return DEFAULT_DOC_ID

PY = sys.executable
RSCRIPT = "Rscript"


# --------------------------------------------------------------------------
# check
# --------------------------------------------------------------------------

def figkey(s: str):
    m = dk._NUM_RE.match(s if s[-1].isdigit() else s + ".")
    return (int(m.group(1)), m.group(2)) if m else (999, "")


def check(path: str) -> int:
    d = docx.Document(path)
    problems = []

    # heading census vs registry
    heads, figs = _load_reg()
    counts = {}
    for p in d.paragraphs:
        name = p.style.name if p.style else ""
        if name.startswith("Heading"):
            counts[name] = counts.get(name, 0) + 1
    want = {1: 0, 2: 0, 3: 0}
    for lvl, _ in [(l, t) for l, t in heads]:
        want[lvl] += 1
    got = {"Heading 1": 0, "Heading 2": 0, "Heading 3": 0}
    for name, n in counts.items():
        if name in got:
            got[name] = n
    if (got["Heading 1"], got["Heading 2"], got["Heading 3"]) != (want[1], want[2], want[3]):
        problems.append(f"headings: got {got} want H1={want[1]} H2={want[2]} H3={want[3]}")

    # figure captions vs registry
    have = [f"{n}{pl}" for _, n, pl in sorted(dk.figure_captions(d), key=lambda x: (x[1], x[2]))]
    want_figs = [f["num"] for f in sorted(figs, key=lambda f: figkey(f["num"]))]
    if have != want_figs:
        problems.append(f"figure captions: got {have} want {want_figs}")

    # image count
    imgs = sum(1 for p in d.paragraphs if dk.has_image(p._element))
    if imgs != len(figs):
        problems.append(f"images: {imgs} present, {len(figs)} in registry")

    # retracted strings
    full = "\n".join(p.text for p in d.paragraphs)
    for needle in ("The difference is not as large as it looks",
                   "widens the spread of a rating",
                   "chief pole", "keeps its sign"):
        if needle in full:
            problems.append(f"retracted/stale string present: {needle!r}")

    # tables
    n_tables = len(d.tables)
    if n_tables not in (3, 4):  # 3 after Table 3 retires; 4 before
        problems.append(f"tables: {n_tables} (expected 3 or 4)")

    if problems:
        print("CHECK: drift detected")
        for p in problems:
            print("  -", p)
        return 1
    print("CHECK: clean — headings, figures, images, tables all match the registries")
    return 0


def _load_reg():
    return (json.load(open(REG_DIR / "heading_registry.json")),
            json.load(open(REG_DIR / "figure_registry.json")))


# --------------------------------------------------------------------------
# build
# --------------------------------------------------------------------------

def build(src: str, out: str) -> int:
    d = docx.Document(src)
    applied, skipped = st.build(d)
    d.save(out)
    print(f"build: applied {len(applied)} steps, skipped {len(skipped)} (already satisfied)")
    for name in applied:
        print("  applied:", name)
    for name in skipped:
        print("  skipped:", name)
    return 0


# --------------------------------------------------------------------------
# Drive operations via Rscript (googledrive lives in the user library)
# --------------------------------------------------------------------------

R_PRELUDE = """
.libPaths(c('/home/omarlizardo/R/x86_64-pc-linux-gnu-library/4.5', .libPaths()))
suppressPackageStartupMessages(library(googledrive))
source("~/.Rprofile")
drive_auth(email = "omarlizardo@gmail.com")
"""


def _r(expr: str) -> subprocess.CompletedProcess:
    return subprocess.run([RSCRIPT, "--no-save", "--no-restore", "-e",
                           R_PRELUDE + expr], capture_output=True, text=True)


def download(out: str) -> int:
    r = _r(f'drive_download(as_id("{doc_id()}"), path = "{out}", overwrite = TRUE); '
           f'cat("mtime:", as.character(drive_get(as_id("{doc_id()}"))$drive_resource[[1]]$modifiedTime), "\\n")')
    print(r.stdout.strip())
    if r.returncode != 0:
        print(r.stderr)
        return 1
    # stamp the timestamp to the downloaded mtime: the timestamp means "the point in
    # Drive history our local copy incorporates". A later upload is safe when it is
    # built on this copy; the guard still aborts if Drive moves past this point again.
    mtime = next((l.split("mtime: ", 1)[1] for l in r.stdout.splitlines()
                  if l.startswith("mtime: ")), None)
    if mtime:
        TIMESTAMP_FILE.write_text(mtime + "\n")
        print("timestamp updated:", mtime)
    return 0


def upload(candidate: str, fresh_title: str | None = None) -> int:
    # timestamp guard: refuse to clobber Drive edits newer than our last upload
    r = _r(f'cat(as.character(drive_get(as_id("{doc_id()}"))$drive_resource[[1]]$modifiedTime), "\\n")')
    drive_mtime = r.stdout.strip().splitlines()[-1] if r.returncode == 0 else None
    if r.returncode != 0:
        print("upload: could not read Drive modifiedTime:", r.stderr)
        return 1
    if TIMESTAMP_FILE.exists() and drive_mtime:
        last = TIMESTAMP_FILE.read_text().strip()
        if last and drive_mtime > last:
            print(f"ABORT: Drive was modified after our last upload.\n"
                  f"  last upload: {last}\n  Drive now:   {drive_mtime}\n"
                  f"  Download fresh and re-run build before uploading.")
            return 1
    if fresh_title:
        # a NEW document becomes the manuscript of record
        expr = (f'd <- drive_upload(media = "{candidate}", path = as_id("root"), '
                f'name = "{fresh_title}"); '
                f'cat("newid:", d$id, "\\n"); '
                f'cat("newmtime:", as.character(drive_get(d$id)$drive_resource[[1]]$modifiedTime), "\\n")')
    else:
        expr = f'drive_update(as_id("{doc_id()}"), media = "{candidate}");'
    r = _r(expr)
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode != 0:
        print(r.stderr)
        return 1
    if fresh_title:
        out = r.stdout.strip().splitlines()
        new_id = next((l.split(": ", 1)[1] for l in out if l.startswith("newid: ")), None)
        new_mtime = next((l.split(": ", 1)[1] for l in out if l.startswith("newmtime: ")), None)
        if not new_id:
            print("upload: could not read the new document id")
            return 1
        DOC_ID_FILE.write_text(new_id + "\n")
        print("doc_id.txt updated:", new_id)
        if new_mtime:
            TIMESTAMP_FILE.write_text(new_mtime + "\n")
            print("timestamp updated:", TIMESTAMP_FILE)
    else:
        r = _r(f'cat(as.character(drive_get(as_id("{doc_id()}"))$drive_resource[[1]]$modifiedTime), "\\n")')
        if r.returncode == 0:
            TIMESTAMP_FILE.write_text(r.stdout.strip().splitlines()[-1] + "\n")
            print("timestamp updated:", TIMESTAMP_FILE)
    return 0


def archive_rename(name: str) -> int:
    r = _r(f'drive_rename(as_id("{doc_id()}"), name = "{name}"); '
           f'cat("archived\\n")')
    print(r.stdout.strip() or r.stderr.strip())
    return r.returncode


# --------------------------------------------------------------------------
# verify (registry-derived counts; thin wrapper over the existing verifier)
# --------------------------------------------------------------------------

def verify(docx_path: str) -> int:
    heads, figs = _load_reg()
    want = {1: 0, 2: 0, 3: 0}
    for lvl, _ in heads:
        want[lvl] += 1
    n_tables = 3 if any(f["num"] == "8" and "forest" in f["file"] for f in figs) else 4
    r = subprocess.run([PY, "scripts/verify_manuscript.py", docx_path,
                        "--expect-headings", str(len(heads)),
                        "--expect-tables", str(n_tables)],
                       capture_output=True, text=True, cwd=ROOT)
    print(r.stdout, r.stderr)
    return r.returncode


# --------------------------------------------------------------------------
# prose-check (lightweight path)
# --------------------------------------------------------------------------

_NUM_TOKEN = re.compile(r"\d+(?:\.\d+)?")


def _text(d: docx.Document) -> str:
    return "\n".join(p.text for p in d.paragraphs)


def _table_texts(d: docx.Document):
    return ["\n".join(c.text for r in t.rows for c in r.cells) for t in d.tables]


def prose_check(original: str, candidate: str) -> int:
    do, dc = docx.Document(original), docx.Document(candidate)
    problems = []

    # tables: count and full cell text
    to, tc = _table_texts(do), _table_texts(dc)
    if to != tc:
        problems.append("tables differ between ORIGINAL and CANDIDATE")

    # figures: image part references (byte-level content lives in the package)
    po = sorted(p.part.related_parts[r.embed].partname for p in do.paragraphs
                if dk.has_image(p._element)
                for r in p._element.findall(".//{http://schemas.openxmlformats.org/"
                                            "drawingml/2006/main}blip"))
    pc = sorted(p.part.related_parts[r.embed].partname for p in dc.paragraphs
                if dk.has_image(p._element)
                for r in p._element.findall(".//{http://schemas.openxmlformats.org/"
                                            "drawingml/2006/main}blip"))
    if po != pc:
        problems.append("figures (image parts) differ between ORIGINAL and CANDIDATE")

    # numbers: the multiset of numeric tokens must be identical, so no estimate,
    # count, or percentage moved. This is the gate that says "prose-only".
    no, nc = sorted(_NUM_TOKEN.findall(_text(do))), sorted(_NUM_TOKEN.findall(_text(dc)))
    if no != nc:
        gone = [x for x in no if no.count(x) > nc.count(x)]
        added = [x for x in nc if nc.count(x) > no.count(x)]
        problems.append(f"numeric tokens changed: removed {gone[:10]}, added {added[:10]}")

    if problems:
        print("PROSE-CHECK: FAIL — this is not a prose-only edit")
        for p in problems:
            print("  -", p)
        return 1

    # report-only: which paragraphs changed, for the human to judge
    changed = [(i, b.text[:60], c.text[:60])
               for i, (b, c) in enumerate(zip(do.paragraphs, dc.paragraphs))
               if b.text != c.text]
    print(f"PROSE-CHECK: PASS — tables, figures, and all numeric tokens unchanged")
    print(f"  changed paragraphs: {len(changed)}")
    for i, b, c in changed[:15]:
        print(f"  [{i}] {b!r} -> {c!r}")
    if len(changed) > 15:
        print(f"  ... and {len(changed) - 15} more")
    return 0


# --------------------------------------------------------------------------

def main(argv):
    if not argv:
        print(__doc__)
        return 2
    cmd, *rest = argv
    if cmd == "check":
        return check(rest[0] if rest else "docs/manuscript/manuscript.docx")
    if cmd == "build":
        return build(rest[0], rest[1])
    if cmd == "download":
        return download(rest[0])
    if cmd == "upload":
        title = None
        if "--fresh-title" in rest:
            i = rest.index("--fresh-title")
            title = rest[i + 1]
            rest = rest[:i] + rest[i + 2:]
        return upload(rest[0], title)
    if cmd == "archive-rename":
        return archive_rename(rest[0])
    if cmd == "verify":
        return verify(rest[0])
    if cmd == "prose-check":
        if len(rest) != 2:
            print("usage: sync.py prose-check ORIGINAL CANDIDATE")
            return 2
        return prose_check(rest[0], rest[1])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
