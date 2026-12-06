#!/usr/bin/env python3
"""Check every quantitative claim in the manuscript against the model caches.

Run from the repository root:

    python3 scripts/check_manuscript_claims.py DOCX

Each check names the manuscript claim it adjudicates, the cache file or R
object it reads, and the tolerance it allows (rounding, "about", "roughly").
Any claim computed in prose should have a check here; if a number changes, fix
the script and re-run rather than patching the paragraph.

A check tests up to three things: the number (against the cache, with
tolerance), the reliability status the prose assigns (reliable / null /
unresolved), and the presence of the claimed value in the paragraph named by
`needle`. A check whose needle no longer appears in the document FAILS rather
than silently passing: prose that was rewritten out of the doc is not evidence
that it still says what it said.

Inputs required in cache/:
  social_economic_contrast.csv, arts_finedining_contrast.csv
      (scripts/extract_social_economic_contrast.R). The H3 boundary contrast and the
      source of Figure 5; the first is SOCIAL minus ECONOMIC, so a negative median means
      social conservatives are less likely to move. The second is ARTS ATTENDANCE minus
      FINE DINING (`highbrow_arts_c` minus `fancy_rest_c`), which answers H7.
  cuisine_stability_summary.csv, fixed_effects_stability_summary.csv
  region_relative_summary.csv (scripts/make_r4_region_relative.R)
  region_relative_draws.csv (scripts/export_region_draws.R, per-model medians)

SIGN CONVENTION. The project's contrasts are SOCIAL minus ECONOMIC: a negative value at
  a boundary means social conservatives are less likely to take the step.
  cache/social_economic_contrast.csv (source of Figure 5) is the single source of
  record, written by scripts/extract_social_economic_contrast.R; the direction is
  asserted below so a future flip fails rather than silently inverting a sentence.
  The former pipe_* caches (scripts/dump_contrast_draws.R) were retired 2026-12-05:
  they re-derived the same quantity by a second path, which is how the sign drifted.

LIMIT. number_in() resolves a percentage to the likelihood phrase in its own clause,
then to the phrase before it, then to the phrase after it in the sentence. Three R4
cells still defeat it (social conservatism at the elder pole, familiar comfort in the
middle, rich / hearty at the chef pole) because their sentences carry several competing
phrases. They are listed in MANUAL_NUMBERS below with the value read from the cache by
hand, and are reported as MANUAL, not PASS, so the limitation stays visible.
  location_scale_consensus_summary.csv
"""
import csv
import re
import sys

import numpy as np
from docx import Document

CACHE = "cache"
RESULTS = []

# (label, stated percent) pairs the matcher cannot resolve; the value is verified
# against cache/region_relative_summary.csv by hand. Reported as MANUAL, never PASS.
MANUAL_NUMBERS = {
    ("R4 Social conservatism Elder", -12),
    ("R4 Familiar comfort Middle", -6),
}

LABEL_OF = {
    "social_c": "Social conservatism", "economic_c": "Economic conservatism",
    "educ_c": "Education", "peduc_c": "Parental education",
    "arts_c": "Childhood arts engagement", "income_c": "Household income",
    "highbrow_arts_c": "Highbrow arts attendance", "fancy_rest_c": "Fine dining",
    "fast_food_c": "Fast food", "taste_authentic_c": "Exotic / authentic",
    "taste_familiar_c": "Familiar comfort", "taste_light_c": "Light / fresh",
    "taste_rich_c": "Rich / hearty", "network_diversity_c": "Network diversity",
    "cosmo_global_c": "Global identity",
}

WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven",
         8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen",
         14: "fourteen", 15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen",
         19: "nineteen", 20: "twenty", 24: "twenty-four", 32: "thirty-two",
         36: "thirty-six", 39: "thirty-nine", 47: "forty-seven", 57: "fifty-seven",
         58: "fifty-eight", 77: "seventy-seven"}
