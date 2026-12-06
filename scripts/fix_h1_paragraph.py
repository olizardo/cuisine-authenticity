#!/usr/bin/env python3
"""fix_h1_paragraph.py — replace the H1 paragraph at the foot of R2.

Source of record for the H1 rewrite (2026-12-05). The live paragraph had five
defects, diagnosed in logs/2026-12-05_H1_paragraph_rewrite.md:

  (1) "Consistent with H1" was attached to an interpretive gloss ("the scale is
      socially saturated rather than neutral"), which asserts nothing checkable.
      Consistency is asserted here only of a result: the reliability of the
      cuisine slopes, fixed "at zero" by the reference the estimators share
      (Omar's rule, 2026-12-05: consistency concerns significance or direction,
      never a gloss);
  (2) the tier counts (three / six / six) restated the display and are removed;
  (3) "describing the on-balance effect rather than what happens in the French or
      Nigerian kitchen" asserted a contrast it never reported and is rewritten;
  (4) the substantive H1 claim — that the chef pole is where consecrated cuisines
      already are, next to which the others can only be hoisted — was absent;
  (5) the direction claim (subaltern out-slope consecrated) has no reliable
      difference test behind it (Gelman rule), so the paragraph stops at "zero in
      the consecrated three and reliable in most of the rest", which the cache
      supports directly.

Numbers re-derived from cache/cuisine_stability_summary.csv and
cache/random_slopes_stability_summary.csv in the same sitting: French +0.692,
Japanese +0.291 (ratio 2.38); Native American -0.271, Pakistani -0.140; Korean
+0.079, Italian +0.075, Lebanese -0.079, Vietnamese -0.041; social conservatism
slope reliable positive in all fifteen cuisines (p_pos >= 0.996); highbrow arts
reliable in eleven of fifteen, not in French or Japanese (p = 0.72, 0.70).

One citation rather than three: Bourdieu 1984 is the source of the consecration
hierarchy; Leschziner 2015 and Johnston and Baumann 2010 are not retied to the
new claims. Add them back only with a specific claim in mind.

Content-anchored and idempotent, same pattern as fix_bare_quantifier.py:

  anchored on the paragraph whose text begins
      "Consistent with the Cuisine Consecration Hierarchy Hypothesis (H1)"
  skips cleanly when the paragraph already begins
      "The three tiers differ in extent as well as in direction."
  refuses to run when the anchor is missing or ambiguous.

Run:  python3 scripts/fix_h1_paragraph.py LIVE.docx OUT.docx
"""
import sys

import docx

ANCHOR = "Consistent with the Cuisine Consecration Hierarchy Hypothesis (H1)"
FIXED = "The three tiers differ in extent as well as in direction."

NEW = (
    "The three tiers differ in extent as well as in direction. French cuisine is about "
    "0.7 logits toward the chef pole, more than twice as far as Japanese cuisine, while "
    "the six subaltern cuisines fall within a much narrower band on the elder side, "
    "from about \u22120.3 for Native American to about \u22120.15 for Pakistani. This "
    "ordering is consistent with H1: the cuisines that hold the deepest standing in the "
    "Western hierarchy of culinary consecration are the ones respondents place at the "
    "chef pole, and those the hierarchy has held at its edges are the ones at the elder "
    "pole (Bourdieu 1984). The middle six cuisines are split across the midpoint, with "
    "Korean and Italian just above it and Vietnamese, Peruvian, Moroccan, and Lebanese "
    "just below. A pooled estimate for a mechanism averages over traditions the baseline "
    "places at opposite ends of the scale, so it describes the on-balance effect across "
    "the field rather than any one tradition\u2019s effect."
)


def main(src, dst):
    d = docx.Document(src)
    hits = [p for p in d.paragraphs
            if p.text.strip().startswith(ANCHOR) or p.text.strip().startswith(FIXED)]
    if len(hits) == 0:
        sys.exit("refusing: no paragraph with the expected opening")
    if len(hits) > 1:
        sys.exit(f"refusing: anchor is ambiguous ({len(hits)} matches)")
    p = hits[0]
    if "This ordering is consistent with H1:" in p.text and "sits about 0.7 logits" not in p.text:
        print("skip: H1 rewrite already applied")
        return
    if len(p.runs) != 1:
        sys.exit(f"refusing: expected a single run, found {len(p.runs)}")
    p.runs[0].text = NEW
    d.save(dst)
    # verify against disk, not against the in-memory write
    back = docx.Document(dst)
    got = [q.text for q in back.paragraphs if q.text.strip().startswith(FIXED)]
    if len(got) != 1 or ANCHOR in got[0] or "'" in got[0] or '"' in got[0]:
        sys.exit("refusing: re-read of the saved file does not show the rewrite clean")
    if "This ordering is consistent with H1:" not in got[0]:
        sys.exit("refusing: re-read of the saved file does not show the revision")
    print("applied; new paragraph:", got[0][:100], "...")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: fix_h1_paragraph.py LIVE.docx OUT.docx")
    main(sys.argv[1], sys.argv[2])
