#!/usr/bin/env python3
"""Replace R3's cross-model reliability language with stated model counts.

    python3 scripts/install_reliability_counts.py LIVE.docx OUT.docx

Replaces four R3 paragraphs and the final sentence of the Analytic Strategy paragraph. Every
replacement states, for each estimate, the number of specifications in which the 95 percent
posterior-mass standard is met and the number that estimate the term.

Counts come from `cache/per_model_credibility_counts.csv` (re-derive with
`scripts/per_model_credibility_counts.R`; filter `param_type` to scalar/cs_average or the relaxed
`bcs_*[k]` rows double-count every predictor).

Paragraphs touched:
  [Analytic Strategy]  last sentence: drop the "consistently across the specification matrix" clause,
                       which the counts contradict, and say what we do instead.
  [Cultural Capital]   education 12/18, childhood arts 8/18 (was "every specification")
  [Dining Practices]   "all six specifications that estimate them"
  [Cosmopolitan]       network diversity 4/6, global identity 0/6
  [Sociodemographic]   woman 18/18, age 11/18, nonbinary 0/18, mixed White 18/18
"""
import sys
from pathlib import Path

import docx

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs/manuscript/reorg/rewrite/r3_reliability_counts.md"


def curly(t):
    return t.replace("'", "\u2019").replace('"', '\u201d')


def norm(t):
    return " ".join(t.split())


def find(ps, stub):
    """Apostrophe-agnostic prefix match on stripped text."""
    want = stub.replace("'", "\u2019")
    hits = [p for p in ps if p.text.strip().replace("'", "\u2019").startswith(want)]
    if len(hits) != 1:
        raise SystemExit(f"anchor {stub!r}: {len(hits)} hits (need exactly 1)")
    return hits[0]


def set_text(p, text):
    text = curly(text)
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    for w in list(runs[0]._element):
        if w.tag.endswith('}t'):
            runs[0]._element.remove(w)
    t = runs[0]._element.makeelement(
        '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t',
        {'{http://www.w3.org/XML/1998/namespace}space': 'preserve'})
    t.text = text
    runs[0]._element.append(t)
    for r in runs[1:]:
        r._element.getparent().remove(r._element)


# Anchor (opening words, unchanged) -> replacement text stubs keyed by paragraph.
AS_OLD_END = ("A claim is reported only where it holds consistently across the specification matrix "
              "and meets that threshold.")
AS_NEW_END = ("Because the threshold is met in fewer than all specifications for several estimates, "
              "we report for each one the number of specifications in which it clears the standard.")

ANCHORS = {
    "Respondents with more formal education are more likely":
        "Cultural Capital (H4, H6)",
    "People who attend highbrow arts events and those who frequent":
        "Dining Practices (H7)",
    "Both measures of cosmopolitanism point the same way":
        "Cosmopolitan Capital (H5)",
    "Respondents\u2019 sociodemographic characteristics relate":
        "Sociodemographic Characteristics",
    "Respondents' sociodemographic characteristics relate":
        "Sociodemographic Characteristics",
}


def load_passages():
    """Parse the '### <heading>' + blockquote sections of the source markdown."""
    text = SRC.read_text(encoding="utf-8")
    out, cur, lines = {}, None, []
    for line in text.split("\n"):
        if line.startswith("### "):
            if cur and lines:
                out[cur] = norm(" ".join(lines))
            head = line[4:].strip()
            head = head.split(" ", 1)[1] if head.startswith("\u00b6") else head
            cur, lines = head, []
        elif line.startswith(">") and cur:
            lines.append(line[1:].strip())
        elif cur and lines and not line.strip():
            out[cur] = norm(" ".join(lines))
            cur, lines = None, []
        elif cur and not lines and line.strip():
            # note section under a heading, not a passage
            cur, lines = None, []
    if cur and lines:
        out[cur] = norm(" ".join(lines))
    return out


def main(src, out):
    body = load_passages()
    needed = ["Cultural Capital (H4, H6)", "Dining Practices (H7)", "Cosmopolitan Capital (H5)",
              "Sociodemographic Characteristics"]
    missing = [k for k in needed if k not in body]
    if missing:
        raise SystemExit(f"missing passages in {SRC.name}: {missing}")
    for k, v in body.items():
        print(f"  {k}: {len(v)} chars")

    d = docx.Document(src)
    ps = d.paragraphs

    # Analytic Strategy: replace only the final sentence.
    as_p = None
    for p in ps:
        if AS_OLD_END.replace("'", "\u2019") in p.text.replace("'", "\u2019"):
            as_p = p
            break
    if as_p is None:
        raise SystemExit("Analytic Strategy closing sentence not found")
    cur = as_p.text
    if not cur.rstrip().endswith(AS_OLD_END):
        raise SystemExit("Analytic Strategy paragraph does not end with the expected sentence")
    set_text(as_p, norm(as_p.text.rstrip()[: -len(AS_OLD_END)]) + " " + AS_NEW_END)

    for anchor, key in ANCHORS.items():
        try:
            p = find(ps, anchor)
        except SystemExit:
            continue
        set_text(p, body[key])
        ps = d.paragraphs

    d.save(out)
    print("installed: 1 sentence + 4 paragraphs")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
