"""Install the corrected R4 subsection (instrument paragraphs and all five blocks).

Usage: python3 scripts/install_r4_instrument.py LIVE.docx OUT.docx

Every slot is located by its opening words (startswith), must match exactly one
paragraph, and must appear in document order. Text is written into runs[0]'s first
w:t with the run's formatting preserved; the remaining runs are dropped so no stale
formatting survives. Images, captions, and tables are never touched.

Numbers trace to cache/region_relative_summary.csv (region shares) and
cache/social_economic_contrast_*.csv (boundary contrast); see the evidence log.
"""
import sys

import docx
from docx.oxml.ns import qn

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

R4_INTRO = (
    "A pooled estimate is a sum of six steps, and that sum is the same whether the changes it aggregates are at one end of the scale or at both. We group the seven categories into three regions, the elder pole (Categories 1 and 2), the middle (3, 4, and 5), and the chef pole (6 and 7), and for each predictor we report the change in each region's share of ratings relative to its base share when the predictor is set one standard deviation above its mean (Figure 4). The reference respondent behind those shares has the mean of every continuous predictor, the reference level of every categorical one, and population values for the random effects. About 35 percent of that respondent's predicted ratings are at the elder pole, 58 percent in the middle, and 8 percent at the chef pole, so the same percentage change moves fewer ratings at the chef end than at the elder end. A second set of estimates gives the odds of a move between each pair of adjacent categories, and it shows where in the sequence the change is concentrated when the region shares offset one another (Figure 5)."
)

R4_RELIABILITY = (
    "The reliability of a region estimate comes from the set of models behind it. We take the "
    "median of the specification medians as the point estimate and treat a region as reliable "
    "when every specification's median is on the same side of zero, which is ten fits for the "
    "ideology, capital, and income measures and four for the dining practices, taste "
    "dispositions, and cosmopolitan measures, since the base models carry no terms for the "
    "three latter domains. The interval around each point is the range of those medians, so it "
    "measures how much the estimate depends on the specification rather than the uncertainty of "
    "a single fit. Thirty-nine of the forty-five region-by-predictor combinations are reliable, "
    "twenty positive and nineteen negative, and five of the six that are not are in the middle "
    "region, where a move from either side of the scale ends near the same place without "
    "committing the rating to a pole."
)

R4_IDEOLOGY = (
    "Social conservatives are far more likely to rate a cuisine as a developed, chef-prepared "
    "dish, with about 77 percent more of their ratings in the chef region than at the mean and "
    "the elder and middle regions giving up about 12 and 4 percent. Economic conservatives are "
    "about 7 percent less likely to rate a cuisine toward the chef pole and about 5 percent less "
    "likely to rate toward the elder pole, with their middle-region ratings up by about 4 "
    "percent (Figure 4). They rate away from both poles and toward the middle, which is "
    "consistent with the Ideological Polarization Hypothesis (H2), and their loss at the chef "
    "pole is the absence of an economic axis that the Ideological Asymmetry Hypothesis (H3) "
    "expects. The boundary estimates put the two axes at opposite ends of the scale, with "
    "social conservatives about 22 percent less likely than economic conservatives to take a "
    "step toward the chef at the elder end and about 120 percent more likely at the chef end, "
    "the largest difference between the two groups anywhere on the scale (Figure 5). In the "
    "steps between the two ends the groups do not differ reliably, so the two axes work at "
    "opposite ends of the scale rather than one axis working everywhere and the other nowhere "
    "(Chan 2019; Rawlings 2023)."
)

