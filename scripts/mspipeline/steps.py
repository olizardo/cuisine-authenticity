"""steps.py — guarded, content-anchored transformations for the manuscript.

Each step: name, guard(doc) -> bool (is the change already applied?), apply(doc).
`build(doc)` runs the ordered pipeline, skipping satisfied guards. A guard that
cannot decide raises, so partial application fails loudly instead of silently
doubling an edit.
"""
from __future__ import annotations

import json
from pathlib import Path

import docx

import docxkit as dk
from docxkit import W

ROOT = Path(__file__).resolve().parents[2]
REG_DIR = ROOT / "docs" / "manuscript" / "reorg"

DISPERSION_ANCHOR = "Social conservatism is the strongest source of dispersion"
OPENING_ANCHOR = "The results so far describe where respondents place a cuisine"
RETRACTED_OPENER = "The difference is not as large as it looks"
FOREST_CAPTION_START = "Figure 8. Global predictors of agreement"

FOREST_PNG = ROOT / "Plots" / "agreement_fixed_effects_forest.png"

# The tested direct-contrast sentence stays; the retracted spread-arithmetic
# explanation ("The difference is not as large as it looks ... about 1.6 times
# the size of economic conservatism.") is cut. Logged 2026-12-05 for audit;
# check_manuscript_claims.py's "about 1.6 times" assertion will need a new home
# (table/figure furniture, not running prose) — flagged, not silently kept.
KEPT_TAIL = ("A direct contrast puts the two sides of the ideological divide "
             "against one another, and social conservatism has the larger effect on "
             "agreement, with the contrast reliably below zero, the largest of the "
             "sample.")

ADDED_TO_OPENING = (" Figure 8 shows how the same predictors are related to agreement "
                    "when it is estimated with a single population effect for every "
                    "cuisine.")


def _load_registry():
    heads = json.load(open(REG_DIR / "heading_registry.json"))
    figs = json.load(open(REG_DIR / "figure_registry.json"))
    return heads, figs


# ---------------------------------------------------------------------------
# step 1: strip the retracted dispersion tail
# ---------------------------------------------------------------------------

def _guard_retracted(doc):
    p = dk.find_unique(doc, DISPERSION_ANCHOR)
    return RETRACTED_OPENER not in p.text


def _apply_retracted(doc):
    p = dk.find_unique(doc, DISPERSION_ANCHOR)
    text = p.text.strip()
    cut = text.find(RETRACTED_OPENER)
    assert cut != -1
    kept = text[:cut].rstrip()
    # ensure the kept part is exactly the approved contrast sentence set
    if not kept.endswith("the largest of the sample."):
        raise ValueError(
            "retracted-strip: kept tail ends unexpectedly — refusing:\n" + kept[-120:])
    dk.set_text(p, dk.curly(kept))


# ---------------------------------------------------------------------------
# step 2: renumber consensus figures 7/8/9 -> 8/9/10
# ---------------------------------------------------------------------------

def _guard_renumber(doc):
    # key on caption TEXT, not bare numbers: the forest caption is also "Figure 8"
    slopes_old = any(p.text.strip().startswith("Figure 8. Cuisine-specific consensus slopes")
                     for p in doc.paragraphs)
    forest_new = any(p.text.strip().startswith(FOREST_CAPTION_START)
                     for p in doc.paragraphs)
    if forest_new and slopes_old:
        raise ValueError("renumber: forest already present but old numbering intact — "
                         "partial application, refusing")
    return not slopes_old                    # satisfied once 8/9 have shifted


def _apply_renumber(doc):
    # Baseline consensus KEEPS number 7; the forest takes 8; slopes 8->9; joint 9->10.
    dk.renumber_figures(doc, {8: 9, 9: 10})
    # "Table 3 Panel C" pointers now name the slopes strip, Figure 9
    for p in doc.paragraphs:
        for t in p._element.iter(f"{W}t"):
            if t.text and "Table 3" in t.text:
                t.text = (t.text.replace("Table 3\u2019s Panel C", "Figure 9")
                                .replace("Table 3's Panel C", "Figure 9")
                                .replace("Table 3 Panel C", "Figure 9"))


