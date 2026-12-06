#!/usr/bin/env python3
"""Install the accepted Results prose (and the two wording fixes it carries) into
the live manuscript docx.

    python3 scripts/install_results_prose.py LIVE.docx OUT.docx

The Results region runs from the H1 "Results" to the H1 "DISCUSSION", found by their
text. Within it, each slot is located by its opening words (ANCHORS below), never by a
paragraph index, so front-matter growth, a new figure, or a re-pasted paragraph cannot
silently shift an edit onto the wrong paragraph. Anchors must be unique within the
region; the script asserts that. If a paragraph is rewritten such that its opening words
change, update the matching ANCHORS entry. The script
asserts the known opening words of the first and last Results prose paragraphs so a
misaligned index file fails loudly instead of overwriting the wrong paragraph.

Text is written into the paragraph's first w:t element (run properties preserved,
remaining text nodes cleared). Nothing else in the document is touched.
"""
import sys
import zipfile
from xml.etree import ElementTree as ET

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

RESULTS_H1 = "Results"
DISCUSSION_H1 = "DISCUSSION"


def P(text):
    return " ".join(text.split())


SLOTS = {
    # R1 Analytic Strategy and Model Selection
    0: P("""We evaluate predictive fit across the eighteen specifications using the Widely Applicable
    Information Criterion (Watanabe 2010), computed with the loo package (Vehtari et al. 2017), where
    lower values indicate better expected predictive accuracy for new cuisine ratings. Letting
    predictors act differently at each category improves fit in every domain, which indicates that
    respondents who differ in cultural capital, cosmopolitanism, food taste, and network diversity do
    not treat the boundaries between adjacent categories as interchangeable. Allowing those effects to
    vary across cuisines improves fit further, meaning a given disposition operates differently
    depending on the culinary tradition. The omnibus model that estimates all mechanisms together fits
    best—roughly 1,376 WAIC points below the strict baseline—and adding cuisine-specific slopes buys
    another 377 points (Table 2, Figure 1)."""),
    1: P("""Because the relaxed threshold outperforms the strict one, we report the category-by-category
    estimates as our primary results. Cuisine heterogeneity is also large enough to warrant separate
    treatment, so we present the mechanisms twice, first pooled across cuisines and then with each
    tradition allowed its own slope. Where a quantity has multiple defensible estimates across the
    eighteen specifications, we report the range it traces across the matrix (Raudenbush 1993) rather
    than a single point. To construct that range, we average a predictor's six category-specific effects
    within each model and then summarize those averages across the eighteen specifications. We treat a
    direction as reliable when at least 95 percent of the posterior mass falls on one side (the same
    standard that governs the credibility shading in the figures and the reliability counts in
    Table 3; this is a Bayesian quantity, not a sampling p-value). A claim is reported only where it
    holds consistently across the specification matrix and meets that threshold."""),
    # R2 Baseline Geography
    2: P("""Held at their sample means, the fifteen cuisines do not occupy one position on the scale.
    Across all eighteen specifications, they sort into three tiers that track their standing in the
    historical hierarchy of culinary consecration (Bourdieu 1984; Baumann 2022) (Figure 2)."""),
    3: P("""At the professional-chef pole are the consecrated haute cuisines. French cuisine is most
    likely to be rated near the chef pole, with roughly a hundred percent higher odds of a one-category
    move toward the chef than in an average tradition; the odds are about a third higher for Japanese
    cuisine and about a fifth higher for Swedish, reliably in each case. At the opposite end are the
    subaltern traditions, Native American (about a quarter lower odds of a move toward the chef),
    Nigerian and Jamaican (about a fifth lower), and Ethiopian, Mexican, and Pakistani (about a sixth
    lower in each case). All six are reliably negative, with the traditions most distant from Western
    haute cuisine—Native American, Nigerian, and Jamaican—closest to the elder pole. Six traditions
    (Korean, Italian, Vietnamese, Peruvian, Moroccan, and Lebanese) are rated near the neutral midpoint
    and resolve toward neither pole. This ordering is consistent across the specifications."""),
    4: P("""Consistent with the Cuisine Consecration Hierarchy Hypothesis (H1), the elder-versus-chef
    scale is socially saturated rather than neutral, tracking a culinary hierarchy that long predates
    the survey (Bourdieu 1984; Leschziner 2015; Johnston and Baumann 2010). The boundaries between tiers
    are not equally sharp, however, with three cuisines at the chef pole, six at the elder pole, and six
    unresolved in the middle. Any pooled estimate for a mechanism therefore averages over cuisines that
    the baseline places at opposite ends of the scale, describing the on-balance effect rather than what
    happens in the French or Nigerian kitchen."""),
    # R3 Core Mechanisms
    5: P("""The pooled estimates average each predictor's six category-specific effects within a model
    and then summarize those readings across the eighteen specifications. We report the median across
    the eighteen as the change in the odds of a one-category move toward the chef for a one-unit change
    in the predictor, read as an average across the boundaries (the six category-specific estimates are
    not constrained to agree). A direction counts as reliable when at least 95 percent of the posterior
    mass falls on one side, and we note where an estimate meets that standard in every
    specification."""),
    6: P("""Across all eighteen specifications, social conservatives are more likely to place cuisines
    toward the chef pole (by about 16 percent higher odds per standard deviation), whereas economic
    conservatism has no reliable effect. The two axes do not, however, separate the same way at every
    point on the scale. At the boundary between the two elder categories, economic conservatives are
    more likely than social conservatives to choose the more traditional option, with about 12 percent
    higher odds of a move toward the chef; at the boundary into the chef pole the pattern reverses, with
    social conservatives at about 60 percent higher odds in that direction and economic conservatives at
    about 26 percent lower odds. At the four central boundaries, neither axis clears the standard, and
    the direct contrast between the axes reverses: social conservatism minus economic conservatism is
    reliably negative where the two elder categories meet, indistinguishable from zero across the
    middle, and reliably positive at the two boundaries into the chef pole (Figure 4). Collapsed into a
    single coefficient across the six boundaries, the contrast between the axes is positive, which
    obscures the opposing movement at the elder end. According to the differentiation hypothesis (H2),
    the fiscal axis should be the one that matters; instead the effect is on the symbolic axis, and the
    two axes diverge only where judgments fall between the high-chef categories and their neighbors
    (Chan 2019; Rawlings 2023)."""),
    7: P("""Respondents with more formal education are more likely to rate cuisines toward the chef pole
    (about 10 percent higher odds per standard deviation), though the estimate is reliable in some
    specifications and not in others (the eighteen-model median is about 10 percent, but the range
    straddles the threshold). By contrast, respondents whose parents or guardians engaged them with the
    arts more frequently during childhood have about five percent lower odds of a move toward the chef,
    a reliably negative effect. Those two estimates are of similar order but opposite in direction,
    consistent with H4 (Bourdieu 1984; Lizardo 2018). People in higher-income households are no more
    likely to choose categories near the chef pole than the elder pole, and neither are respondents
    with more parental education—two null results that bear on H6, which expects material and parental
    capital to leave the authenticity judgment unchanged."""),
    8: P("""People who attend highbrow arts events and those who frequent fine-dining restaurants are both
    more likely than others to rate cuisines toward the chef pole, with odds about 12 percent higher in
    each case. Both effects are reliably positive and similar in size (the two coefficients are not
    statistically distinguishable). People who eat fast food frequently, the counterpart practice at the
    low end of the status scale, show about four percent higher odds of a move toward the chef, with the
    interval including zero in every specification (H7)."""),
    9: P("""The taste dispositions array themselves along the authenticity continuum rather than around
    it. Respondents who prefer the exotic and the authentic have about 10 percent lower odds of a move
    toward the chef pole, a reliably negative effect that aligns with the authentic and the
    conventional naming opposed positions on the scale (H8). Those who prefer the familiar, the light,
    and the rich show no reliable effect."""),
    10: P("""Both measures of cosmopolitanism point in the same direction. Respondents with more diverse
    discussion networks have about five percent higher odds of rating cuisines toward the chef pole, a
    reliably positive effect. Respondents who report that the whole globe influences their identity have
    about three and a half percent higher odds of rating cuisines toward the chef pole, though that
    estimate is reliable in fewer specifications (H5)."""),
    11: P("""Respondents' sociodemographic characteristics relate to the authenticity judgment in the
    expected directions. Women have about 16 percent lower odds than men of rating cuisines toward the
    chef pole, and older respondents have lower odds of the same, by about five percent per standard
    deviation of age; both effects are reliably negative. Respondents who identify as mixed White rate
    about 23 percent lower than White respondents, while the Black, Hispanic, Asian, and Native American
    coefficients show no reliable effect. No hypothesis concerns these variables; the models include
    them as controls."""),
    # R4 Midpoint Contrasts
    12: P("""An average over the six boundaries can hide where on the scale a predictor does its work,
    since a coefficient that is positive at every boundary and one that is large at the chef pole and
    near zero elsewhere both read as a single pooled number. To locate the push, we contrast each
    category against the midpoint, Category 4 ("Equal / One is not better than the other"), and report
    the change in the odds of a rating at that category relative to the midpoint. A positive contrast
    means the predictor moves ratings toward that category and away from the midpoint; the panels below
    give the five domains in turn (Figure 5, panels a through e)."""),
    13: P("""Social conservatism concentrates its effect at the top of the scale, rising monotonically
    toward the professional-chef pole (about 51 percent higher odds at Category 6 and about 155 percent
    at Category 7, both reliably positive). Economic conservatism concentrates at the other end, with a
    single reliable contrast of about 29 percent lower odds at Category 7 and the rest of the scale near
    zero, indicating a pull away from the most developed, chef-style end rather than a general
    tilt."""),
    14: P("""Formal education traces the same top-heavy profile as social conservatism, with reliably
    positive contrasts at Category 6 (about 35 percent) and Category 7 (about 42 percent) and near-zero
    estimates in the middle and domestic categories; educated respondents move toward the chef pole and
    leave the elder end untouched. Parental education is nearly flat across the scale, save for a single
    reliable contrast of about 12 percent at Category 5. Childhood arts engagement is reliably negative
    at just one point—about 13 percent lower at Category 5—with no chef-pole contrast at all, placing
    the credential and the childhood disposition in different regions of the scale."""),
    15: P("""The two high-status practices do not operate in only one direction. Highbrow arts attendance
    is associated with about 36 percent lower odds at Category 2 and about 56 percent higher odds at
    Category 5, reliable at both ends. Fine dining is monotone, roughly doubling the odds at Category 7
    (about 89 percent higher). Fast food eating has no reliable contrast except about 24 percent higher
    odds at Category 7, and even there the effect is reliable in only some specifications."""),
    16: P("""The exotic-authentic disposition is reliable across the domestic categories and reverses at
    the extreme, with higher odds at Category 1 (about 52 percent), Category 2 (about 36 percent), and
    Category 3 (about 24 percent), followed by about 20 percent lower odds at Category 7. Respondents who
    prefer the authentic thus move toward the elder pole and away from the developed one, while the
    familiar, light, and rich dispositions show no reliable contrast at any category."""),
    17: P("""Network diversity runs toward the chef pole and barely touches the domestic extreme, with
    reliably higher odds at Category 7 (about 26 percent) and lower odds at Category 3 (about 12
    percent). The global-identity item shows no reliable contrast at any category, the chef-pole
    estimate included."""),
    # R5 Cuisine Slopes
    18: P("""The pooled ranges and midpoint contrasts both describe an average pull, and neither shows
    whether that pull holds in every tradition. We read a cuisine's slope as a net effect—the
    predictor's overall coefficient plus the cuisine-specific adjustment the model estimates (since the
    adjustment is a deviation from the pooled value, the two are added rather than read
    separately)—and group the fifteen slopes into the three baseline tiers. Where a slope's interval
    excludes zero, we call the cuisine-specific effect reliable; where it includes zero, the cuisine's
    value does not differ from the pooled one."""),
    19: P("""Social conservatism is reliably positive in thirteen of the fifteen cuisines, with French
    and Japanese the exceptions (the French interval includes zero, and the Japanese estimate is just
    outside the standard). The subaltern tier shows the steepest slopes—led by Native American (about 33
    percent), Pakistani (about 24 percent), Jamaican (about 22 percent), and Mexican (about 22 percent),
    with Nigerian and Ethiopian close behind—while the consecrated tier shows the smallest (French at
    about two percent, Japanese at about eight). A direct contrast confirms that the difference between
    the subaltern and consecrated slopes is reliably positive, so social conservatism is steeper at the
    elder pole than at the chef pole, consistent with H9. Economic conservatism shows no such pattern,
    with no reliable effect in any tier."""),
    20: P("""Education is reliably positive in twelve of the fifteen cuisines, and its largest slopes
    again appear in the subaltern tier—among them Native American (about 20 percent), Mexican (about 15
    percent), Italian (about 15 percent), and Swedish (about 14 percent), with French and Japanese at
    about ten percent each. The tier ordering is weaker than for social conservatism, and neither
    parental education nor childhood arts engagement is reliable in any cuisine."""),
    21: P("""Highbrow arts attendance is reliably positive in eleven cuisines, led by Native American
    (about 29 percent), Italian (about 23 percent), and Mexican (about 21 percent), while fine dining is
    reliably positive in twelve, led by Native American (about 20 percent) and Mexican (about 19
    percent); for both practices, the French and Japanese intervals include zero. The exotic-authentic
    disposition is reliably negative, with its sharpest slopes in the periphery—Nigerian (about 13
    percent lower), Peruvian (about 13 percent), Moroccan (about 12 percent), and Ethiopian (about 12
    percent)—pulling respondents who prefer the authentic most strongly toward the elder pole where the
    cuisine is already near it. The familiar disposition is reliable in no cuisine."""),
    22: P("""Cosmopolitan capital is positive nearly everywhere and larger in the periphery than at the
    center, reaching about ten percent for network diversity and about seven percent for the
    global-identity item in the Native American case. Neither measure clears the reliability standard in
    more than one cuisine, so the cuisine-specific effects remain small relative to their spread even
    where the pooled estimate is reliably positive (only the Native American slope for the
    global-identity item is reliable)."""),
    # R6 Consensus and Contestation
    23: P("""The results so far describe where respondents place a cuisine on the scale. A second
    quantity describes how much they agree about it, since a tight cluster of ratings marks a cuisine
    whose meaning is settled and a wide spread marks one that is contested (Desoucey 2016). This is the
    discrimination component of the location-scale model, estimated from the same demographic and
    ideological predictors and read as an effect on agreement rather than on orientation. Adding this
    component improves fit by more than 1,650 points over the location-only model, and letting it vary
    by cuisine improves fit further, which is why the cuisine-level results appear alongside the pooled
    ones."""),
    24: P("""The cuisines that command the most agreement are the ones the location results place at the
    elder pole. Ethiopian, Pakistani, Lebanese, Nigerian, and Peruvian all have reliably positive
    agreement estimates (Ethiopian the largest, at about 0.54), with Moroccan and Vietnamese close
    behind. The cuisines whose meaning is most contested are the consecrated ones, with Italian and
    French the most dispersed (at about −1.10 and −0.98), followed by Japanese, Native American, and
    Mexican. Agreement thus runs roughly inversely to location; the cuisines the scale treats as most
    developed are the ones respondents describe least consistently (Figure 7)."""),
    25: P("""Read together, the two dimensions sort the cuisines into distinct regions (Figure 9). The
    domestic, high-agreement corner holds Ethiopian, Pakistani, and Nigerian—cuisines located at the
    elder pole that command wide agreement about what they are. The developed, low-agreement corner
    holds French, Japanese, and Italian—cuisines located at the chef pole that attract the most dispersed
    ratings. The elder, contested corner holds Native American and Mexican, which are rated at the
    subaltern end but described inconsistently, while the remaining traditions are near the center of
    both dimensions."""),
    26: P("""Social conservatism is the strongest source of dispersion in the sample, reducing agreement
    by about 27 percent per standard deviation. Education lowers agreement by about 10 percent,
    reliably, whereas economic conservatism runs the other way, increasing agreement by about 27
    percent. Parental education has a small positive association that is reliable in some specifications
    but not in others, and childhood arts engagement has no reliable effect."""),
    27: P("""Agreement is lower among social conservatives in all fifteen cuisines, with medians ranging from about 22 percent lower in Mexican to about 39 percent lower in Native American and the rest clustering near 25 percent lower. Agreement is higher among economic conservatives in all fifteen within a narrow band, about 16 to 19 percent higher. Education shows the most variation across cuisines, with reliable declines in eight traditions and the sharpest in Native American and Peruvian, where the effect is roughly two to two and a half times its global size (Figure 8)."""),
    28: P("""Taken together, the two dimensions separate the cuisines along lines that the location
    hierarchy alone would not predict; the cuisines placed highest on the scale are also the ones whose
    meaning is least settled (Figure 9)."""),
}

