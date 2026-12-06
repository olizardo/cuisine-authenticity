"""Set the body font on the R6 consensus paragraph and give it a fresh paraId.

The paragraph starting "The cuisines that command the most agreement" carries a run-level
`Nova Mono` rFonts, so it renders in a monospace font instead of the body font. Removing the
rFonts, and then setting it explicitly to the body font, both fail to survive a Google Docs
round trip: Google re-applies the font the Doc already holds for that paragraph, matched by
its `w14:paraId`. Assigning a fresh paraId makes Google treat it as a new paragraph and take
the run font from the uploaded file.

Usage: python3 scripts/fix_nova_mono_font.py LIVE.docx OUT.docx
"""
import random
import sys

import docx
from docx.oxml.ns import qn

ANCHOR = "The cuisines that command the most agreement"
BODY = "Alegreya Sans"
W14 = "{http://schemas.microsoft.com/office/word/2010/wordml}"


def main(live, out):
    d = docx.Document(live)
    target = next((p for p in d.paragraphs if p.text.strip().startswith(ANCHOR)), None)
    if target is None:
        raise SystemExit(f"paragraph not found: {ANCHOR!r}")

    for r in target.runs:
        rpr = r._element.find(qn("w:rPr"))
        if rpr is None:
            continue
        for rf in rpr.findall(qn("w:rFonts")):
            rpr.remove(rf)
        for rtl in rpr.findall(qn("w:rtl")):
            rpr.remove(rtl)
        rf = rpr.makeelement(qn("w:rFonts"), {})
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rf.set(qn(attr), BODY)
        rpr.insert(0, rf)

    new_id = "%08X" % random.randint(0x10000000, 0x7FFFFFFF)
    target._element.set(W14 + "paraId", new_id)
    if target._element.get(W14 + "textId") is not None:
        target._element.set(W14 + "textId", "%08X" % random.randint(0x10000000, 0x7FFFFFFF))

    d.save(out)
    print(f"set {BODY} and new paraId {new_id} on the R6 consensus paragraph")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
