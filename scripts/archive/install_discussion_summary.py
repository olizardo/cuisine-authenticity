"""Insert the Discussion results summary after the second Discussion paragraph.

Usage: python3 scripts/install_discussion_summary.py LIVE.docx OUT.docx

The three paragraphs report no numbers, so this script asserts nothing about a
cache. What it does assert is placement: the anchor paragraph is located by its
opening words (startswith), must match exactly one paragraph, and must be followed
by the italic note-to-self that has ended the Discussion since the section was
drafted. The new paragraphs are built from the anchor's own paragraph and run
properties, so body formatting is inherited rather than guessed, and they are
inserted between the anchor and that note. Re-running against a document that
already carries the text refuses rather than duplicating it.

Prose source of record: docs/manuscript/reorg/rewrite/discussion_results_summary_draft.md
"""
import copy
import sys

import docx
from docx.oxml.ns import qn

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

# ¶134, the last drafted Discussion paragraph.
ANCHOR = "The politicization of this distinction is asymmetric."
# The italic notes that follow it. The insert goes immediately before this one.
NEXT = "Detachment of cultural and economic capital"

PARAGRAPHS = [
    (
        "The line that sorts respondents on this scale is cultural rather than material, and it "
        "was drawn at two different times in the life course. Respondents with more formal "
        "schooling, who attend museums, concerts, and the theater more often, who eat in "
        "fine-dining restaurants, are more likely to judge a cuisine by the technique behind it "
        "than by where it comes from; so are people whose circle of discussion partners is wide "
        "enough to take in distant traditions (the global-citizenship item points the same way, "
        "though less firmly). The counterweight is not a shortage of culture but an earlier and "
        "more domestic kind of it. Respondents whose parents or guardians engaged them with the "
        "arts in childhood, and those who say they prefer the exotic and the authentic in what "
        "they eat, are more likely to rate cuisines as traditional, elder-made dishes. One "
        "competence is certified by institutions and the other is laid down at home, and on this "
        "scale the two are opposed (Bourdieu 1986; Lizardo 2018). Money makes the least "
        "difference of all. People in higher-income households and respondents whose parents "
        "attended more school differ from others mainly through small movements at the two ends "
        "of the scale, with no reliable effect in the pooled estimate, which is what the Economic "
        "Capital Decoupling Hypothesis expects."
    ),
    (
        "None of these gradients is the work of a few traditions. Social conservatives rate "
        "toward the chef pole in nearly every cuisine and respondents with more schooling in most "
        "of them. Taste is not outside the scale either. Respondents who prefer the exotic and "
        "the authentic are endorsing the elder pole, and the remaining preferences move ratings "
        "among the regions without a consistent pull toward either end."
    ),
    (
        "Agreement about a cuisine is not a restatement of where the cuisine falls. Ethiopian, "
        "Pakistani, Lebanese, and Nigerian draw the most agreement and are among the cuisines the "
        "scale places at the elder pole, while French, Italian, and Japanese draw the least and "
        "are the ones it calls most developed; Mexican and Native American are rated at the "
        "subaltern end yet described about as inconsistently as the developed ones. Position and "
        "consensus are separate facts about a cuisine, and the space the two produce is not a "
        "ranking. Social conservatives are the least consistent judges in the sample, disagreeing "
        "with the rest about every cuisine and most sharply about the cuisines nearest the elder "
        "pole, and respondents with more schooling agree less as well. Economic conservatives, by "
        "contrast, agree about a cuisine more than other respondents do, so the fiscal axis "
        "matters for agreement even though it does not matter for location. Contestation is "
        "greatest at the top of the field, where the cuisines the scale treats as most developed "
        "draw the widest spread of judgments. What divides respondents about them is not whether "
        "they have merit but which account of it applies, and the cooking people grew up with "
        "divides them much less."
    ),
]


def curly(text):
    return text.replace("'", "\u2019")


def new_paragraph(anchor_p, text):
    """A body paragraph copied from the anchor: its pPr, one run from its first run."""
    if not anchor_p.runs:
        raise SystemExit("anchor paragraph has no runs")
    src = anchor_p._element
    el = copy.deepcopy(src)
    pPr = el.find(qn("w:pPr"))
    for child in list(el):
        if child is not pPr:
            el.remove(child)
    run = copy.deepcopy(anchor_p.runs[0]._element)
    for t in run.findall(qn("w:t")):
        run.remove(t)
    w_t = run.makeelement(qn("w:t"), {})
    w_t.set(XML_SPACE, "preserve")
    w_t.text = text
    run.append(w_t)
    el.append(run)
    return el


def main(live, out):
    d = docx.Document(live)
    paras = list(d.paragraphs)

    hits = [i for i, p in enumerate(paras) if p.text.strip().startswith(ANCHOR)]
    if len(hits) != 1:
        raise SystemExit(f"anchor {ANCHOR!r}: {len(hits)} hits")
    i = hits[0]
    if not paras[i + 1].text.strip().startswith(NEXT):
        raise SystemExit(
            "the paragraph after the anchor is not the Discussion's closing note: "
            f"{paras[i + 1].text[:60]!r}"
        )
    for text in PARAGRAPHS:
        if any(p.text.strip().startswith(curly(text)[:40]) for p in paras):
            raise SystemExit("draft text already present; refusing to duplicate")

    for r in paras[i].runs:
        rp = r._element.rPr
        if rp is not None and rp.find(qn("w:rFonts")) is not None:
            raise SystemExit("anchor carries a run-level font; refusing")

    for text in reversed(PARAGRAPHS):
        paras[i]._element.addnext(new_paragraph(paras[i], curly(text)))

    d.save(out)
    print(f"inserted {len(PARAGRAPHS)} paragraphs after ¶134")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
    chk = list(docx.Document(sys.argv[2]).paragraphs)
    j = next(k for k, p in enumerate(chk)
             if p.text.strip().startswith(ANCHOR))
    got = [p.text for p in chk[j + 1:j + 1 + len(PARAGRAPHS)]]
    for text, actual in zip(PARAGRAPHS, got):
        assert actual == curly(text), f"readback mismatch: {actual[:50]!r}"
    assert chk[j + 1 + len(PARAGRAPHS)].text.strip().startswith(NEXT), "note displaced"
    print("readback verified")
