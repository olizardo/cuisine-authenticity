#!/usr/bin/env python3
"""Refresh the figure images embedded in a manuscript docx from Plots/.

    python3 scripts/refresh_figures.py LIVE.docx OUT.docx

Every Results figure is shown by its caption line ("Figure N. ..."). This script
walks the body, finds the image paragraph that sits immediately above each caption,
and replaces that image's bytes with the current file in Plots/, recomputing the
display size from the PNG at the caption's existing width. Media that no caption
points at is left alone; drawings, captions, tables, and text are untouched.

Mapping is by caption number, so it survives figure renumbering only if the caption
text is already correct -- run it after any renumbering.
"""
import io
import json
import re
import sys
import zipfile

from docx import Document
from docx.oxml.ns import qn
from PIL import Image

# Single source of truth: docs/manuscript/reorg/figure_registry.json.
# (Before 2026-12-05 this was a hardcoded dict that mapped Figure 4 to the
# Figure 5 PNG and omitted r4_region_forest.png entirely — the registry read
# replaced it so the map cannot drift from the figure index again.)
def _load_plots():
    with open("docs/manuscript/reorg/figure_registry.json") as f:
        reg = json.load(f)
    return {fig["num"]: f"Plots/{fig['file']}" for fig in reg}


PLOTS = _load_plots()

CAPTION = re.compile(r"^Figure\s+(\d+[a-e]?)\.")


def caption_key(raw):
    return int(raw) if raw.isdigit() else raw


def main(src, out):
    doc = Document(src)
    paras = doc.paragraphs
    replaced = []
    for i, p in enumerate(paras):
        m = CAPTION.match(p.text.strip())
        if not m:
            continue
        key = caption_key(m.group(1))
        if key not in PLOTS:
            continue
        img_p = paras[i - 1]
        blip = img_p._p.find(".//" + qn("a:blip"))
        if blip is None:
            print(f"  Figure {key}: no image paragraph above the caption, skipped")
            continue
        rid = blip.get(qn("r:embed"))
        part = doc.part.related_parts[rid]
        # Replace the image part's bytes in place, keeping its filename and rId.
        image = Image.open(PLOTS[key])
        with open(PLOTS[key], "rb") as fh:
            part._blob = fh.read()
        # Resize the drawing to the caption's current width at the new aspect ratio.
        extent = img_p._p.find(".//" + qn("wp:extent"))
        cx = int(extent.get("cx"))
        cy = int(cx * image.height / image.width)
        extent.set("cy", str(cy))
        for ext in img_p._p.iter(qn("a:ext")):
            ext.set("cx", str(cx))
            ext.set("cy", str(cy))
        replaced.append((key, len(part._blob)))
    doc.save(out)
    print(f"replaced {len(replaced)} figure images")
    for key, size in replaced:
        print(f"  Figure {key}: {size // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
