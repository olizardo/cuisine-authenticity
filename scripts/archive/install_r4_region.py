#!/usr/bin/env python3
"""Install the R4 region-relative prose and forest figure into the live docx.

    python3 scripts/install_r4_region.py LIVE.docx OUT.docx

Order of operations:

1. Rename the five R4 H3 headings (drop "across the Category Contrasts").
2. Replace the seven R4 prose paragraphs (method, reliability, five domain paragraphs)
   with the text in `docs/manuscript/reorg/rewrite/r4_region_prose.md`.
3. Delete the five midpoint figure/caption pairs (10 paragraphs).
4. Insert `Plots/r4_region_forest.png` after the last R4 domain paragraph, centred at
   6.00 inches, with a bold caption below it.
5. Renumber every figure caption and in-text pointer via sentinels:
   6a-6e -> 5a-5e, 7 -> 6, 8 -> 7, 9 -> 8. Figures 5a-5e are gone by this point, so the
   sentinel pass is belt-and-braces rather than strictly required.

Everything is located by text; no paragraph index is used for a decision. Runs the
document through python-docx, which owns the image relationship plumbing.
"""
import re
import sys
import copy
from pathlib import Path

import docx
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = Path(__file__).resolve().parent.parent
PROSE = ROOT / "docs/manuscript/reorg/rewrite/r4_region_prose.md"
FIG = ROOT / "Plots/r4_region_forest.png"

H3_RENAMES = [
    ("Ideology across the Category Contrasts (H2, H3)", "Ideology (H2, H3)"),
    ("Cultural Capital across the Category Contrasts (H4, H6)", "Cultural Capital (H4, H6)"),
    ("Dining Practices across the Category Contrasts (H7)", "Dining Practices (H7)"),
    ("Taste Dispositions across the Category Contrasts (H8)", "Taste Dispositions (H8)"),
    ("Cosmopolitan Capital across the Category Contrasts (H5)", "Cosmopolitan Capital (H5)"),
]

# (anchor in the live doc, number of new paragraphs to write into it, starting index in
#  the prose list). The live doc has ONE method paragraph; the recast splits it into two,
#  so slot 0 receives paragraphs 0 and 1 and gains a following sibling paragraph.
PROSE_SLOTS = [
    ("Averages across the six boundaries", 2, 0),
    ("Social conservatism concentrates", 1, 2),
    ("Formal education traces", 1, 3),
    ("The two high-status practices", 1, 4),
    ("The exotic-authentic disposition", 1, 5),
    ("Network diversity runs", 1, 6),
]

RETIRED_CAPTIONS = [
    "Figure 5a. Ideology midpoint contrasts.",
    "Figure 5b. Cultural capital midpoint contrasts.",
    "Figure 5c. Dining practices midpoint contrasts.",
    "Figure 5d. Taste dispositions midpoint contrasts.",
    "Figure 5e. Cosmopolitan capital midpoint contrasts.",
]

CAPTION = ("Figure 5. How one standard deviation shifts ratings across the three regions. "
           "Reference respondent at covariate means with random effects at zero. Point = median "
           "of the per-specification medians; segment = their full min-to-max range, an "
           "across-specification range rather than a posterior interval. Ten relaxed "
           "specifications carry the ideology, cultural capital, and income measures, four carry "
           "the practices and dispositions.")

# The R5 opener names "midpoint contrasts", which no longer exist once 5a-5e are gone.
R5_FIX = (
    "The pooled ranges and midpoint contrasts both describe an average pull, and neither shows "
    "whether that pull holds in every tradition.",
    "The pooled ranges and the region-by-region changes both describe an average across traditions, "
    "and neither shows whether that average holds in each one.",
)

SENTINELS = [("Figure 6", "Figure \u00a7S6\u00a7"),
             ("Figure 7", "Figure \u00a7S7\u00a7"),
             ("Figure 8", "Figure \u00a7S8\u00a7"),
             ("Figure 9", "Figure \u00a7S9\u00a7")]
FINAL = [("\u00a7S6\u00a7", "5"), ("\u00a7S7\u00a7", "6"),
         ("\u00a7S8\u00a7", "7"), ("\u00a7S9\u00a7", "8")]


def norm(t):
    return " ".join(t.split())