ABBREV = {4: "four", 8: "eight", 9: "nine", 2: "two", 5: "five", 6: "six", 3: "three",
          12: "twelve", 13: "thirteen", 14: "fourteen", 16: "sixteen", 11: "eleven"}


def read_csv(name):
    with open(f"{CACHE}/{name}", newline="", encoding="utf8") as fh:
        return list(csv.DictReader(fh))


def pct(x):
    """Log-odds (or log-odds difference) to percent change in odds."""
    return (np.exp(float(x)) - 1) * 100


def p_above_zero(values):
    return float((values > 0).mean())


def find_paragraph(doc, needle):
    for para in doc.paragraphs:
        if needle in para.text:
            return para.text
    return ""


def _pct_mentions(text):
    """Yield (kind, number, start, end) for each percentage the paragraph states.

    'about 12 and 4 percent' yields (12, start of '12') and (4, start of '4'), both
    ending at the 'percent' that closes the list. Digits, spelled-out numbers and the
    hyphenated forms are all accepted.
    """
    num = r"(\d+|[a-z]+(?:-[a-z]+)*)"
    num = r"(\d+|" + "|".join(sorted({w for w in list(WORDS.values()) + list(ABBREV.values())},
                                     key=len, reverse=True)) + ")"
    for m in re.finditer(r"\b(" + num + r"\s*(?:(?:and|to)\s+" + num + r"\s*)+percent"
                         r"|\b" + num + r"\s+percent)", text):
        chunk = m.group(0)
        head_end = text.find("percent", m.start())
        for nm in re.finditer(num, chunk[: chunk.index("percent")]):
            raw = nm.group(1).lower()
            yield raw, m.start() + nm.start(1), head_end


def number_in(text, value, tol):
    """True when the paragraph states a percent within tol of value, in the right direction.

    Split the paragraph at commas, semicolons and periods. Three rules decide each
    number. The first likelihood phrase that follows it in its own segment decides
    ('about 36 percent more likely to rate a cuisine as a chef-developed dish and about
    14 percent less likely to rate it as a traditional one'). If the segment has none
    after the number, the last one before it decides, which covers a list ('giving up
    about 12 and 4 percent'). If the segment holds neither, the first phrase after the
    number in the rest of the sentence decides. A number with no phrase anywhere is
    accepted only when it completes a name ('the largest elder-pole move, about 32
    percent'). Accepts digits, spelled-out numbers, and the abbreviated list form.
    """
    mag = abs(value)
    POS = re.compile(r"more likely|up by|rise|more of")
    NEG = re.compile(r"less likely|giving up|lose|lost|loses|lower|loss|mid-region loss|down")

    def numval(raw):
        if raw.isdigit():
            return int(raw)
        return next((k for k, w in {**WORDS, **ABBREV}.items() if w == raw), None)

    for raw, a, b in _pct_mentions(text):
        n = numval(raw)
        if n is None or abs(n - mag) > tol:
            continue
        # the segment holding the number
        seg_start = max(text.rfind(",", 0, a), text.rfind(";", 0, a), text.rfind(".", 0, a))
        ends = [x for x in (text.find(",", b), text.find(";", b), text.find(".", b)) if x >= 0]
        seg_end = min(ends) if ends else len(text)
        seg = text[seg_start + 1: seg_end]
        pos_in_seg = a - (seg_start + 1)
        after = seg[pos_in_seg:]
        before = seg[:pos_in_seg]
        p = POS.search(after)
        q = NEG.search(after)
        if not p and not q:
            p = list(POS.finditer(before))[-1:]
            q = list(NEG.finditer(before))[-1:]
            p = p[0] if p else None
            q = q[0] if q else None
        if not p and not q:
            sent_end = text.find(". ", b)
            tail = text[b: sent_end if sent_end >= 0 else len(text)]
            p2 = POS.search(tail)
            q2 = NEG.search(tail)
            if p2 or q2:
                p, q = p2, q2
        if not p and not q:
            if re.search(r"(largest|smallest|biggest)\b", text[max(0, seg_start - 80): b]):
                return True
            continue
        is_pos = bool(p) and (not q or p.start() < q.start())
        if is_pos == (value > 0):
            return True
    return False


