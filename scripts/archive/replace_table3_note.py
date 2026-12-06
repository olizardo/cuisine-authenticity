"""Replace the Table 3 note with the wording generated from the table build.

Usage: python3 scripts/replace_table3_note.py LIVE.docx OUT.docx TABLE3.md

rebuild_table3.py rebuilds the table's rows but leaves the note paragraph untouched, so
the note has drifted from the table twice (2026-12-05: it still said "Consensus is the
discrimination parameter ... positive values indicate greater agreement", and after the
columns changed it also lacked any account of the percent columns). The note is located
by its opening words ("Note. Consensus" or "Note. Agreement"), must match exactly one
paragraph, and is written into runs[0] with the paragraph's formatting kept.

The text is the single paragraph that follows the last panel table in TABLE3.md, with its
leading and trailing markdown asterisks stripped (the docx note is not italic).
"""
import sys

import docx
from docx.oxml.ns import qn

XML_SPACE = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}space"
OPENERS = ("Note. Consensus", "Note. Agreement")

def note_from_md(path):
    text = None
    for line in open(path, encoding="utf8").read().splitlines():
        if line.strip().startswith("*Note."):
            text = line.strip().strip("*").strip()
    if text is None:
        raise SystemExit(f"no *Note. paragraph in {path}")
    # the docx uses curly apostrophes throughout, so the note must too
    return text.replace("'", "\u2019")


def set_text(p, text):
    runs = p.runs
    if not runs:
        raise SystemExit("note paragraph has no runs")
    first = runs[0]._element
    for t in first.findall(qn("w:t")):
        first.remove(t)
    w_t = first.makeelement(qn("w:t"), {})
    w_t.set(XML_SPACE, "preserve")
    w_t.text = text
    first.append(w_t)
    for r in runs[1:]:
        r._element.getparent().remove(r._element)


def main(live, out, md):
    text = note_from_md(md)
    d = docx.Document(live)
    hits = [i for i, p in enumerate(d.paragraphs) if p.text.strip().startswith(OPENERS)]
    if len(hits) != 1:
        raise SystemExit(f"note paragraph: {len(hits)} hits")
    set_text(d.paragraphs[hits[0]], text)
    d.save(out)
    print("replaced Table 3 note")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
    want = note_from_md(sys.argv[3])
    got = [p.text for p in docx.Document(sys.argv[2]).paragraphs
           if p.text.strip().startswith(OPENERS)]
    assert got == [want], "readback mismatch"
    print("readback verified")