# ---------------------------------------------------------------------------
# step 3: insert the agreement forest after the dispersion paragraph
# ---------------------------------------------------------------------------

def _forest_guard(doc):
    return any(p.text.strip().startswith(FOREST_CAPTION_START) for p in doc.paragraphs)


def _forest_apply(doc):
    anchor = dk.find_unique(doc, DISPERSION_ANCHOR)
    if dk.has_image(anchor._element):
        raise ValueError("dispersion paragraph already carries an image")
    caption = ("Figure 8. Global predictors of agreement. Posterior medians and 80% "
               "and 95% intervals from Model 4 (random intercepts); positive values "
               "indicate greater agreement about a cuisine. Blue = credibly positive; "
               "vermillion = credibly negative; grey = 95% interval spans zero.")
    dk.insert_image_after(doc, anchor, str(FOREST_PNG), caption, width_inches=6.0)
    opening = dk.find_unique(doc, OPENING_ANCHOR)
    if "Figure 8" not in opening.text:
        dk.append_sentence(opening, dk.curly(ADDED_TO_OPENING))


# ---------------------------------------------------------------------------
# step 4: drop Table 3 and its furniture (caption above, note below, panels)
# ---------------------------------------------------------------------------

def _table3_guard(doc):
    caps = [p for p in doc.paragraphs if p.text.strip().startswith("Table 3.")]
    return not caps


def _table3_apply(doc):
    cap = dk.find_unique(doc, "Table 3.")
    removed = dk.delete_after(cap, [dk.is_table, lambda el: dk.is_note(el)])
    if removed < 2:
        raise ValueError(f"Table 3 furniture: only {removed} trailing elements removed")
    dk.delete_paragraph(cap)
    for p in list(doc.paragraphs):
        if p.text.strip().startswith(("Panel A. Baseline", "Panel B. Global", "Panel C. Cuisine")):
            dk.delete_paragraph(p)


# ---------------------------------------------------------------------------
# step 5: restore heading styles from the registry (idempotent)
# ---------------------------------------------------------------------------

def _headings_guard(doc):
    counts = {}
    for p in doc.paragraphs:
        st = p.style.name if p.style else ""
        if st.startswith("Heading"):
            counts[st] = counts.get(st, 0) + 1
    return (counts.get("Heading 1", 0) == 8 and counts.get("Heading 2", 0) == 15
            and counts.get("Heading 3", 0) == 25)


def _headings_apply(doc):
    heads, _ = _load_registry()          # ordered (level, title) pairs
    dk.restore_headings(doc, heads)


# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# step 6: the reliability-standard paragraph must not cite the retired Table 3
# ---------------------------------------------------------------------------

REL_ANCHOR = "Because the relaxed threshold"
REL_STALE = " and the reliability counts in Table 3"
REL_FIXED = ("the same standard that governs the credibility shading in the "
             "figures; this is a Bayesian quantity")


def _rel_guard(doc):
    p = dk.find_unique(doc, REL_ANCHOR)
    return REL_STALE not in p.text


def _rel_apply(doc):
    p = dk.find_unique(doc, REL_ANCHOR)
    for t in p._element.iter(f"{W}t"):
        if t.text and REL_STALE in t.text:
            t.text = t.text.replace(" and the reliability counts in Table 3", "")
            return
    raise ValueError("reliability paragraph: stale clause spans a run boundary")


# ---------------------------------------------------------------------------
# step 7: strip the Nova Mono run font (Google round-trip remnant)
# ---------------------------------------------------------------------------

def _nova_guard(doc):
    for p in doc.paragraphs:
        for r in p.runs:
            rf = r._element.find(f"{W}rPr/{W}rFonts")
            if rf is not None and "Nova Mono" in (rf.get(f"{W}ascii") or "",
                                                  rf.get(f"{W}hAnsi") or ""):
                return False
    return True