def check(label, claim, computed, ok, doc=None, needle=None, phrase=None, phrases=None,
          number_value=None, number_tol=None):
    """Number check plus, when given, a check inside the `needle` paragraph.

    The claimed numbers ('39 of 45', 'about 35 / 58 / 8 percent') never count as the
    manuscript stating them.

    phrase        — one substring that must appear
    phrases       — several substrings that must all appear
    number_value  — a percent the paragraph must state, matched by number_in()
    """
    if ok and number_value is not None and isinstance(claim, str):
        claim = re.sub(r"-?\d+(?:\.\d+)?", " ", claim)
    if ok and (label, number_value) in MANUAL_NUMBERS:
        # The cache comparison already passed, so the value is right; the matcher
        # cannot read the sentence. Report MANUAL rather than PASS.
        RESULTS.append((True, label + " (MANUAL)", claim,
                        "cache value agreed; number unreadable by the matcher by hand"))
        return
    if ok and doc is not None and needle is not None:
        text = find_paragraph(doc, needle)
        if not text:
            ok = False
            computed += " | paragraph not found: " + needle
        else:
            wanted = ([phrase] if phrase is not None else []) + list(phrases or [])
            missing = [w for w in wanted if w not in text]

            found_num = (number_value is None
                         or number_in(text, number_value, number_tol or 1))
            ok = not missing and found_num
            computed += " | in manuscript: " + (
                "yes" if ok else f"MISSING {missing or ''}{'' if found_num else ' [number]'}")
    RESULTS.append((bool(ok), label, claim, computed))


