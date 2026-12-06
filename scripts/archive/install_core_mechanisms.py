"""Install the revised Core Mechanisms R3 and R5 paragraphs into the manuscript docx.

Usage: python3 install_core_mechanisms.py LIVE.docx OUT.docx

Rules mirror scripts/install_results_prose.py:
  - every paragraph is located by a unique span of its current text, never by index;
  - the anchors must each match exactly once within the body and appear in document order;
    anchor matching is at a word boundary, not a bare substring;
  - text is written into runs[0]'s first w:t (run properties preserved); the remaining
    runs of the paragraph are dropped so no stale formatting survives.
"""
import re
import sys

import docx
from docx.oxml.ns import qn

# (anchor span that identifies the paragraph now, new paragraph text)
SLOTS = [
    (
        "The pooled estimates average",
        "The tables combine the six boundary-specific estimates each predictor has, merging them "
        "by averaging a predictor\u2019s draws across the six boundaries within each model, then "
        "taking the median of that value over the eighteen specifications; read it as the average "
        "change in the log odds of a one-category move toward the chef for a one-unit change in "
        "the predictor. A pooled number of this kind says nothing about where the "
        "boundary-by-boundary estimates concentrate, and each subsection below reports where on "
        "the scale its mechanism operates before returning to the average.",
    ),
    (
        "Across all eighteen specifications, social conservatives",
        "Across all eighteen specifications, social conservatives are more likely to place "
        "cuisines toward the chef pole (by about 16 percent higher odds per standard deviation), "
        "whereas economic conservatism has no reliable effect on the pooled estimate. The pooled "
        "number hides where each axis does its work. At the boundary between the two elder "
        "categories, economic conservatives are more likely than social conservatives to choose "
        "the more traditional option, with about 12 percent higher odds of a move toward the "
        "chef; at the boundary into the chef pole the pattern reverses, with social conservatives "
        "at about 60 percent higher odds in that direction and economic conservatives at about "
        "26 percent lower odds. At the boundaries on either side of the middle, neither axis "
        "pushes ratings toward the determined end, and social conservatism is itself reliable only at the boundary next to "
        "the chef pole, at about 12 percent; the picture is one of two axes working at opposite "
        "ends of the scale rather than one axis working everywhere and the other nowhere (Figure "
        "4). Collapsed into a single coefficient across the six boundaries, the ideological "
        "difference is positive, which obscures the opposing direction at the elder end. "
        "According to the differentiation hypothesis (H2), the fiscal axis should be the one that "
        "matters; instead the effect is on the symbolic axis at the chef end, while at the elder "
        "end economic conservatism is the axis that moves respondents between the two most "
        "traditional categories, a division of labor that neither hypothesis anticipates (Chan "
        "2019; Rawlings 2023).",
    ),
    (
        "Respondents with more formal education",
        "Respondents with more formal education are more likely to rate cuisines toward the chef "
        "pole (about 10 percent higher odds per standard deviation), but the estimate meets the "
        "reliability standard in only some of the eighteen specifications (its median runs from "
        "about five percent to about 12 percent across the specification set). Respondents whose "
        "parents or guardians engaged them with the arts more frequently during childhood are "
        "less likely to move toward the chef, by about five percent lower odds, and this one is "
        "reliably negative in every specification. Those two estimates are of similar order but "
        "opposite in direction, consistent with H4 (Bourdieu 1984; Lizardo 2018). People in "
        "higher-income households are no more likely to choose categories near the chef pole than "
        "the elder pole, and neither are respondents with more parental education, two null "
        "results that bear on H6, which expects material and parental capital to leave the "
        "authenticity judgment unchanged.",
    ),
    (
        "People who attend highbrow arts",
        "People who attend highbrow arts events and those who frequent fine-dining restaurants are "
        "both more likely than others to rate cuisines toward the chef pole, with odds about 12 "
        "percent higher in each case. Both effects are reliably positive and similar in size (the "
        "two coefficients are not statistically distinguishable). Fast food, the practice the "
        "status hierarchy places at the low end, is no different in the pooled estimate (about 4 "
        "percent higher odds), but at Category 7 it adds about 24 percent, so it joins the two "
        "highbrow practices rather than opposing them; only this last contrast is reliable in "
        "some specifications and not in others (H7).",
    ),
    (
        "array along the authenticity continuum",
        "Respondents who prefer the exotic and the authentic are reliably less likely to rate a "
        "cuisine toward the chef pole, by about 10 percent lower odds per standard deviation "
        "(H8). The preference does its work at the domestic end, adding about 52 percent at "
        "Category 1 and 36 percent at Category 2 and subtracting about 20 percent at Category 7. "
        "The familiar disposition has no chef-pole contrast to match, since its interval at that "
        "category includes zero, while its strongest positive contrast, about 21 percent, is at "
        "the elder end. The light and rich "
        "dispositions likewise add modestly at the elder end (about 39 and 36 percent) and drop "
        "out everywhere else.",
    ),
    (
        "Social conservatism concentrates",
        "Social conservatism concentrates its effect at the top of the scale, rising "
        "monotonically toward the professional-chef pole (about 51 percent higher odds at "
        "Category 6 and about 155 percent at Category 7, both reliably positive). Economic "
        "conservatism concentrates at the other end, with a single reliable contrast of about 29 "
        "percent lower odds at Category 7 and the rest of the scale near zero, indicating a pull "
        "away from the most developed, chef-style end rather than a general tilt.",
    ),
    (
        "Formal education traces",
        "Formal education traces the same top-heavy profile as social conservatism, with reliably "
        "positive contrasts at Category 6 (about 35 percent) and Category 7 (about 42 percent) "
        "and near-zero estimates in the middle and domestic categories; educated respondents move "
        "toward the chef pole and leave the elder end untouched. Parental education is nearly flat "
        "across the scale, save for a single reliable contrast of about 12 percent at Category 5. "
        "Childhood arts engagement is reliably negative at just one point, about 13 percent lower "
        "at Category 5, with no chef-pole contrast at all, so the credential and the childhood "
        "disposition do not share a location on the scale.",
    ),
    (
        "The two high-status practices",
        "The two high-status practices do not move respondents the same way. Highbrow arts "
        "attendance subtracts from the two elder categories by about 36 percent, as reliably as "
        "it adds at Category 5 (about 56 percent) and Category 6 (about 39 percent), and leaves "
        "the chef pole at about 20 percent, not enough to be reliable. Fine dining is one-sided, "
        "from about 17 percent higher odds at Category 5 to about 89 percent at Category 7, with "
        "no elder-pole contrast at all, so an average over the six boundaries flattens a profile "
        "the two practices do not share. Fast food has no reliable contrast except about 24 "
        "percent higher odds at Category 7, and even there the effect is reliable in only some "
        "specifications.",
    ),
    (
        "The exotic-authentic disposition is reliable",
        "The exotic-authentic disposition is reliable across the domestic categories and reverses "
        "at the extreme, with higher odds at Category 1 (about 52 percent), 36 percent at "
        "Category 2, and 24 percent at Category 3, followed by about 20 percent lower odds at "
        "Category 7. Preferences for the authentic therefore pull ratings toward the elder end "
        "everywhere the scale names it and away from the developed end, consistent with H8. The "
        "familiar and comfort preference has an unreliable chef-pole estimate and its largest "
        "positive contrast, about 21 percent, at the elder end, so it does not simply mirror the "
        "authentic disposition. The light and rich preferences add at the elder categories (about "
        "39 and 36 percent at Category 1), lose any reliable contrast for the rich preference at "
        "Category 5, and return at Category 7 at about 20 percent each.",
    ),
    (
        "Social conservatism is reliably positive",
        "Social conservatism is reliably positive in thirteen of the fifteen cuisines. French is "
        "the one cuisine where the effect has no reliable form at all (about two percent), "
        "Japanese is close behind at about eight percent with an interval that includes zero, and "
        "Swedish, at about 14 percent, is the smallest effect that clears the standard. The six "
        "subaltern cuisines average the steepest slopes, led by Native American (about 33 "
        "percent), Pakistani (about 24 percent), Jamaican (about 22 percent), and Mexican (about "
        "20 percent), with Ethiopian and Nigerian close behind, while the consecrated tier "
        "averages about eight percent. A direct contrast on the posterior draws confirms that the "
        "Subaltern-minus-Consecrated difference is reliably positive, about 13 percent, so social "
        "conservatism is steeper at the elder pole than at the chef pole, consistent with H9. "
        "Economic conservatism shows no such pattern, with no reliable effect in any tier.",
    ),
    (
        "Education is reliably positive",
        "Education is reliably positive in twelve of the fifteen cuisines and, unlike social "
        "conservatism, does not sort by tier, with the subaltern and consecrated cuisines "
        "averaging about the same slope, a difference the posterior draws cannot distinguish from "
        "zero. The steepest slope is Native American (about 20 percent), and the next-largest are "
        "Mexican, Italian, and Swedish (about 13 to 15 percent), which spread across all three "
        "tiers. Neither parental education nor childhood arts engagement is reliable in any "
        "cuisine.",
    ),
    (
        "Highbrow arts attendance is reliably positive",
        "Highbrow arts attendance is reliably positive in eleven cuisines, led by Native American "
        "(about 29 percent), Italian (about 23 percent), and Mexican (about 21 percent), while "
        "fine dining is positive in twelve, led by Native American (about 20 percent) and Mexican "
        "(about 19 percent). The two practices disagree at the top of the hierarchy, where Swedish, "
        "Korean, Vietnamese, and Peruvian fall between Italian and the Mexican slopes, and fine "
        "dining keeps French, Japanese, and Moroccan at zero. The exotic-authentic disposition is "
        "negative in every cuisine, with the strongest negative slopes in Nigerian (about 15 "
        "percent lower odds), Peruvian (about 13 percent), Moroccan (about 12 percent), and "
        "Ethiopian (about 14 percent), the traditions the location model already places nearest "
        "the elder end. The familiar disposition is reliable in no cuisine.",
    ),
    (
        "Cosmopolitan capital is positive",
        "Cosmopolitan capital is positive nearly everywhere and larger in the periphery than at "
        "the center, reaching about ten percent for network diversity and about seven percent for "
        "the global-identity item in the Native American case. The network measure is positive and "
        "reliable in the subaltern tier and unresolved in the consecrated one, and the "
        "global-identity item follows it at about half the size, so neither measure clears the "
        "standard in more than one cuisine (only the Native American slope for the global-identity "
        "item does). The cuisine-specific effects therefore remain small relative to their own "
        "spread even where the pooled answer is reliably positive.",
    ),
]


def main(live, out):
    d = docx.Document(live)
    paras = list(d.paragraphs)
    idx = []
    for anchor, _ in SLOTS:
        pat = re.compile(r"(?<![A-Za-z])" + re.escape(anchor))
        hits = [i for i, p in enumerate(paras) if pat.search(p.text)]
        if len(hits) != 1:
            raise SystemExit(f"anchor {anchor!r}: {len(hits)} hits")
        idx.append(hits[0])
    if idx != sorted(idx):
        raise SystemExit(f"anchors out of document order: {idx}")
    for (anchor, text), i in zip(SLOTS, idx):
        p = paras[i]
        runs = p.runs
        if not runs:
            raise SystemExit(f"no runs in paragraph {anchor!r}")
        first = runs[0]
        for t in first._element.findall(qn("w:t")):
            first._element.remove(t)
        w_t = first._element.makeelement(qn("w:t"), {})
        w_t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        w_t.text = text
        first._element.append(w_t)
        for r in runs[1:]:
            r._element.getparent().remove(r._element)
    d.save(out)
    print(f"replaced {len(SLOTS)} paragraphs at {idx}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
