#!/usr/bin/env python3
"""fix_locative_inversion.py — subject-first rewrite of the two R2 tier sentences.

Source of record for the locative-inversion repair (2026-12-05); the grammar
checker's new "locative inversion" rule flagged both sentences and the fix is
applied here, not by hand on Drive. Content-anchored and idempotent:

  anchored on the paragraph whose text begins
      "At the professional-chef pole are the consecrated haute cuisines."
  skips cleanly when the paragraph already begins
      "The consecrated haute cuisines are at the professional-chef pole."
  refuses to run when the anchor is missing or ambiguous.

Run:  python3 scripts/fix_locative_inversion.py LIVE.docx OUT.docx
(Same file in and out is allowed: the paragraph has a single run, so the edit
is a whole-run text replacement.)

Companion edits in the same commit (the opening words move, so everything that
locates the paragraph by them moves too):
  scripts/verify_manuscript.py       SLOT_ANCHORS "At the professional-chef pole"
  scripts/check_manuscript_claims.py the R2 cuisine-intercepts needle
"""
import sys

import docx

OLD = "At the professional-chef pole are the consecrated haute cuisines."
NEW = "The consecrated haute cuisines are at the professional-chef pole."
OLD_2 = "At the opposite end are the subaltern traditions,"
NEW_2 = "The subaltern traditions are at the opposite end,"
FIXED = "The consecrated haute cuisines are at the professional-chef pole"


def main(src, dst):
    d = docx.Document(src)
    hits = [p for p in d.paragraphs
            if p.text.strip().startswith(OLD) or p.text.strip().startswith(FIXED)]
    if len(hits) == 0:
        sys.exit("refusing: no paragraph with the expected opening")
    if len(hits) > 1:
        sys.exit(f"refusing: anchor is ambiguous ({len(hits)} matches)")
    p = hits[0]
    text = p.text
    if text.strip().startswith(FIXED):
        print("skip: locative-inversion repair already applied")
        return
    for old, new in ((OLD, NEW), (OLD_2, NEW_2)):
        if old not in text:
            sys.exit(f"refusing: expected sentence not found: {old!r}")
    new_text = text.replace(OLD, NEW).replace(OLD_2, NEW_2)
    if len(p.runs) != 1:
        sys.exit(f"refusing: expected a single run, found {len(p.runs)}")
    p.runs[0].text = new_text
    # verify against disk, not against the in-memory write
    d.save(dst)
    back = docx.Document(dst)
    got = [q.text for q in back.paragraphs if q.text.strip().startswith(FIXED)]
    if len(got) != 1 or OLD in got[0] or OLD_2 in got[0]:
        sys.exit("refusing: re-read of the saved file does not show the repair")
    print("applied:", got[0][:120], "...")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: fix_locative_inversion.py LIVE.docx OUT.docx")
    main(sys.argv[1], sys.argv[2])