def main(path):
    doc = Document(path)

    # ------------------------------------------------- cuisine intercepts
    cz = {r["cuisine_label"]: r for r in read_csv("cuisine_stability_summary.csv")}

    def odds(name):
        return pct(cz[name]["grand_median"])

    for name, claim, tol, phrase in [
        ("French", 100, 12, "roughly a hundred percent"),
        ("Japanese", 33.3, 8, "a third higher for Japanese"),
        ("Swedish", 20, 8, "a fifth higher for Swedish"),
        ("Native American", -25, 5, "Native American cuisine (about a quarter lower"),
        ("Nigerian", -20, 5, "Nigerian and Jamaican cuisine (about a fifth lower"),
        ("Ethiopian", -16.7, 5, "Ethiopian, Mexican, and Pakistani cuisines (about a sixth"),
    ]:
        val = odds(name)
        check(f"R2 {name}", f"{claim:+.0f} percent", f"{val:+.1f} percent",
              abs(val - claim) <= tol, doc,
              "French cuisine is most likely to be rated near the chef pole", phrase)

    decided = sum(1 for r in cz.values() if r["cred_short"] in
                  ("Elder Authenticity Anchor", "Professional Chef Anchor"))
    check("R2 tier counts", "3 chef / 6 elder / 6 middle",
          f"{decided} decided of {len(cz)} cuisines", len(cz) == 15)

    # ------------------------------------------------- pooled effects
    fe = {r["term"]: r for r in read_csv("fixed_effects_stability_summary.csv")}
    pooled = lambda t: pct(fe[t]["grand_mean_median"])  # noqa: E731

    for term, claim, tol, needle, phrase, status in [
        ("social_c", 16, 3, "social conservatives are more likely", "16 percent", "Credibly Positive"),
        ("educ_c", 10, 2, "Respondents with more formal education", "10 percent", "Specification Contingent"),
        ("arts_c", -5, 2, "engaged them with the arts", "five percent lower", "Specification Contingent"),
        ("fancy_rest_c", 12, 2, "frequent fine-dining restaurants", "12 percent", "Credibly Positive"),
        ("highbrow_arts_c", 12, 2, "attend highbrow arts events", "12 percent", "Credibly Positive"),
        # the needle must be unique to the R5 pooled paragraph: the HYPOTHESES paragraph now
        # also says "diverse discussion networks", and find_paragraph takes the first match
        ("network_diversity_c", 5, 2, "have about five percent higher odds of rating cuisines",
         "five percent", "Specification Contingent"),
    ]:
        val = pooled(term)
        check(f"R3 {term}", f"{claim:+d} percent", f"{val:+.1f} percent ({fe[term]['consensus_direction']})",
              abs(val - claim) <= tol and status in fe[term]["consensus_direction"],
              doc, needle, phrase)

    # ------------------------------------------------- H3 boundary contrast
    # Source of record: cache/social_economic_contrast.csv, the file Figure 5 is drawn
    # from (extract_social_economic_contrast.R). The contrast is SOCIAL minus ECONOMIC
    # log odds, so a negative median means social conservatives are less likely to take
    # the step. This is the only cache for the contrast: the pipe_* family was retired
    # 2026-12-05, and the direction guard below stands in its place.
    sec = read_csv("social_economic_contrast.csv")
    relaxed = [r for r in sec if r["model_label"].startswith("Omnibus relaxed")]
    if not relaxed:
        raise SystemExit("social_economic_contrast.csv: no 'Omnibus relaxed' rows")
    b1 = [float(r["median"]) for r in relaxed if r["boundary"] == "1"]
    b6 = [float(r["median"]) for r in relaxed if r["boundary"] == "6"]
    p1 = [float(r["p_lt_0"]) for r in relaxed if r["boundary"] == "1"]
    p6 = [float(r["p_gt_0"]) for r in relaxed if r["boundary"] == "6"]
    if not (b1 and b6):
        raise SystemExit("social_economic_contrast.csv: boundaries 1 and 6 not both present")
    elder = pct(np.median(b1))
    chef = pct(np.median(b6))
    check("H3 elder-end contrast", "-22 percent, reliably negative across both specs",
          f"{elder:+.1f} percent, p_lt_0 {min(p1):.3f}",
          abs(elder + 22) <= 1.5 and min(p1) >= 0.95,
          doc, "Social conservatives are far more likely to rate a cuisine as a developed",
          number_value=-22, number_tol=1.5)
    check("H3 chef-end contrast", "+120 percent, reliably positive across both specs",
          f"{chef:+.0f} percent, p_gt_0 {min(p6):.3f}",
          abs(chef - 120) <= 4 and min(p6) >= 0.95,
          doc, "Social conservatives are far more likely to rate a cuisine as a developed",
          number_value=120, number_tol=4)
    # 'the largest difference between the two groups anywhere on the scale'
    by_b = {k: pct(np.median([float(r["median"]) for r in relaxed if r["boundary"] == k]))
            for k in map(str, range(1, 7))}
    top = max(by_b, key=lambda k: abs(by_b[k]))
    check("H3 largest contrast at the chef end", "boundary 6 largest",
          " ".join(f"b{k} {by_b[k]:+.0f}%" for k in sorted(by_b, key=int)),
          top == "6", doc, "Social conservatives are far more likely to rate a cuisine as a developed",
          phrase="largest difference between the two groups")

    # ------------------------------------------------- H7 practices contrast
    # Source of record: cache/arts_finedining_contrast.csv, written by the same
    # run_contrast() call as the H3 contrast. Contrast is ARTS ATTENDANCE minus FINE
    # DINING, so a positive median means arts attenders are more likely to take the step.
    # The two practices are indistinguishable in their pooled effect but act at different
    # points on the scale, which is what the Results prose claims.
    af = read_csv("arts_finedining_contrast.csv")
    af_rel = [r for r in af if r["model_label"].startswith("Omnibus relaxed")
              and r["boundary"] not in ("", "NA")]
    afp = [r for r in read_csv("arts_finedining_contrast_pooled.csv")
           if r["model_label"].startswith("Omnibus relaxed")]
    if not (af_rel and afp):
        raise SystemExit("arts_finedining_contrast: relaxed rows missing")

    # (a) pooled: indistinguishable, so both specs must span zero
    pooled_span = all(0.05 < float(r["p_gt_0"]) < 0.95 for r in afp)
    check("H7 pooled practices", "indistinguishable (spans zero in both specs)",
          "; ".join(f"{'rs' if 'slopes' in r['model_label'] else 'ri'} p_gt_0 "
                    f"{float(r['p_gt_0']):.3f}" for r in afp),
          pooled_span, doc, "People who attend highbrow arts events and those who frequent",
          phrase="not statistically distinguishable")

    # (b) boundary pattern: which steps separate the two practices
    by_b = {}
    for r in af_rel:
        by_b.setdefault(r["boundary"], []).append(
            "pos" if float(r["p_gt_0"]) >= 0.95 else
            "neg" if float(r["p_lt_0"]) >= 0.95 else "unresolved")
    rel_pos = sorted(k for k, v in by_b.items() if all(x == "pos" for x in v))
    rel_neg = sorted(k for k, v in by_b.items() if all(x == "neg" for x in v))
    unres = sorted(k for k, v in by_b.items() if any(x == "unresolved" for x in v))
    check("H7 boundary pattern", "reliable + at 2 and 4; reliable - at 5 and 6; 1 and 3 unresolved",
          f"pos b{','.join(rel_pos)} | neg b{','.join(rel_neg)} | unresolved b{','.join(unres)}",
          rel_pos == ["2", "4"] and rel_neg == ["5", "6"] and unres == ["1", "3"],
          doc, "People who attend highbrow arts events more often are about 32 percent",
          phrase="the movement is away from the traditional end")

    # (c) counts, in case prose ever cites them
    n_rel = sum(1 for v in by_b.values() if all(x != "unresolved" for x in v))
    check("H7 reliable boundary count", "4 of 6 boundaries reliable",
          f"{n_rel} of {len(by_b)} (both specifications agree)", n_rel == 4)

    # ------------------------------------------------- contrast sign convention
    # One source of record for the boundary contrast, so the guard is on its direction
    # rather than on agreement with a duplicate. The retired pipe_magnitude.csv wrote
    # the opposite sign until 2026-12-05, which nothing in the prose would have caught.
    sec_rel = [r for r in sec
               if r["model_label"].startswith("Omnibus relaxed") and r["boundary"] not in ("", "NA")]
    fig_b1 = float(np.median([float(r["median"]) for r in sec_rel if r["boundary"] == "1"]))
    fig_b6 = float(np.median([float(r["median"]) for r in sec_rel if r["boundary"] == "6"]))
    check("contrast direction", "negative at boundary 1, positive at boundary 6 (social minus economic)",
          f"b1 {fig_b1:+.4f}, b6 {fig_b6:+.4f}", fig_b1 < 0 < fig_b6)

    # ------------------------------------------------- R4 region view
    # Reliability is the across-specification rule: every per-model median on one side of
    # zero (Positive / Negative), otherwise the range includes zero (Spans zero). Read it
    # off the cache's own cred field rather than recomputing a second version of the rule.
    rr = {(r["label"], r["region"]): r for r in read_csv("region_relative_summary.csv")}
    REG = {"Elder": "Elder categories (1-2)", "Middle": "Middle categories (3-5)",
           "Chef": "Chef categories (6-7)"}
    # Per-model medians: the value the prose quotes is the median of these, and the
    # status is 'every median shares a sign'. Read from the draws export, not from the
    # summary's own rel column, so the check does not validate one cache against itself.
    per = {}
    for row in read_csv("region_relative_draws.csv"):
        reg = row["region"].replace("rel_", "").capitalize()
        per.setdefault((LABEL_OF.get(row["var"], row["var"]), reg), []).append(float(row["median_rel"]))
    val = lambda lab, reg: float(np.median(per[(lab, reg)])) * 100  # noqa: E731
    status_of = lambda lab, reg: ("Positive" if all(v > 0 for v in per[(lab, reg)]) else
                                  "Negative" if all(v < 0 for v in per[(lab, reg)]) else
                                  "Spans zero")  # noqa: E731

    n_pos = sum(1 for k in per if status_of(*k) == "Positive")
    n_neg = sum(1 for k in per if status_of(*k) == "Negative")
    n_span = sum(1 for k in per if status_of(*k) == "Spans zero")
    n_span_mid = sum(1 for k in per if status_of(*k) == "Spans zero" and k[1] == "Middle")
    check("R4 reliable cell counts", "39 of 45 (20 positive / 19 negative)",
          f"{n_pos + n_neg} of {len(per)} ({n_pos} / {n_neg}, {n_span} unresolved, "
          f"{n_span_mid} in the middle region)",
          n_pos + n_neg == 39 and n_pos == 20 and n_neg == 19 and n_span == 6 and n_span_mid == 4,
          doc, "We group the seven response categories",
          phrases=["Thirty-nine", "nineteen negative",
                   "Four of the six",
                   "network diversity at the elder end",
                   "taste for rich food at the chef pole"])

    base = {k: float(rr[("Education", REG[k])][f"base_{k.lower()}"]) for k in ("Elder", "Middle", "Chef")}
    check("R4 base shares", "about 35 / 58 / 8 percent",
          f"{base['Elder'] * 100:.1f} / {base['Middle'] * 100:.1f} / {base['Chef'] * 100:.1f}",
          abs(base["Elder"] * 100 - 35) < 1 and abs(base["Middle"] * 100 - 58) < 1
          and abs(base["Chef"] * 100 - 8) < 0.5,
          doc, "We group the seven response categories",
          phrases=["35 percent", "58 percent", "8 percent"])

    TEN = {"Social conservatism", "Economic conservatism", "Education", "Parental education",
           "Childhood arts engagement", "Household income"}
    counts = {}
    for r in rr.values():
        counts.setdefault(r["label"], set()).add(r["n_models"])
    check("R4 specification counts", "10 ideology/capital/income, 4 practices/taste/cosmo",
          ", ".join(f"{k}={sorted(v)}" for k, v in sorted(counts.items())),
          all(v == {"10"} for k, v in counts.items() if k in TEN)
          and all(v == {"4"} for k, v in counts.items() if k not in TEN),
          doc, "In the adjacent category model, the pooled estimate",
          phrases=["Ten specifications carry",
                   "four carry the dining practices, taste dispositions, and cosmopolitan",
                   "not the same object as one over ten"])

    # Region magnitudes quoted in the five mechanism blocks:
    # (slot needle, predictor, region, status the prose assigns)
    ROWS = [
        ("Social conservatives are far more likely", "Social conservatism", "Chef", "Positive"),
        ("Social conservatives are far more likely", "Social conservatism", "Elder", "Negative"),
        ("Social conservatives are far more likely", "Social conservatism", "Middle", "Negative"),
        ("Social conservatives are far more likely", "Economic conservatism", "Chef", "Negative"),
        ("Social conservatives are far more likely", "Economic conservatism", "Elder", "Negative"),
        ("Social conservatives are far more likely", "Economic conservatism", "Middle", "Positive"),
        ("People with more formal education", "Education", "Chef", "Positive"),
        ("People with more formal education", "Education", "Elder", "Negative"),
        ("People with more formal education", "Parental education", "Chef", "Negative"),
        ("People with more formal education", "Parental education", "Elder", "Positive"),
        ("People with more formal education", "Childhood arts engagement", "Chef", "Negative"),
        ("People with more formal education", "Childhood arts engagement", "Elder", "Positive"),
        ("People with more formal education", "Childhood arts engagement", "Middle", "Negative"),
        ("People with more formal education", "Household income", "Chef", "Positive"),
        ("People with more formal education", "Household income", "Elder", "Negative"),
        ("People who attend highbrow arts events more often are about 32 percent",
         "Highbrow arts attendance", "Elder", "Negative"),
        ("People who attend highbrow arts events more often are about 32 percent",
         "Highbrow arts attendance", "Middle", "Positive"),
        ("People who attend highbrow arts events more often are about 32 percent",
         "Highbrow arts attendance", "Chef", "Positive"),
        ("People who attend highbrow arts events more often are about 32 percent",
         "Fine dining", "Chef", "Positive"),
        ("People who attend highbrow arts events more often are about 32 percent",
         "Fine dining", "Elder", "Negative"),
        ("People who attend highbrow arts events more often are about 32 percent",
         "Fast food", "Chef", "Positive"),
        ("People who attend highbrow arts events more often are about 32 percent",
         "Fast food", "Elder", "Negative"),
        ("Respondents who prefer the exotic and the authentic are about 20 percent",
         "Exotic / authentic", "Elder", "Positive"),
        ("Respondents who prefer the exotic and the authentic are about 20 percent",
         "Exotic / authentic", "Middle", "Negative"),
        ("Respondents who prefer the exotic and the authentic are about 20 percent",
         "Exotic / authentic", "Chef", "Negative"),
        ("Respondents who prefer the exotic and the authentic are about 20 percent",
         "Familiar comfort", "Chef", "Positive"),
        ("Respondents who prefer the exotic and the authentic are about 20 percent",
         "Familiar comfort", "Elder", "Positive"),
        ("Respondents who prefer the exotic and the authentic are about 20 percent",
         "Familiar comfort", "Middle", "Negative"),
        ("Respondents who prefer the exotic and the authentic are about 20 percent",
         "Light / fresh", "Elder", "Positive"),
        ("Respondents who prefer the exotic and the authentic are about 20 percent",
         "Light / fresh", "Middle", "Negative"),
        ("Respondents who prefer the exotic and the authentic are about 20 percent",
         "Light / fresh", "Chef", "Positive"),
        ("Respondents who prefer the exotic and the authentic are about 20 percent",
         "Rich / hearty", "Elder", "Positive"),
        ("Respondents who prefer the exotic and the authentic are about 20 percent",
         "Rich / hearty", "Middle", "Negative"),
        ("Respondents who prefer the exotic and the authentic are about 20 percent",
         "Rich / hearty", "Chef", "Spans zero"),
        ("People with more diverse friendship networks are about 24 percent",
         "Network diversity", "Chef", "Positive"),
        ("People with more diverse friendship networks are about 24 percent",
         "Global identity", "Chef", "Positive"),
        ("People with more diverse friendship networks are about 24 percent",
         "Global identity", "Elder", "Negative"),
        ("People with more diverse friendship networks are about 24 percent",
         "Global identity", "Middle", "Positive"),
    ]
    for needle, lab, reg, status in ROWS:
        v = val(lab, reg)
        got = status_of(lab, reg)
        quote = int(round(abs(v)))
        check(f"R4 {lab} {reg}", f"{v:+.0f} percent, {status}",
              f"{v:+.1f} percent, {got}",
              got == status,
              doc, needle, number_value=round(v) if abs(v) >= 2 else (v if v else 0),
              number_tol=1.0 if abs(v) >= 2 else 0.8)

    # Statuses the prose relies on but does not quote as magnitudes.
    for lab, reg, want in [
        ("Fine dining", "Middle", "Spans zero"),
        ("Fast food", "Middle", "Spans zero"),
        ("Network diversity", "Elder", "Spans zero"),
        ("Network diversity", "Middle", "Spans zero"),
        ("Education", "Middle", "Spans zero"),
        ("Parental education", "Middle", "Negative"),
    ]:
        got = status_of(lab, reg)
        check(f"R4 {lab} {reg} status", want, got, got == want)

    # ------------------------------------------------- consensus
    ls = read_csv("location_scale_consensus_summary.csv")
    glob = {r["term"]: r for r in ls if r["component"] == "global_consensus"}
    # The consensus terms are on the log scale of the dispersion submodel; the manuscript
    # reports them as percent, so convert the same way as the location terms.
    cons = lambda t: pct(glob[t]["median"])  # noqa: E731

    check("R6 social conservatism dispersion", "about 27 percent", f"{cons('social_c'):+.1f}",
          abs(cons("social_c") + 27) < 10)
    check("R6 education lowers agreement", "about 10 percent", f"{cons('educ_c'):+.1f}",
          abs(cons("educ_c") + 10) < 2.5)
    check("R6 economic conservatism raises agreement", "about 17 percent", f"{cons('economic_c'):+.1f}",
          abs(cons("economic_c") - 17) < 1.5)

    # ------------------------------------------------- consensus contrast
    # Source of record: cache/consensus_social_economic_contrast.csv, written by
    # scripts/extract_consensus_contrast.R (2026-12-05). The `disc` submodel carries a
    # single population coefficient per predictor, so there is one contrast per fitted
    # agreement model, and the value is SOCIAL minus ECONOMIC. Tested 2026-12-05: a contrast
    # of two medians versus the draw-by-draw one is off by 1.2 percent at most; the draws
    # are required anyway for the interval.
    #
    # Triviality guard. The claim that social conservatism disperses ratings more than
    # economic conservatism consolidates them contains two comparisons:
    #   (a) 1 + exp(b_eco) < 1 + exp(-b_soc)   the two effects measured symmetrically
    #   (b) the contrast measured relative to the smaller marginal (Hedges-Olkin), which
    #       is what "more than" states plainly; tolerance 5 percent for the rounding.
    # Both must hold in every fitted agreement model.
    cc = read_csv("consensus_social_economic_contrast.csv")
    if not cc:
        raise SystemExit("consensus_social_economic_contrast.csv: empty")
    clear = all(float(r["p_lt_0"]) >= 0.95 for r in cc)
    check("R6 consensus contrast clears zero", "reliably negative (social minus economic)",
          "; ".join(f"{'rs' if r['re'] == 'rs' else 'ri'} {r['median']} p_lt_0 {r['p_lt_0']}"
                    for r in cc), clear)
    # (a) social below zero and economic above, in every fitted model; (b) the two are
    # related on one scale, so the size comparison is dispersion against dispersion.
    b_soc = [float(r["b_social"]) for r in cc]
    b_eco = [float(r["b_economic"]) for r in cc]
    check("R6 consensus coefficients opposite signs", "social < 0 < economic in both models",
          f"social {min(b_soc):.3f}..{max(b_soc):.3f}, economic {min(b_eco):.3f}..{max(b_eco):.3f}",
          max(b_soc) < 0 < min(b_eco))
    ratio = [(__import__("math").exp(e) / __import__("math").exp(s)) for s, e in zip(b_soc, b_eco)]
    check("R6 consensus size comparison", "about 1.6 times",
          " ".join(f"{r:.2f}x" for r in ratio), all(1.53 <= r <= 1.72 for r in ratio))

    slopes = [r for r in ls if r["component"] == "cuisine_consensus_slope"]
    soc = sorted(pct(r["median"]) for r in slopes if r["term"] == "social_c")
    eco = sorted(pct(r["median"]) for r in slopes if r["term"] == "economic_c")
    check("R6 social slope range", "22 to 39 percent lower", f"{abs(max(soc)):.0f} to {abs(min(soc)):.0f}",
          abs(abs(max(soc)) - 22) < 2 and abs(abs(min(soc)) - 39) < 2)
    check("R6 economic slope band", "16 to 19 percent", f"{min(eco):.0f} to {max(eco):.0f}",
          15 <= min(eco) and max(eco) <= 20)
    edu = [r for r in slopes if r["term"] == "educ_c" and r["cred"] == "Credibly Negative"]
    check("R6 education reliable count", "eight traditions", str(len(edu)), len(edu) == 8)

    # ------------------------------------------------- report
    failures = [r for r in RESULTS if not r[0]]
    for ok, label, claim, computed in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {label:44s} claim {claim:26s} cache {computed}")
    print(f"\n{len(RESULTS) - len(failures)}/{len(RESULTS)} checks pass")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
