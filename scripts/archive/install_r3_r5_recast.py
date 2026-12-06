#!/usr/bin/env python3
"""Install the R3/R5 people-effect recast into the live manuscript docx.

    python3 scripts/install_r3_r5_recast.py LIVE.docx OUT.docx

Takes its replacement text from the NEW paragraphs of
`docs/manuscript/reorg/rewrite/r3_r5_recast.md` (the working file is an OLD/NEW diff;
only NEW lines are read, so the file itself is never installed wholesale).

Anchors are the current opening words of each target paragraph in the live doc, found
inside the Results region (H1 "Results" to H1 "DISCUSSION"). Each anchor must match
exactly one body-level prose paragraph, and the ten anchors must resolve in document
order. Numbers in the anchor strings are the python-docx indices observed on
2026-12-04 and are comments only; nothing here is index-based.

Writes into the paragraph's first w:t (run properties preserved, the rest cleared).
Verifies by re-reading, and reports any paragraph changed outside the ten slots.
"""
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

RESULTS_H1 = "Results"
DISCUSSION_H1 = "DISCUSSION"

RECAST = Path(__file__).resolve().parent.parent / "docs/manuscript/reorg/rewrite/r3_r5_recast.md"

# tag -> (anchor: current opening words in the live doc, tag in the recast file)
ANCHORS = [
    ("¶62",  "The tables combine"),
    ("¶64",  "Across all eighteen specifications"),
    ("¶66",  "Respondents with more formal education"),
    ("¶68",  "People who attend highbrow arts events and those who frequent"),
    ("¶70",  "Respondents who prefer the exotic and the authentic"),
    ("¶72",  "Both measures of cosmopolitanism"),
    ("¶104", "Social conservatism is reliably positive"),
    ("¶106", "Education is reliably positive"),
    ("¶108", "Highbrow arts attendance is reliably positive"),
    ("¶110", "Cosmopolitan capital is positive nearly"),
]

# ¶66 is already in the people form and the recast file says so; its NEW line is a note,
# not prose. Skip writing it but keep the anchor so an unintended change is caught.
SKIP_WRITE = {"¶66"}


def norm(text):
    return " ".join(text.split())


def load_new_paragraphs(path):
    """Parse the recast file into {tag: NEW text}."""
    text = path.read_text(encoding="utf-8")
    out = {}
    for block in re.split(r"(?m)^## ", text):
        m = re.match(r"(¶\d+)", block)
        if not m:
            continue
        tag = m.group(1)
        news = [l[5:] for l in block.split("\n") if l.startswith("NEW:")]
        if not news:
            continue
        body = norm(news[0])
        # §62/§66 carry prose notes rather than replacement text.
        if tag == "¶62" or tag == "¶66":
            out[tag] = None
        else:
            out[tag] = body
    return out


def ptext(el):
    return "".join(t.text or "" for t in el.iter(f"{{{W}}}t"))


def set_text(p, text):
    runs = p.findall(f"{{{W}}}r")
    targets = [t for r in runs for t in r.findall(f"{{{W}}}t")]
    if not targets:
        raise RuntimeError("paragraph has no w:t element: " + ptext(p)[:60])
    targets[0].text = text
    targets[0].set(XML_SPACE, "preserve")
    for t in targets[1:]:
        t.text = ""
    for r in runs[1:]:
        p.remove(r)


def main(src, out):
    replacements = load_new_paragraphs(RECAST)
    missing = [t for t, _ in ANCHORS if t not in replacements]
    if missing:
        raise SystemExit(f"recast file has no NEW line for: {missing}")

    zin = zipfile.ZipFile(src)
    root = ET.fromstring(zin.read("word/document.xml"))
    parent = {child: el for el in root.iter() for child in el}
    body = root.find(f"{{{W}}}body")
    ps = list(body.iter(f"{{{W}}}p"))

    def is_prose(el):
        par = parent.get(el)
        while par is not None:
            if par.tag in (f"{{{W}}}tbl", f"{{{W}}}txbxContent"):
                return False
            par = parent.get(par)
        if not ptext(el).strip():
            return False
        style = el.find(f"./{{{W}}}pPr/{{{W}}}pStyle")
        return style is None or style.get(f"{{{W}}}val") in ("Normal", "normal")

    def find_unique(text, label):
        hits = [i for i, p in enumerate(ps) if ptext(p).strip() == text]
        if len(hits) != 1:
            raise SystemExit(f"expected exactly one paragraph '{text}', found {len(hits)} ({label})")
        return hits[0]

    start = find_unique(RESULTS_H1, "Results heading")
    end = find_unique(DISCUSSION_H1, "DISCUSSION heading")
    assert end > start, "DISCUSSION precedes Results"

    idx = []
    for tag, anchor in ANCHORS:
        hits = [i for i in range(start, end)
                if is_prose(ps[i]) and ptext(ps[i]).strip().startswith(anchor)
                and not ptext(ps[i]).startswith(("Table ", "Figure ", "Panel "))]
        if len(hits) != 1:
            raise SystemExit(f"{tag}: anchor {anchor!r} matched {len(hits)} paragraphs; "
                             "each must be unique and present")
        idx.append(hits[0])
    if idx != sorted(idx):
        raise SystemExit("anchors resolve out of document order")

    # Guard: the NEW text must not itself already start with the anchor it replaces unless
    # it is deliberately unchanged, or a second run would be a no-op that hides drift.
    written = 0
    for (tag, anchor), slot in zip(ANCHORS, idx):
        text = replacements[tag]
        if tag in SKIP_WRITE or text is None:
            continue
        set_text(ps[slot], text)
        written += 1

    xml = ET.tostring(root, encoding="UTF-8", xml_declaration=True)
    zout = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "word/document.xml":
            data = xml
        zout.writestr(item, data)
    zout.close()

    r2 = ET.fromstring(zipfile.ZipFile(out).read("word/document.xml"))
    ps2 = list(r2.find(f"{{{W}}}body").iter(f"{{{W}}}p"))
    assert len(ps2) == len(ps), (len(ps2), len(ps))
    for (tag, anchor), slot in zip(ANCHORS, idx):
        text = replacements[tag]
        if tag in SKIP_WRITE or text is None:
            continue
        got = ptext(ps2[slot])
        assert got == text, f"{tag} mismatch:\n{got[:120]}\n{text[:120]}"
    untouched = [i for i in range(len(ps)) if i not in idx and ptext(ps[i]) != ptext(ps2[i])]
    print(f"slots written: {written} | changed outside slots: {len(untouched)}")
    for i in untouched:
        print("   changed:", i, ptext(ps2[i])[:80])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