def _nova_apply(doc):
    for p in doc.paragraphs:
        for r in p.runs:
            rf = r._element.find(f"{W}rPr/{W}rFonts")
            if rf is not None and "Nova Mono" in (rf.get(f"{W}ascii") or "",
                                                  rf.get(f"{W}hAnsi") or ""):
                r._element.find(f"{W}rPr").remove(rf)


# ---------------------------------------------------------------------------
# step 8: rewrite the R4 reliability text (2026-12-05, Omar-approved).
# Corrects "five of the six" -> four (cache: region_relative_summary has six
# Spans-zero cells, four in the middle, network-diversity at the elder end and
# rich-taste at the chef pole), splits the ten/four fit count into its own
# sentences, and states the four-vs-ten cost. Omar merged the two instrument
# paragraphs, so the reliability sentences now sit at the TAIL of the merged
# paragraph ("In the adjacent category model, the pooled estimate..."); the
# step preserves everything before "We take the median" and rewrites the tail.
# ---------------------------------------------------------------------------

RELTAIL_OPENER = "We take the median of the specification medians"
RELTAIL_NEW = ("We take the median of the specification medians as the point "
               "estimate, and treat a region as reliable when every "
               "specification\u2019s median is on the same side of zero. Ten "
               "specifications carry the political ideology, cultural capital, "
               "and income measures; four carry the dining practices, taste "
               "dispositions, and cosmopolitan measures, which the base models "
               "leave out (so a median over four fits is not the same object as "
               "one over ten). The interval around each point is the range of "
               "those medians, so it measures how much the estimate depends on "
               "the specification rather than the uncertainty of a single fit. "
               "Thirty-nine of the forty-five region-by-predictor combinations "
               "are reliable, twenty positive and nineteen negative. Four of "
               "the six that are not are in the middle region, where a move "
               "from either side of the scale ends near the same place without "
               "committing the rating to a pole; the other two are network "
               "diversity at the elder end and the taste for rich food at the "
               "chef pole.")


def _relreg_paragraph(doc):
    """The paragraph carrying the reliability tail, wherever Omar has it."""
    hits = [p for p in doc.paragraphs if RELTAIL_OPENER in p.text]
    if len(hits) != 1:
        raise ValueError(f"reliability tail: {len(hits)} paragraphs carry "
                         f"{RELTAIL_OPENER!r} (need exactly 1)")
    return hits[0]


def _relreg_guard(doc):
    try:
        p = _relreg_paragraph(doc)
    except ValueError:
        return True   # the reliability text is gone entirely: nothing to do
    return "which is ten fits" not in p.text and "five of the six" not in p.text


def _relreg_apply(doc):
    p = _relreg_paragraph(doc)
    if dk.has_image(p._element):
        raise ValueError("reliability paragraph carries an image; refusing")
    text = " ".join(p.text.split())
    cut = text.find(RELTAIL_OPENER)
    if cut == -1:
        raise ValueError("reliability tail: opener vanished between guard and apply")
    dk.set_text(p, text[:cut] + RELTAIL_NEW)


STEPS = [
    ("strip retracted dispersion tail", _guard_retracted, _apply_retracted),
    ("renumber consensus figures 8/9 to 9/10", _guard_renumber, _apply_renumber),
    ("insert agreement forest as Figure 8", _forest_guard, _forest_apply),
    ("drop Table 3 and its furniture", _table3_guard, _table3_apply),
    ("restore heading styles from registry", _headings_guard, _headings_apply),
    ("drop the Table 3 pointer from the reliability standard", _rel_guard, _rel_apply),
    ("strip Nova Mono run fonts", _nova_guard, _nova_apply),
    ("rewrite the R4 reliability instrument paragraph", _relreg_guard, _relreg_apply),
]


def build(doc):
    """Run every step whose guard is unsatisfied. Returns (applied, skipped)."""
    applied, skipped = [], []
    for name, guard, apply_ in STEPS:
        if guard(doc):
            skipped.append(name)
        else:
            apply_(doc)
            if not guard(doc):
                raise AssertionError(f"step {name!r} ran but its guard still fails")
            applied.append(name)
    return applied, skipped