R4_CAPITAL = (
    "People with more formal education are about 36 percent more likely to rate a cuisine as a "
    "chef-developed dish and about 14 percent less likely to rate it as a traditional, "
    "elder-made one, a transfer between the poles, with their middle-region share near its base level. "
    "Respondents whose parents attended more school are about 10 percent less likely to rate "
    "toward the chef pole and about 3 percent more likely to rate toward the elder pole, a real "
    "transfer between the ends but a small one. Those whose parents or guardians engaged them "
    "with the arts more frequently during childhood are about 16 percent less likely to rate "
    "toward the chef pole, about 9 percent more likely to rate toward the elder pole, and about "
    "3 percent less likely to rate in the middle. Both childhood measures point the way the "
    "credential does, and neither comes close to its size. People in higher-income households "
    "are about 8 percent more likely to rate a cuisine as a chef-developed dish and about 4 "
    "percent less likely to rate it as a traditional, elder-made one."
)

R4_PRACTICES = (
    "People who attend highbrow arts events more often are about 32 percent less likely to rate a cuisine as a traditional, elder-made dish, the largest elder-pole move in the analysis, and about 14 percent more likely to rate it in the middle and about 39 percent more likely to rate it toward the chef pole. Those who dine at fancy restaurants more often are about 57 percent more likely to rate toward the chef pole, the largest chef-pole move, and about 11 percent less likely to rate toward the elder pole. People who eat fast food more often show the same pair of directions much more weakly, about 13 percent more likely at the chef pole and about 5 percent less likely at the elder pole, with the middle unresolved. Arts attenders are about 55 percent more likely to move from leaning toward the traditional preparation to leaning toward the middle, and about 58 percent more likely to move from the midpoint to leaning toward the chef, while at the two steps nearest the chef preparation they are about 13 and 16 percent less likely to move closer to it, so the movement is away from the traditional end and stops short of the chef end. Frequent fine dining points the other way at the chef end, making a step toward the chef preparation about 17 to 32 percent more likely from the midpoint onward, but people who dine out frequently show no such difference at the traditional end. People who eat fast food more often differ at only one step, the last, where they are about 17 to 19 percent more likely to move into the chef preparation, a difference that holds across every practice specification (H7)."
)

R4_TASTE = (
    "Respondents who prefer the exotic and the authentic are about 20 percent more likely to "
    "rate a cuisine as a traditional, elder-made dish, about 9 percent less likely to rate in "
    "the middle, and about 24 percent less likely to rate toward the chef pole, a pattern that "
    "holds across every specification at all three regions. Those who prefer familiar comfort "
    "foods are about 20 percent more likely to rate toward the chef pole and about 5 percent "
    "more likely to rate toward the elder pole, with a mid-region loss that holds across every "
    "specification, so their effect is concentrated at the two ends. People who prefer light or "
    "rich foods are about 12 and 13 percent more likely to rate toward the elder pole and about "
    "8 percent less likely to rate in the middle, and the two are about 2 and 1 percent more "
    "likely to rate toward the chef pole, a difference at the chef pole that holds in every "
    "specification for the light preference and not for the rich one, whose chef-pole "
    "estimates include zero. The "
    "boundary estimates locate the same contrast. The exotic-authentic preference acts on the "
    "first steps away from the elder pole, making it about 12 percent less likely that a "
    "respondent who endorses the traditional preparation leans toward the chef on the next step, "
    "and about 18 percent less likely that they move from leaning to claiming the midpoint, and "
    "at the far end about 10 percent less likely to take the final step into the chef "
    "preparation. People who prefer familiar comfort foods do not mirror this, about 17 percent "
    "less likely to take the first step away from the traditional preparation but about 47 "
    "percent more likely to take the final step into the chef preparation. The light and rich "
    "preferences follow the familiar one at both ends, about 17 and 19 percent less likely to "
    "take the first step and about 14 and 18 percent more likely to take the last (H8)."
)

R4_COSMO = (
    "People with more diverse friendship networks are about 24 percent more likely to rate a "
    "cuisine toward the chef pole, and neither their elder- nor their middle-region share "
    "differs reliably across the four specifications. People who report that the whole globe "
    "influences their identity are about 12 percent more likely to rate toward the chef pole, "
    "about 2 percent more likely to rate in the middle, and about 6 percent less likely to rate "
    "toward the elder pole. Both measures of cosmopolitanism point toward the chef pole, and "
    "neither shows a reliable loss at the elder end."
)

