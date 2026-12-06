#!/usr/bin/env python3
"""Replace the Results prose in the manuscript docx with the reconciled rewrite.

Positional replacement: the live doc and the rewrite draft have the same number of
Results prose paragraphs (29), one per slot (section intro, each subsection body).
Each live prose paragraph is overwritten in place with the corresponding rewrite
paragraph, so headings, captions, tables, drawings, and the References/Notes blocks
are left untouched. The five renamed R3 headings are updated in place.

Usage: python3 scripts/install_results_prose.py LIVE.docx OUT.docx

Conventions (project memory §7): write into runs[0] and drop the rest of the runs
for a fused heading; for long single-run body paragraphs, edit via the underlying
w:t element (setting run.text can silently no-op). Never touch tables or drawings.
"""
import sys
import os
import re
from docx import Document
from docx.oxml.ns import qn

from generate_references import curly_quotes

# Resolve the draft relative to this script's repo root, so the script runs from anywhere.
DRAFT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "docs/manuscript/reorg/rewrite/_assembled_results.md")

# Live Results region spans these paragraph indices (H1 "Results" .. before H1 "DISCUSSION")
RESULTS_START_H1 = 46
DISCUSSION_H1 = 140

# R3 heading renames: old -> new
HEADING_RENAMES = {
    "Political Ideology: Differentiation and Asymmetry (H2, H3)": "Ideology (H2, H3)",
    "Cultural Capital: The Dual Mechanism and Its Limits (H4, H6)": "Cultural Capital (H4, H6)",
    "Behavioral Dining Practices and Active Cultural Consumption (H7)":
        "Dining Practices and Cultural Consumption (H7)",
    "Bourdieu Taste Dispositions and the Authenticity Continuum (H8)": "Taste Dispositions (H8)",
    "Cosmopolitan Capital and Bridging Social Networks (H5)": "Cosmopolitan Capital (H5)",
}


def load_rewrite_prose(path):
    """Return the rewrite's prose paragraphs, in order (skip headings/blanks)."""
    out = []
    for line in open(path, encoding="utf-8").read().split("\n"):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        # normalize quotes to curly typography (house rule) on load
        out.append(curly_quotes(s))
    return out


def is_caption(t):
    return t.startswith(("Table ", "Figure ", "Panel ", "Note."))


def has_image(p):
    return len(p._p.findall(
        './/{http://schemas.openxmlformats.org/drawingml/2006/main}blip')) > 0


def live_prose_indices(paras):
    idx = []
    for i in range(RESULTS_START_H1, DISCUSSION_H1):
        p = paras[i]
        t = p.text.strip()
        if not t or p.style.name != "normal":
            continue
        if has_image(p) or is_caption(t):
            continue
        idx.append(i)
    return idx


def set_paragraph_text(p, text):
    """Replace a paragraph's text in place, preserving the first run's formatting.

    Removes every existing run, then writes the new text into the first run's
    w:t element (must be added back, since qn('w:t') may not exist on an empty run).
    """
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    first = runs[0]
    # drop all runs after the first
    for r in runs[1:]:
        r._element.getparent().remove(r._element)
    # clear the first run's existing w:t children
    for t in first._element.findall(qn("w:t")):
        first._element.remove(t)
    t = first._element.makeelement(qn("w:t"), {})
    t.set(qn("xml:space"), "preserve")
    t.text = text
    first._element.append(t)


def rename_heading(p, new_text):
    """Rewrite a fused heading paragraph, keeping the first run's style."""
    runs = p.runs
    if not runs:
        return
    first = runs[0]
    for r in runs[1:]:
        r._element.getparent().remove(r._element)
    for t in first._element.findall(qn("w:t")):
        first._element.remove(t)
    t = first._element.makeelement(qn("w:t"), {})
    t.set(qn("xml:space"), "preserve")
    t.text = new_text
    first._element.append(t)


def main(live_path, out_path):
    new_prose = load_rewrite_prose(DRAFT)
    d = Document(live_path)
    paras = d.paragraphs
    idx = live_prose_indices(paras)

    assert len(idx) == len(new_prose), (
        f"paragraph count mismatch: live={len(idx)} rewrite={len(new_prose)}")

    for slot, (pi, text) in enumerate(zip(idx, new_prose)):
        old = paras[pi].text.strip()
        set_paragraph_text(paras[pi], text)
        print(f"[{slot:2d}] ¶{pi}: {len(old.split()):3d}w -> {len(text.split()):3d}w  "
              f"{old[:38]!r} => {text[:38]!r}")

    # rename R3 headings in the Results region
    renamed = 0
    for p in paras[RESULTS_START_H1:DISCUSSION_H1]:
        if p.style.name.startswith("Heading") and p.text.strip() in HEADING_RENAMES:
            new = HEADING_RENAMES[p.text.strip()]
            rename_heading(p, new)
            renamed += 1
            print(f"    heading: {p.text.strip()[:50]!r} was renamed")
    assert renamed == len(HEADING_RENAMES), f"renamed {renamed} of {len(HEADING_RENAMES)} headings"

    d.save(out_path)
    print(f"\nsaved {out_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    main(sys.argv[1], sys.argv[2])
