#!/usr/bin/env python3
"""Apply the stated-count rule to R4 and R5.

    python3 scripts/install_r4_r5_counts.py LIVE.docx OUT.docx

R4's reliability rule is already unanimity (`make_r4_region_relative.R`: a cell is reliable when
every specification's median shares a sign), which IS the count rule. So R4's prose keeps its
claims and states the basis ("all four" / "all ten") instead of the vague "every specification".

R5's claims are counts over cuisines, not over specifications, so most are already stated as counts
("thirteen of the fifteen cuisines"). Two are wrong and are corrected here:

  - Exotic/authentic "negative in every cuisine" -> 12 of 15 (French, Mexican, Italian span zero)
  - Childhood arts is not claimed in R5, so no change there.

Sources: cache/random_slopes_stability_summary.rds (R5), cache/region_relative_summary.csv (R4).
"""
import sys

import docx


def curly(t):
    return t.replace("'", "\u2019").replace('"', '\u201d')


def norm(t):
    return " ".join(t.split())


def find(ps, stub):
    want = stub.replace("'", "\u2019")
    hits = [p for p in ps if p.text.strip().replace("'", "\u2019").startswith(want)]
    if len(hits) != 1:
        raise SystemExit(f"anchor {stub!r}: {len(hits)} hits (need exactly 1)")
    return hits[0]


def set_text(p, text):
    """Replace paragraph text, keeping the first run's formatting."""
    text = curly(text)
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    first = runs[0]
    for r in runs[1:]:
        r._element.getparent().remove(r._element)
    # Remove only this run's own w:t children, then append a fresh one.
    for w in [c for c in first._element if c.tag.endswith('}t')]:
        first._element.remove(w)
    t_el = first._element.makeelement(
        '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t',
        {'{http://www.w3.org/XML/1998/namespace}space': 'preserve'})
    t_el.text = text
    first._element.append(t_el)


# R4: state the four-specification basis for the practices/dispositions claims.
R4_OLD_BITS = [
    ("a pattern that holds across every specification at all three regions",
     "a pattern that holds in all four specifications at all three regions"),
    ("with a mid-region loss that holds across every specification",
     "with a mid-region loss that holds in all four specifications"),
    ("a small difference that holds in every specification",
     "a small difference that holds in all four specifications"),
]

# R5: exotic/authentic is 12 of 15, not every cuisine.
R5_OLD = "are less likely to rate toward the chef pole in all fifteen traditions"
R5_NEW = ("are less likely to rate toward the chef pole in twelve of the fifteen traditions, French, "
          "Mexican, and Italian the exceptions")


def main(src, out):
    d = docx.Document(src)
    ps = d.paragraphs
    n = 0

    p4 = find(ps, "Respondents who prefer the exotic and the authentic are about 20 percent")
    t = p4.text
    for old, new in R4_OLD_BITS:
        if old.replace("'", "\u2019") not in t.replace("'", "\u2019"):
            raise SystemExit(f"R4 phrase not found: {old!r}")
        t = t.replace(old, new)
    set_text(p4, norm(t))
    n += 1

    p5 = find(ps, "People who attend highbrow arts events are more likely to rate a cuisine toward the chef pole in eleven")
    t = p5.text
    if R5_OLD not in t:
        raise SystemExit("R5 exotic sentence not found")
    t_new = t.replace(R5_OLD, R5_NEW)
    t_new = t_new.replace("the exceptions, with the largest differences",
                          "the exceptions. The largest differences are")
    set_text(p5, norm(t_new))
    n += 1

    d.save(out)
    print(f"updated {n} paragraphs")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
