#!/usr/bin/env python3
"""Install the three figure-coverage passages into the live docx.

    python3 scripts/install_figure_coverage.py LIVE.docx OUT.docx

1. R3 "Sociodemographic Characteristics": replaces the paragraph wholesale. Drops the
   nonexistent "Native American" ethnoracial coefficient (user decision 2026-12-05) and
   adds the nonbinary gender row with its unreliability stated inline.
2. R4 "Cultural Capital (H4, H6)": appends one sentence on household income at the two
   poles. The middle-region cell (+1.36 percent, reliable) is deliberately not named
   (user decision 2026-12-05).
3. R6 "Which Cuisines Command Consensus": replaces the paragraph wholesale. Names the
   three spanning cuisines, gives the two "close behind" values, and relabels the
   contested group as "developed and subaltern alike" (user decision 2026-12-05).

All three anchors are opening words and are unchanged, so SLOT_ANCHORS needs no edit.
Located by text; no paragraph index is used for a decision.
"""
import re
import sys
from pathlib import Path

import docx

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs/manuscript/reorg/rewrite/figure_coverage_sentences.md"

P1_ANCHOR = "Respondents\u2019 sociodemographic characteristics relate"
P2_ANCHOR = "People with more formal education are about 36 percent"
P3_ANCHOR = "The cuisines that command the most agreement"

P2_APPEND = (
    " People in higher-income households are about eight percent more likely to rate a cuisine "
    "as a chef-developed dish and about four percent less likely to rate it a traditional one."
)


def curly(t):
    t = t.replace("'", "\u2019")
    t = t.replace('"', '\u201d')
    return t


def norm(t):
    return " ".join(t.split())


def load_passages():
    """Pull the three quoted blockquotes in file order, attaching continuation lines."""
    text = SRC.read_text(encoding="utf-8")
    blocks, cur = [], []
    for line in text.split("\n"):
        if line.startswith(">"):
            cur.append(line[1:].strip())
        elif cur:
            blocks.append(norm(" ".join(cur)))
            cur = []
    if cur:
        blocks.append(norm(" ".join(cur)))
    if len(blocks) != 3:
        raise SystemExit(f"expected 3 blockquotes in {SRC.name}, found {len(blocks)}")
    return blocks


def set_text(p, text):
    """Write into the first run's text, drop the rest, preserve run properties."""
    text = curly(text)
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    for w in list(runs[0]._element):
        if w.tag.endswith('}t'):
            runs[0]._element.remove(w)
    t = runs[0]._element.makeelement(
        '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t',
        {'{http://www.w3.org/XML/1998/namespace}space': 'preserve'})
    t.text = text
    runs[0]._element.append(t)
    for r in runs[1:]:
        r._element.getparent().remove(r._element)


def find(ps, stub):
    """Apostrophe-agnostic prefix match: Google re-serializes straight to curly."""
    want = stub.replace("'", "\u2019")
    hits = [p for p in ps if p.text.strip().replace("'", "\u2019").startswith(want)]
    if len(hits) != 1:
        raise SystemExit(f"anchor {stub!r}: {len(hits)} hits (need exactly 1)")
    return hits[0]


def main(src, out):
    p1, p2, p3 = load_passages()
    if not p2.startswith("People in higher-income households"):
        raise SystemExit("passage 2 did not parse as expected")

    d = docx.Document(src)
    ps = d.paragraphs

    t1 = find(ps, P1_ANCHOR)
    t2 = find(ps, P2_ANCHOR)
    t3 = find(ps, P3_ANCHOR)

    set_text(t1, p1)
    set_text(t2, norm(t2.text) + P2_APPEND)
    set_text(t3, p3)

    d.save(out)
    print("replaced 2 paragraphs, appended 1 sentence")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
