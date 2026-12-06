#!/usr/bin/env python3
"""Extract the manuscript's running prose for the grammar gate.

Usage: python3 scripts/extract_prose.py DOCX OUT.txt

Writes one paragraph per line: body paragraphs of the running text, with the
References section and anything after it dropped (bibliographic entries are not prose
and their comma lists trip the checker), and table cells skipped (python-docx does not
return them as paragraphs, so that is automatic).

The grammar checker needs plain prose, not markup; this is the adapter between the
docx and style_grammar.R.
"""
import sys

from docx import Document

MIN_WORDS = 12  # shorter than this is a heading fragment, caption, or label


def main(docx_path, out_path):
    doc = Document(docx_path)
    lines = []
    in_refs = False
    for p in doc.paragraphs:
        text = p.text.strip()
        style = p.style.name
        if style.startswith("Heading") and text.lower().startswith("reference"):
            in_refs = True
        if in_refs:
            continue
        if style != "normal":
            continue
        if len(text.split()) < MIN_WORDS:
            continue
        lines.append(text)
    with open(out_path, "w", encoding="utf8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"wrote {len(lines)} prose paragraphs to {out_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    main(sys.argv[1], sys.argv[2])