def load_prose():
    """Return the body paragraphs in document order: everything that is not a heading
    line, joined per blank-line-separated block."""
    text = PROSE.read_text(encoding="utf-8")
    text = "\n".join(l for l in text.split("\n") if not l.startswith("#"))
    paras = [norm(b) for b in re.split(r"\n\s*\n", text) if b.strip()]
    return paras


def curly(text):
    """Straight apostrophes and quotes to typographic form."""
    text = text.replace("'", "\u2019")
    text = text.replace('"', '\u201d')
    return text


def set_text(p, text):
    """Write into the first run's text, drop the rest, preserve run properties."""
    text = curly(text)
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r._element.getparent().remove(r._element)


def main(src, out):
    prose = load_prose()
    total = sum(n for _, n, _ in PROSE_SLOTS)
    assert len(prose) == total, (len(prose), total)
    d = docx.Document(src)
    ps = d.paragraphs

    def find(text, exact=True):
        hits = [p for p in ps if (p.text.strip() == text if exact else p.text.strip().startswith(text))]
        if len(hits) != 1:
            raise SystemExit(f"{'exact' if exact else 'prefix'} match for {text!r}: {len(hits)}")
        return hits[0]

    for old, new in H3_RENAMES:
        set_text(find(old), new)

    for anchor, count, start in PROSE_SLOTS:
        target = find(anchor, exact=False)
        set_text(target, prose[start])
        if count > 1:
            # append the remaining paragraphs as siblings after the target
            prev = target._element
            for extra in prose[start + 1:start + count]:
                newel = copy.deepcopy(target._element)
                for child in list(newel):
                    if child.tag.endswith("}r"):
                        newel.remove(child)
                prev.addnext(newel)
                prev = newel
                ps = d.paragraphs
                newp = next(p for p in ps if p._element is newel)
                newp.add_run(extra)

    # --- remove the five midpoint figure + caption pairs --------------------
    removed = 0
    for cap in RETIRED_CAPTIONS:
        cel = find(cap)
        img = cel._element.getprevious()
        if img is None or not img.findall(
                './/{http://schemas.openxmlformats.org/drawingml/2006/main}blip'):
            raise SystemExit(f"no image directly before {cap!r}")
        parent = cel._element.getparent()
        parent.remove(img)
        parent.remove(cel._element)
        removed += 2
        ps = d.paragraphs

    # --- insert the forest after the last R4 domain paragraph ---------------
    anchor = find("People with more diverse friendship networks", exact=False)
    img_el = copy.deepcopy(anchor._element)
    cap_el = copy.deepcopy(anchor._element)
    for el in (img_el, cap_el):
        for child in list(el):
            if child.tag.endswith("}r"):
                el.remove(child)
    anchor._element.addnext(cap_el)
    anchor._element.addnext(img_el)

    ps = d.paragraphs
    i = next(k for k, p in enumerate(ps) if p._element is img_el)
    img_para, cap_para = ps[i], ps[i + 1]

    img_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    img_para.paragraph_format.first_line_indent = Inches(0)
    img_para.add_run().add_picture(str(FIG), width=Inches(6.00))

    cap_para.alignment = None
    cap_para.paragraph_format.first_line_indent = Inches(0)
    run = cap_para.add_run(curly(CAPTION))
    run.bold = True

    # --- R5 opener: drop the reference to the retired midpoint contrasts ----
    r5 = find(R5_FIX[0], exact=False)
    if not r5.text.strip().startswith(R5_FIX[0]):
        raise SystemExit("R5 opener did not start with the expected sentence")
    set_text(r5, R5_FIX[1] + " " + r5.text.strip()[len(R5_FIX[0]):].lstrip())

    # --- renumber -----------------------------------------------------------
    for a, b in SENTINELS + FINAL:
        for p in d.paragraphs:
            for r in p.runs:
                if a in r.text:
                    r.text = r.text.replace(a, b)

    # Final typographic pass: no straight quotes anywhere (Google re-serializes on save,
    # so this must run here rather than in a later formatting script).
    for p in d.paragraphs:
        for r in p.runs:
            if "'" in r.text or '"' in r.text:
                r.text = curly(r.text)

    d.save(out)
    print(f"headings renamed: {len(H3_RENAMES)} | prose replaced: {len(prose)} | "
          f"paragraphs removed: {removed} | image inserted: yes")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
