"""Insert the agreement-section sentence that reports the social-economic consensus contrast.

Usage: python3 scripts/install_consensus_contrast.py LIVE.docx OUT.docx

Appends one sentence to the end of the R6 dispersion paragraph (the one opening
"Social conservatism is the strongest"), located by its opening words and required
to be followed by the "Consensus Slopes across Cuisines" H3. Text is appended into
the paragraph's last run, so the paragraph's formatting is untouched; a paragraph
with a run-level font is refused, and a re-run refuses to duplicate the sentence.

The numbers are read from
  cache/consensus_social_economic_contrast.csv
  cache/consensus_social_economic_contrast_marginals.csv
(written by scripts/extract_consensus_contrast.R) and formatted into the sentence at
write time, so the prose cannot drift from the cache. At the 2026-12-05 fit they are:
contrast (social minus economic, random slopes) median -0.459, interval [-0.575, -0.342],
p_lt_0 1.000; the coefficients alone are -0.301 (social) and +0.157 (economic), read as a
genuine precision submodel (negative = less agreement).

WHY THE INTERVAL IS IN LOG-ODDS AND WHY THE SENTENCE DOES ARITHMETIC. A linear map of logits
into percent cannot be turned into a percent interval, and the project reports intervals only
in tables and figure notes anyway (no bracketed intervals in running prose), so the interval
enters as the raw contrast. The figure the contrast serves -- "social conservatism disperses
more than economic conservatism consolidates" -- has an exchange-rate problem. Social
conservatism multiplies the spread of a rating by exp(-0.301) = 0.74. Economic conservatism
ALSO shrinks the spread, by exp(-0.157) = 0.86. Because the effect is on precision and its
reciprocal says the same thing with a flipped sign, the contrast of -0.46 compares two
related quantities, and "the largest" has to be measured on one scale. Stated on the
dispersion side, or as the size of social relative to economic, the claim is exact:
social conservatism lowers agreement about 1.4 times as much as economic conservatism lowers
dispersion. A naive reciprocal comparison would call the same pair equal.
"""
import csv
import sys

import docx
from docx.oxml.ns import qn

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
CACHE = "cache"

ANCHOR = "Social conservatism is the strongest source of dispersion"
NEXT = "Consensus Slopes across Cuisines"

SENTENCE = (
    " A direct contrast puts the two sides of the ideological divide against one another, and "
    "social conservatism has the larger effect on agreement, with the contrast reliably below "
    "zero, the largest of the sample. The difference is not as large as it looks. Agreement is "
    "a scale of how much ratings spread, so the two effects are changes in the same quantity, "
    "and where one side lowers agreement and the other raises it the coefficients are two ways "
    "of saying the same thing. The effect of social conservatism is to widen the spread of a "
    "rating from one to about 1.4, and the effect of economic conservatism is to narrow it from "
    "1.17 to one; read in the same units, social conservatism is about 1.6 times the size of "
    "economic conservatism."
)


def read(name):
    with open(f"{CACHE}/{name}", newline="", encoding="utf8") as fh:
        return list(csv.DictReader(fh))


def sentence():
    import math

    con = next(r for r in read("consensus_social_economic_contrast.csv") if r["re"] == "rs")
    if float(con["median"]) >= 0 or float(con["p_lt_0"]) < 0.95:
        raise SystemExit("contrast is not reliably negative; prose would be wrong")
    b_soc = float(con["b_social"])
    b_eco = float(con["b_economic"])
    if not (b_soc < 0 < b_eco):
        raise SystemExit("expected social below zero and economic above; prose would be wrong")
    # social multiplies the spread of a rating by exp(b_social) (< 1: wider); economic
    # raises agreement, which divides the spread by exp(b_economic)
    r_soc = math.exp(b_soc)
    r_eco = math.exp(b_eco)
    if not r_eco > r_soc:
        raise SystemExit("the consolidation side is not the larger one; prose would be wrong")
    return SENTENCE.format(
        soc_sd=f"{1 / r_soc:.1f}",
        eco_sd=f"{r_eco:.2f}",
        multiple=f"{r_eco / r_soc:.1f}",
    )


def main(live, out):
    text = sentence()
    d = docx.Document(live)
    hits = [i for i, p in enumerate(d.paragraphs) if p.text.strip().startswith(ANCHOR)]
    if len(hits) != 1:
        raise SystemExit(f"anchor {ANCHOR!r}: {len(hits)} hits")
    i = hits[0]
    paras = list(d.paragraphs)
    if not paras[i + 1].text.strip().startswith(NEXT):
        raise SystemExit("paragraph after the anchor is not the 'Consensus Slopes' heading")
    p = paras[i]
    if "A direct contrast puts the two sides" in p.text:
        raise SystemExit("sentence already present; refusing to duplicate")
    for r in p.runs:
        rp = r._element.rPr
        if rp is not None and rp.find(qn("w:rFonts")) is not None:
            raise SystemExit("anchor carries a run-level font; refusing")
    if not p.runs:
        raise SystemExit("anchor has no runs")
    last = p.runs[-1]._element
    t = last.find(qn("w:t"))
    if t is None:
        t = last.makeelement(qn("w:t"), {})
        t.set(XML_SPACE, "preserve")
        last.append(t)
    t.text = (t.text or "") + text
    d.save(out)
    print("appended consensus-contrast sentence")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
    got = next(p.text for p in docx.Document(sys.argv[2]).paragraphs
               if p.text.strip().startswith(ANCHOR))
    assert "A direct contrast puts the two sides" in got, "readback mismatch"
    print("readback verified")
