"""Install the R3/R4 split, the R6 closing merge, and the figure renumbering.

Usage: python3 scripts/install_r3_r4_split.py LIVE.docx OUT.docx

Rules mirror the other install scripts:
  - every slot is located by its opening words (startswith), never by index;
  - the anchors must each match exactly one paragraph and appear in document order;
  - text is written into runs[0]'s first w:t (run properties preserved); the remaining
    runs are dropped so no stale formatting survives;
  - the R6 merge deletes the second H3 and its paragraph;
  - Figure 4 (image + caption) moves from R3 to just after R4's Ideology paragraph;
  - the renumbering is a run-level text pass (captions and pointers are single-run).
"""
import copy
import re
import sys

import docx
from docx.oxml.ns import qn

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

R3_INTRO = (
    "The tables combine the six boundary-specific estimates each predictor has, merging them "
    "by averaging a predictor\u2019s draws across the six boundaries within each model, then "
    "taking the median of that value over the eighteen specifications; read it as the average "
    "change in the log odds of a one-category move toward the chef for a one-unit change in "
    "the predictor. We treat a direction as reliable when at least 95 percent of the posterior "
    "mass falls on one side, and we report the number of specifications in which each estimate "
    "clears that standard."
)

R3_IDEOLOGY = (
    "Across all eighteen specifications, social conservatives are more likely to place cuisines "
    "toward the chef pole, with about 16 percent higher odds per standard deviation, whereas "
    "economic conservatives show no reliable difference from anyone else. The differentiation "
    "hypothesis (H2) expects the fiscal axis to be the one that matters, and the pooled "
    "estimates put the effect on the symbolic axis instead (Chan 2019; Rawlings 2023)."
)

R3_DINING = (
    "People who attend highbrow arts events and those who frequent fine-dining restaurants are "
    "both more likely than others to rate cuisines toward the chef pole, with odds about 12 "
    "percent higher in each case. Both differences clear the standard in all six specifications "
    "that estimate them and are of similar size (the two coefficients are not statistically "
    "distinguishable). People who eat fast food more often are no more likely to rate toward "
    "the chef pole in the pooled estimate (H7)."
)

R3_TASTE = (
    "Respondents who prefer the exotic and the authentic are reliably less likely to rate a "
    "cuisine toward the chef pole, by about 10 percent lower odds per standard deviation, an "
    "estimate that clears the standard in all six specifications that carry it (H8). "
    "Preferences for the familiar, the light, and the rich show no reliable pooled effect."
)

R4_INTRO = (
    "A pooled coefficient is a sum of six steps, and a sum can look the same whether the steps "
    "run in one direction or cancel each other out. A characteristic that is positive at every "
    "boundary between the elder pole and the chef pole, and one that is large at the chef pole "
    "and near zero elsewhere, both arrive at a single number that says nothing about which end "
    "of the scale moved. We locate the push two ways. The first groups the seven categories "
    "into three regions, the elder pole (Categories 1 and 2), the middle (3, 4, and 5), and the "
    "chef pole (6 and 7), and computes for each predictor set one standard deviation above its "
    "mean how much the share of ratings in each region rises or falls, relative to its base "
    "share (Figure 5). The second reads the estimate at each of the six boundaries between "
    "adjacent categories, where a pooled number averages steps that can run in opposite "
    "directions (Figure 4). The reference respondent for the region view sits at the mean of "
    "every continuous predictor, the reference level of every categorical one, and population "
    "values for the random effects, and that respondent\u2019s ratings fall about 35, 58, and 8 "
    "percent in the elder, middle, and chef regions. The chef region\u2019s base share is small, "
    "so a percentage change there moves fewer ratings than the same percentage at the elder "
    "end, and we read the two side by side with that in mind."
)

R4_IDEOLOGY = (
    "Social conservatives are far more likely to rate a cuisine as a developed, chef-prepared "
    "dish, with about 77 percent more of their ratings falling in the chef region than at the "
    "mean, and the elder and middle regions giving up about 12 and 4 percent. Economic "
    "conservatives lose chef-region share by about 7 percent and elder-region share by about 5 "
    "percent, and their middle-region ratings rise by about 4 percent, so the one pole they "
    "move toward is the middle (Figure 5). The boundary estimates put the two axes at opposite "
    "ends of the scale, with social conservatives about 22 percent less likely than economic "
    "conservatives to take a step toward the chef at the elder end and about 120 percent more "
    "likely at the chef end, the largest difference between the two groups anywhere on the "
    "scale (Figure 4). According to the differentiation hypothesis (H2), the fiscal axis should "
    "be the one that matters; instead it is the symbolic axis that moves people at the chef "
    "end, and the two are furthest apart where the scale names a professional preparation one "
    "way or the other. The division of labor at the poles has no counterpart in either "
    "hypothesis (Chan 2019; Rawlings 2023)."
)

