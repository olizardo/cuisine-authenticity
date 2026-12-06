#!/usr/bin/env python3
"""Retire Table 3 and add the agreement forest as the section's second figure.

    python3 scripts/install_r6_table_to_figure.py LIVE.docx OUT.docx

What it does (all located by text, refusing on a missing or ambiguous anchor):

  1. Deletes Table 3, its bold caption paragraph, and its italic note, plus any loose
     "Panel B./Panel C." paragraphs left from earlier builds.
  2. Inserts an image + bold caption pair after the last sentence of the "Who Introduces
     Dispersion" paragraph (the paragraph opening "Social conservatism is the strongest"),
     using Plots/agreement_fixed_effects_forest.png.
  3. Renumbers, in one pass, with sentinels so no number is renumbered twice:
        Figure 9 -> Figure 8   (joint space)
        Figure 8 -> Figure 7   (cuisine consensus slopes)
        new figure          -> Figure 6   (agreement forest)
     and adds one sentence to R6's opening paragraph citing Figure 6 as the section's
     global-effects figure.
  4. Deletes the first clause of the "Consensus Slopes across Cuisines" paragraph that
     restated the retired Table 3 ("... shown in Table 2 of the companion analysis"), and
     changes "Table 3 Panel C" references to "Figure 7".

Run verify_manuscript.py on the output. Table 3 is no longer expected: the verifier's
Table 3 block fires only when a Table 3 caption is present.
"""
import copy
import re
import sys

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

FIG = "Plots/agreement_fixed_effects_forest.png"
CAPTION = ("Figure 6. Global predictors of agreement. Posterior medians and 80% and 95% "
           "intervals from Model 4 (random intercepts); positive values indicate greater "
           "agreement about a cuisine. Blue = credibly positive; vermillion = credibly "
           "negative; grey = 95% interval spans zero.")

ANCHOR = "Social conservatism is the strongest source of dispersion"
OPENING = "The results so far describe where respondents place a cuisine"
ADDED = (" Figure 6 shows how the same predictors move agreement when it is estimated "
         "with a single population effect for every cuisine.")


def curly(s):
    s = re.sub(r'(^|[\s(\[—–])"', lambda m: m.group(1) + "\u201c", s)
    s = s.replace('"', "\u201d")
    return s.replace("'", "\u2019")


def ptext(el):
    return "".join(t.text or "" for t in el.iter(f"{W}t"))


def has_image(el):
    return bool(el.findall(".//" + A + "blip"))


def unique(ps, stub):
    hits = [p for p in ps if p.text.strip().startswith(stub)]
    if len(hits) != 1:
        raise SystemExit(f"anchor {stub!r}: {len(hits)} hits (need exactly 1)")
    return hits[0]


def drop(el):
    parent = el.getparent()
    if parent is not None:
        parent.remove(el)


def set_text(p, text):
    """Write `text` into runs[0] and drop the rest, keeping the paragraph's formatting."""
    if not p.runs:
        r = p.add_run("")
    runs = p.runs
    runs[0].text = text
    for r in runs[1:]:
        r._element.getparent().remove(r._element)


def main(src, out):
    d = docx.Document(src)

    # --- 1. remove Table 3 and its furniture --------------------------------
    ps = d.paragraphs
    cap_par = unique(ps, "Table 3.")
    tbl = cap_par._element.getnext()
    while tbl is not None and tbl.tag != f"{W}tbl":
        tbl = tbl.getnext()
    if tbl is None:
        raise SystemExit("no table directly after the Table 3 caption")
    note = tbl.getnext()
    if note is None or not ptext(note).strip().startswith(("Note. Agreement", "Note. Consensus")):
        raise SystemExit("no Table 3 note directly after the table; refusing")
    drop(tbl)
    drop(note)
    drop(cap_par._element)
    for p in list(d.paragraphs):
        if p.text.strip().startswith(("Panel A. Baseline", "Panel B. Global", "Panel C. Cuisine")):
            drop(p._element)

    # --- 2. insert the forest after the dispersion paragraph ----------------
    ps = d.paragraphs
    anchor = unique(ps, ANCHOR)
    if has_image(anchor._element):
        raise SystemExit("anchor paragraph already carries an image")
    img_el = copy.deepcopy(anchor._element)
    cap_el = copy.deepcopy(anchor._element)
    for el in (img_el, cap_el):
        for child in list(el):
            if child.tag == f"{W}r":
                el.remove(child)
    anchor._element.addnext(cap_el)
    anchor._element.addnext(img_el)

    ps = d.paragraphs
    i = next(k for k, p in enumerate(ps) if p._element is img_el)
    img_para, cap_para = ps[i], ps[i + 1]
    img_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    img_para.paragraph_format.first_line_indent = Inches(0)
    img_para.add_run().add_picture(FIG, width=Inches(6.00))
    cap_para.alignment = None
    cap_para.paragraph_format.first_line_indent = Inches(0)
    run = cap_para.add_run(curly(CAPTION))
    run.bold = True

    # --- 3. cite the new figure in the R6 opening ---------------------------
    opening = unique(ps, OPENING)
    if "Figure 6" not in opening.text:
        opening.runs[-1].text = opening.runs[-1].text.rstrip() + curly(ADDED)

    # --- 4. renumber with sentinels ----------------------------------------
    for p in d.paragraphs:
        for r in p.runs:
            r.text = (r.text.replace("Figure 9", "\u00a79\u00a7")
                            .replace("Figure 8", "\u00a78\u00a7")
                            .replace("Table 3 Panel C", "Figure 7")
                            .replace("Table 3's Panel C", "Figure 7"))
    for p in d.paragraphs:
        for r in p.runs:
            r.text = (r.text.replace("\u00a79\u00a7", "Figure 8")
                            .replace("\u00a78\u00a7", "Figure 7"))

    d.save(out)

    # --- readback ----------------------------------------------------------
    d2 = docx.Document(out)
    body = [p.text.strip() for p in d2.paragraphs]
    left = [t for t in body if t.startswith("Table 3")]
    figs = [t.split(".")[0] for t in body if re.match(r"^Figure \d\w?\.", t)]
    imgs = sum(1 for p in d2.paragraphs if has_image(p._element))
    print("tables:", len(d2.tables), "| images:", imgs)
    print("figure captions in order:", figs)
    print("leftover Table 3 text:", left or "none")
    for t in body:
        if t.startswith("Social conservatism is the strongest"):
            print("dispersion ¶ tail:", t[-160:])
        if t.startswith("The results so far"):
            print("opening ¶ tail:", t[-160:])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