# Opening words of each Results prose slot, in document order. SLOTS is keyed by
# position in this list. Must match scripts/verify_manuscript.py :: SLOT_ANCHORS.
ANCHORS = [
    "We evaluate predictive fit",
    "Because the relaxed threshold",
    "Held at their sample means",
    "At the professional-chef pole",
    "Consistent with the Cuisine Consecration",
    "The tables combine the six boundary-specific estimates",
    "Across all eighteen specifications",
    "Respondents with more formal education",
    "People who attend highbrow arts",
    "Respondents who prefer the exotic and the authentic",
    "Both measures of cosmopolitanism",
    "Respondents\u2019 sociodemographic characteristics",
    "Averages across the six boundaries",
    "Social conservatism concentrates",
    "Formal education traces",
    "The two high-status practices",
    "The exotic-authentic disposition",
    "Network diversity runs",
    "The pooled ranges and midpoint contrasts",
    "Social conservatism is reliably positive",
    "Education is reliably positive",
    "Highbrow arts attendance is reliably positive",
    "Cosmopolitan capital is positive nearly",
    "The results so far describe",
    "The cuisines that command the most",
    "Read together, the two dimensions",
    "Social conservatism is the strongest",
    "Social conservatism reduces agreement",
    "Taken together, the two dimensions",
]