R4_DINING = (
    "People who attend highbrow arts events more often are about 32 percent less likely to rate "
    "a cuisine as a traditional, elder-made dish, the largest elder-pole move in the analysis, "
    "and about 14 percent more likely to rate it in the middle and about 39 percent more likely "
    "to rate it toward the chef pole. Those who dine at fancy restaurants more often are about "
    "57 percent more likely to rate toward the chef pole, the largest chef-pole move, and about "
    "11 percent less likely to rate toward the elder pole. People who eat fast food more often "
    "show the same pair of directions much more weakly, about 13 percent more likely at the "
    "chef pole and about 5 percent less likely at the elder pole, with the middle unresolved. "
    "The boundary estimates show the two high-status practices working at different points on "
    "the scale, with arts attenders about 55 percent more likely to move from leaning toward "
    "the traditional preparation to leaning toward the middle and about 58 percent more likely "
    "to move from the midpoint toward the chef, while fine dining makes a step toward the chef "
    "preparation about 17 to 32 percent more likely from the midpoint onward (H7)."
)

R4_TASTE = (
    "Respondents who prefer the exotic and the authentic are about 20 percent more likely to "
    "rate a cuisine as a traditional, elder-made dish, about 9 percent less likely to rate in "
    "the middle, and about 24 percent less likely to rate toward the chef pole, a pattern that "
    "holds across every specification at all three regions. Those who prefer familiar comfort "
    "foods run the other way, about 20 percent more likely at the chef pole and about 5 percent "
    "more likely at the elder pole, with a mid-region loss that holds across every "
    "specification. The light and rich preferences follow the authentic disposition at the "
    "elder end, about 13 and 14 percent more likely, and both lose about 8 percent of the "
    "middle. The light preference also picks up about 2 percent at the chef pole, a small "
    "difference that holds in every specification, and the rich preference does not, its "
    "chef-pole range including zero. At the boundaries, the exotic-authentic preference acts on "
    "the first steps away from the elder pole, about 12 percent less likely to move up from the "
    "traditional preparation and about 18 percent less likely to move from leaning to the "
    "midpoint, while the familiar preference is about 47 percent more likely to take the final "
    "step into the chef preparation (H8)."
)

SLOTS = [
    ("The tables combine the six boundary-specific estimates", R3_INTRO),
    ("Across all eighteen specifications", R3_IDEOLOGY),
    ("People who attend highbrow arts events and those who frequent fine-dining restaurants", R3_DINING),
    ("Respondents who prefer the exotic and the authentic are reliably less likely", R3_TASTE),
    ("A pooled coefficient is a sum of six steps", R4_INTRO),
    ("Social conservatives are far more likely to rate a cuisine as a developed", R4_IDEOLOGY),
    ("People who attend highbrow arts events more often are about 32 percent", R4_DINING),
    ("Respondents who prefer the exotic and the authentic are about 20 percent", R4_TASTE),
]

# Descending so the renames cannot collide (8->9 before 7->8 before 6->7).
RENAMES = [
    (re.compile(r"Figure 8"), "Figure 9"),
    (re.compile(r"Figure 7"), "Figure 8"),
    (re.compile(r"Figure 6"), "Figure 7"),
    (re.compile(r"Figure 5([a-e])"), r"Figure 6\1"),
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

    # 1. Replace the eight prose slots.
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

    # 2. Renumber figures (run-level; captions and pointers are single-run).
    for p in paras:
        for run in p.runs:
            t = run.text
            for pat, rep in RENAMES:
                t = pat.sub(rep, t)
            if t != run.text:
                run.text = t

    # 3. R6 merge: delete the second H3 and its paragraph.
    for p in list(paras):
        t = p.text.strip()
        if p.style.name.startswith("Heading") and t == "Reading the Two Dimensions Together":
            p._element.getparent().remove(p._element)
        elif t.startswith("Taken together, the two dimensions"):
            p._element.getparent().remove(p._element)

    # 4. Move Figure 4 (image + caption) to just after R4's Ideology paragraph.
    cap = next(p for p in paras if p.text.strip().startswith("Figure 4."))
    img = paras[paras.index(cap) - 1]
    if not img._element.findall(".//" + qn("w:drawing")):
        raise SystemExit("paragraph before the Figure 4 caption is not the image")
    ideol = next(p for p in paras
                 if p.text.strip().startswith("Social conservatives are far more likely to rate a cuisine as a developed"))
    new_img = copy.deepcopy(img._element)
    new_cap = copy.deepcopy(cap._element)
    img._element.getparent().remove(img._element)
    cap._element.getparent().remove(cap._element)
    ideol._element.addnext(new_cap)
    ideol._element.addnext(new_img)

    # 5. R4 figure numbers: the region view leads in the prose, so it takes the
    #    lower number and the boundary view follows. Swap 4 <-> 5 (safe: the R5
    #    panels are already 6a-6e and nothing outside R4 cites Figure 4 or 5).
    for p in d.paragraphs:
        for run in p.runs:
            t = run.text
            if "Figure 4" in t or "Figure 5" in t:
                t = (t.replace("Figure 4", "Figure@@")
                       .replace("Figure 5", "Figure 4")
                       .replace("Figure@@", "Figure 5"))
                run.text = t

    # 6. Whole-document curly-quote pass (new prose only; the doc is already curly).
    for p in d.paragraphs:
        for run in p.runs:
            if "'" in run.text:
                run.text = run.text.replace("'", "\u2019")

    d.save(out)
    print(f"replaced {len(SLOTS)} slots; merged R6; moved Figure 4; renumbered")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
