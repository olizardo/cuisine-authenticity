#!/usr/bin/env python3
"""Remove the eight variable-as-agent findings from the manuscript's prose.

Usage: python3 scripts/fix_grammar_findings.py LIVE.docx OUT.docx

Each slot is located by its opening words (startswith), must match exactly one
paragraph, and must appear in document order. Text is written into runs[0]'s first
w:t with the run's formatting preserved; the remaining runs are dropped so no stale
formatting survives. Tables, figures, and captions are never touched.

Findings and the fix for each (see logs/2026-12-05_r4_instrument.md):

  conservatism drive  -> "the effect of social conservatism should be larger than that
                          of economic conservatism" (the register's effect-of form)
  network reach       -> "Respondents with diverse discussion networks" (no verb)
  disposition carry   -> the clause is cut; the hypothesis is stated attributively
  characteristic move -> "whether the changes it aggregates are at one end ... or both"
  characteristic act  -> "where in the sequence the change is concentrated"
  practice move       -> the sentence is cut (it only announced; the next two state it)
  attendance move     -> "so the movement is away from the traditional end and stops
                          short of the chef end"
  conservatism reduce -> "Agreement is lower among social conservatives in all fifteen
                          cuisines" (people form; also fixes the parallel sentence for
                          economic conservatism, which the tagger mis-reads as a noun)

Paragraphs 9, 13, 15 and 59 are not written by any install script (they were edited on
Drive), so this file is now their source of record. Paragraphs 41 and 47 are also held
by scripts/install_r4_instrument.py and paragraph 59 by scripts/install_results_prose.py;
those strings were updated in the same pass so a re-run cannot revert these fixes.
"""
import sys

import docx
from docx.oxml.ns import qn

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

H3 = (
    "The ideological asymmetry hypothesis (H3) narrows this to the symbolic axis. Because "
    "culinary distinction operates through moral and post-materialist boundaries rather than "
    "market position, the effect of social conservatism should be larger than that of economic "
    "conservatism; the fiscal axis that class-based accounts of taste usually treat as decisive "
    "should show an attenuated effect, if any."
)

H5 = (
    "According to the cosmopolitan capital hypothesis (H5), outward cultural orientation widens "
    "the range of cuisines a respondent will credit with mastery. Respondents with diverse "
    "discussion networks, and those who report that the whole globe influences their identity "
    "and sense of self, should be more likely to rate cuisines toward the professional-chef pole "
    "regardless of where the baseline places the cuisine, which would distinguish cosmopolitan "
    "openness from a preference for the consecrated few."
)

H8 = (
    "According to the aesthetic validation hypothesis (H8), respondents who prefer the exotic and "
    "the authentic should rate toward the domestic-elder pole, and preferences for familiar comfort "
    "food or texture should show little systematic effect."
)

R4_INTRO = (
    "A pooled estimate is a sum of six steps, and that sum is the same whether the changes it "
    "aggregates are at one end of the scale or at both. We group the seven categories into three "
    "regions, the elder pole (Categories 1 and 2), the middle (3, 4, and 5), and the chef pole "
    "(6 and 7), and for each predictor we report the change in each region's share of ratings "
    "relative to its base share when the predictor is set one standard deviation above its mean "
    "(Figure 4). The reference respondent behind those shares has the mean of every continuous "
    "predictor, the reference level of every categorical one, and population values for the "
    "random effects. About 35 percent of that respondent's predicted ratings are at the elder "
    "pole, 58 percent in the middle, and 8 percent at the chef pole, so the same percentage "
    "change moves fewer ratings at the chef end than at the elder end. A second set of estimates "
    "gives the odds of a move between each pair of adjacent categories, and it shows where in the "
    "sequence the change is concentrated when the region shares offset one another (Figure 5)."
)

R4_PRACTICES = (
    "People who attend highbrow arts events more often are about 32 percent less likely to rate "
    "a cuisine as a traditional, elder-made dish, the largest elder-pole move in the analysis, "
    "and about 14 percent more likely to rate it in the middle and about 39 percent more likely "
    "to rate it toward the chef pole. Those who dine at fancy restaurants more often are about 57 "
    "percent more likely to rate toward the chef pole, the largest chef-pole move, and about 11 "
    "percent less likely to rate toward the elder pole. People who eat fast food more often show "
    "the same pair of directions much more weakly, about 13 percent more likely at the chef pole "
    "and about 5 percent less likely at the elder pole, with the middle unresolved. Arts "
    "attenders are about 55 percent more likely to move from leaning toward the traditional "
    "preparation to leaning toward the middle, and about 58 percent more likely to move from the "
    "midpoint to leaning toward the chef, while at the two steps nearest the chef preparation "
    "they are about 13 and 16 percent less likely to move closer to it, so the movement is away "
    "from the traditional end and stops short of the chef end. Frequent fine dining points the "
    "other way at the chef end, making a step toward the chef preparation about 17 to 32 percent "
    "more likely from the midpoint onward, but people who dine out frequently show no such "
    "difference at the traditional end. People who eat fast food more often differ at only one "
    "step, the last, where they are about 17 to 19 percent more likely to move into the chef "
    "preparation, a difference that holds across every practice specification (H7)."
)

R6_CONSENSUS = (
    "Agreement is lower among social conservatives in all fifteen cuisines, with medians ranging "
    "from about 22 percent lower in Mexican to about 39 percent lower in Native American and the "
    "rest clustering near 25 percent lower. Agreement is higher among economic conservatives in "
    "all fifteen within a narrow band, about 16 to 19 percent higher. Education shows the most "
    "variation across cuisines, with reliable declines in eight traditions and the sharpest in "
    "Native American and Peruvian, where the effect is roughly two to two and a half times its "
    "global size (Figure 8)."
)

SLOTS = [
    ("The ideological asymmetry hypothesis (H3) narrows", H3),
    ("The cosmopolitan capital hypothesis (H5) holds", H5),
    ("The aesthetic validation hypothesis (H8) holds", H8),
    ("A pooled estimate is a sum of six steps", R4_INTRO),
    ("People who attend highbrow arts events more often are about 32 percent", R4_PRACTICES),
    ("Social conservatism reduces agreement in all fifteen", R6_CONSENSUS),
]


def curly(text):
    return text.replace("'", "\u2019")


def set_text(p, text):
    runs = p.runs
    if not runs:
        raise SystemExit("paragraph has no runs")
    first = runs[0]._element
    for t in first.findall(qn("w:t")):
        first.remove(t)
    w_t = first.makeelement(qn("w:t"), {})
    w_t.set(XML_SPACE, "preserve")
    w_t.text = text
    first.append(w_t)
    for r in runs[1:]:
        r._element.getparent().remove(r._element)


def main(live, out):
    d = docx.Document(live)
    paras = list(d.paragraphs)
    idx = []
    for anchor, _ in SLOTS:
        hits = [i for i, p in enumerate(paras) if p.text.strip().startswith(anchor)]
        if len(hits) != 1:
            raise SystemExit(f"anchor {anchor!r}: {len(hits)} hits")
        idx.append(hits[0])
    if idx != sorted(idx):
        raise SystemExit(f"anchors out of order: {idx}")
    for (anchor, text), i in zip(SLOTS, idx):
        set_text(paras[i], curly(text))
    d.save(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
    chk = docx.Document(sys.argv[2]).paragraphs
    for _, text in SLOTS:
        want = curly(text)
        assert any(p.text == want for p in chk), f"readback mismatch: {want[:60]!r}"
    print(f"replaced {len(SLOTS)} paragraphs; readback verified")
