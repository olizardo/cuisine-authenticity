#!/usr/bin/env python3
"""fix_bare_quantifier.py — name what the number counts in the R2 reliability sentence.

Source of record for the bare-quantifier repair (2026-12-05); the grammar checker's
new "bare quantifier subject" rule flagged "All six are reliably negative" — a bare
number word asserting an estimate's direction — and the fix is applied here. The
corpus measurement behind the rule: zero instances of a bare-quantifier subject with
a reliability or direction predicate in 214k words of sole-authored prose.

Content-anchored and idempotent, same pattern as fix_locative_inversion.py:

  anchored on the paragraph whose text contains
      "All six are reliably negative,"
  skips cleanly when it already reads
      "All six estimates are reliably negative,"
  refuses to run when the anchor is missing or ambiguous.

Run:  python3 scripts/fix_bare_quantifier.py LIVE.docx OUT.docx
"""
import sys

import docx

OLD = "All six are reliably negative,"
NEW = "All six estimates are reliably negative,"
FIXED = "All six estimates are reliably negative"


def main(src, dst):
    d = docx.Document(src)
    hits = [p for p in d.paragraphs
            if OLD in p.text or FIXED in p.text]
    if len(hits) == 0:
        sys.exit("refusing: no paragraph with the expected sentence")
    if len(hits) > 1:
        sys.exit(f"refusing: anchor is ambiguous ({len(hits)} matches)")
    p = hits[0]
    if FIXED in p.text:
        print("skip: bare-quantifier repair already applied")
        return
    if len(p.runs) != 1:
        sys.exit(f"refusing: expected a single run, found {len(p.runs)}")
    p.runs[0].text = p.text.replace(OLD, NEW)
    d.save(dst)
    # verify against disk, not against the in-memory write
    back = docx.Document(dst)
    got = [q.text for q in back.paragraphs if FIXED in q.text]
    if len(got) != 1 or OLD in got[0]:
        sys.exit("refusing: re-read of the saved file does not show the repair")
    print("applied: ...", got[0][got[0].index(FIXED) - 80:got[0].index(FIXED) + 120], "...")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: fix_bare_quantifier.py LIVE.docx OUT.docx")
    main(sys.argv[1], sys.argv[2])