ALSO = [
    # H5 hypothesis: the odds construction, applied consistently with the Results.
    ("should rate cuisines toward the professional-chef pole regardless of where the baseline "
     "places the cuisine",
     "should be more likely to rate cuisines toward the professional-chef pole regardless of "
     "where the baseline places the cuisine"),
    # H7 hypothesis: the banned "raise the odds" construction.
    ("should both raise the odds of a rating toward the chef pole",
     "should both be associated with higher odds of a rating toward the chef pole"),
    # Heading: a finding-question where the other Results H2s are flat labels.
    ("Does the Mechanism Vary across the Consecration Hierarchy?",
     "Mechanisms across the Consecration Hierarchy"),
]


def ptext(p):
    return "".join(t.text or "" for t in p.iter(f"{{{W}}}t"))


def set_text(p, text):
    runs = p.findall(f"{{{W}}}r")
    targets = [t for r in runs for t in r.findall(f"{{{W}}}t")]
    if not targets:
        raise RuntimeError("paragraph has no w:t element: " + ptext(p)[:60])
    targets[0].text = text
    targets[0].set(XML_SPACE, "preserve")
    for t in targets[1:]:
        t.text = ""
    for r in runs[1:]:
        p.remove(r)


def main(src, out):
    zin = zipfile.ZipFile(src)
    root = ET.fromstring(zin.read("word/document.xml"))
    parent = {child: el for el in root.iter() for child in el}
    body = root.find(f"{{{W}}}body")
    ps = list(body.iter(f"{{{W}}}p"))

    def is_prose(el):
        # Body-level paragraph only: skip paragraphs nested inside table cells and the
        # textbox paragraphs that sit inside drawings (captions and image alt text).
        par = parent.get(el)
        while par is not None:
            if par.tag in (f"{{{W}}}tbl", f"{{{W}}}txbxContent"):
                return False
            par = parent.get(par)
        if not ptext(el).strip():
            return False  # image paragraphs and blank spacers
        style = el.find(f"./{{{W}}}pPr/{{{W}}}pStyle")
        return style is None or style.get(f"{{{W}}}val") in ("Normal", "normal")

    def find_unique(text, label):
        hits = [i for i, p in enumerate(ps) if ptext(p).strip() == text]
        if len(hits) != 1:
            raise SystemExit(f"expected exactly one paragraph '{text}', found {len(hits)} ({label})")
        return hits[0]

    start = find_unique(RESULTS_H1, "Results heading")
    end = find_unique(DISCUSSION_H1, "DISCUSSION heading")
    assert end > start, "DISCUSSION precedes Results"

    # Resolve every slot by its opening words inside the region, then require them to
    # appear in the order ANCHORS lists, each exactly once.
    prose_idx = []
    for anchor in ANCHORS:
        hits = [i for i in range(start, end)
                if is_prose(ps[i]) and ptext(ps[i]).startswith(anchor)
                and not ptext(ps[i]).startswith(("Table ", "Figure ", "Panel "))]
        if len(hits) != 1:
            raise SystemExit(f"anchor '{anchor}' matched {len(hits)} paragraphs in Results; "
                             "each slot anchor must be unique and present")
        prose_idx.append(hits[0])
    if prose_idx != sorted(prose_idx):
        raise SystemExit("slot anchors resolve out of document order: " + str(prose_idx))
    assert len(prose_idx) == len(SLOTS), (len(prose_idx), len(SLOTS))

    for slot, text in SLOTS.items():
        current = ptext(ps[prose_idx[slot]])
        assert not current.startswith(("Table", "Figure", "Panel")), (slot, current[:50])
        set_text(ps[prose_idx[slot]], text)

    changed = 0
    for p in ps:
        for old, new in ALSO:
            for t in p.iter(f"{{{W}}}t"):
                if t.text and old in t.text:
                    t.text = t.text.replace(old, new)
                    t.set(XML_SPACE, "preserve")
                    changed += 1
    print("secondary replacements:", changed, "of", len(ALSO))

    xml = ET.tostring(root, encoding="UTF-8", xml_declaration=True)
    zout = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "word/document.xml":
            data = xml
        zout.writestr(item, data)
    zout.close()

    # Verify: re-read, confirm each slot opens on its anchor, and list any paragraph
    # changed outside the slots.
    r2 = ET.fromstring(zipfile.ZipFile(out).read("word/document.xml"))
    ps2 = list(r2.find(f"{{{W}}}body").iter(f"{{{W}}}p"))
    assert len(ps2) == len(ps), (len(ps2), len(ps))
    for slot, text in SLOTS.items():
        got = ptext(ps2[prose_idx[slot]])
        assert got == text, f"slot {slot} mismatch:\n{got[:120]}\n{text[:120]}"
    moved = [i for i in range(len(ps)) if i not in prose_idx and ptext(ps[i]) != ptext(ps2[i])]
    print("slots written:", len(SLOTS), "| changed outside Results slots:", len(moved))
    for i in moved:
        print("   changed:", i, ptext(ps2[i])[:80])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