SLOTS = [
    (("A pooled estimate is a sum of six steps",
      "A pooled coefficient is a sum of six steps"), R4_INTRO),
    (("The reliability of a region estimate comes from",
      "We read reliability across the relaxed specifications"), R4_RELIABILITY),
    (("Social conservatives are far more likely to rate a cuisine as a developed",), R4_IDEOLOGY),
    (("People with more formal education are about 36 percent",), R4_CAPITAL),
    (("People who attend highbrow arts events more often are about 32 percent",), R4_PRACTICES),
    (("Respondents who prefer the exotic and the authentic are about 20 percent",), R4_TASTE),
    (("People with more diverse friendship networks are about 24 percent",), R4_COSMO),
]


def curly(text):
    return text.replace("'", "\u2019")


def set_text(p, text):
    """Replace p's text, writing it into runs[0] and dropping the other runs.

    Safe only where the paragraph carries no run-level font (Courier for a code
    token); main() refuses any slot whose runs are not uniform in that respect.
    """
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


def region(paras, start_text, end_text):
    """Paragraph indices from the heading that starts with start_text up to (not
    including) the next paragraph that starts with end_text."""
    s = [i for i, p in enumerate(paras) if p.text.strip().startswith(start_text)]
    if len(s) != 1:
        raise SystemExit(f"region start {start_text!r}: {len(s)} hits")
    e = [i for i, p in enumerate(paras) if i > s[0] and p.text.strip().startswith(end_text)]
    if not e:
        raise SystemExit(f"region end {end_text!r}: not found")
    return range(s[0], e[0])


def main(live, out):
    d = docx.Document(live)
    paras = list(d.paragraphs)

    # The R4 subsection runs from its H2 to the R5 H2. Anchors are resolved inside
    # that window only: the R3 cosmopolitan block shares opening words with R4's.
    window = region(paras, "Where on the Scale the Mechanisms Operate",
                    "Mechanisms across the Consecration Hierarchy")
    lo, hi = window.start, window.stop
    # Each slot is located by one of its aliases; the first alias that matches exactly
    # one paragraph inside R4 wins. Aliases exist so a re-run against a document that
    # already carries the current text resolves the same slot.
    idx = []
    for aliases, _ in SLOTS:
        hits = []
        for anchor in aliases:
            hits = [i for i in range(lo, hi) if paras[i].text.strip().startswith(anchor)]
            if len(hits) == 1:
                break
            if len(hits) > 1:
                raise SystemExit(f"alias {anchor!r}: {len(hits)} hits in R4")
        if len(hits) != 1:
            raise SystemExit(f"no alias resolved for slot {aliases[0]!r}")
        idx.append(hits[0])
    if idx != sorted(idx):
        raise SystemExit(f"anchors out of order: {idx}")

    for (aliases, text), i in zip(SLOTS, idx):
        anchor = aliases[0]
        p = paras[i]
        for r in p.runs:
            rp = r._element.rPr
            if rp is not None and rp.find(qn("w:rFonts")) is not None:
                raise SystemExit(f"slot {anchor!r} carries a run-level font; refusing")
        set_text(p, curly(text))

    # Read back before saving: verify against disk, not against the in-memory write.
    d.save(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
    chk = docx.Document(sys.argv[2]).paragraphs
    window = region(chk, "Where on the Scale the Mechanisms Operate",
                    "Mechanisms across the Consecration Hierarchy")
    got = [chk[i].text for i in window]
    for (aliases, text) in SLOTS:
        anchor = aliases[0]
        want = curly(text)
        assert want in got, f"readback mismatch: {anchor!r}"
    print(f"replaced {len(SLOTS)} R4 slots; readback verified")
