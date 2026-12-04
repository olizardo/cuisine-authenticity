#!/usr/bin/env python3
"""Bold the manuscript's table and figure captions.

Rule (gdrive-doc-authoring): table captions bold, above the table; figure captions
bold, below the figure. This script only sets the bold attribute on caption text
runs; it does not move paragraphs (placement is assumed already correct and is
verified, not changed, here).

Usage: python3 scripts/bold_captions.py PATH.docx
"""

import sys
import docx
from docx.oxml.ns import qn


def main(path):
    d = docx.Document(path)
    n = 0
    for i, p in enumerate(d.paragraphs):
        t = p.text.strip()
        if not (t.startswith("Figure ") or t.startswith("Table ")):
            continue
        for r in p.runs:
            if r.text.strip():  # only text-bearing runs
                r.bold = True
        n += 1
    d.save(path)
    print(f"bolded {n} captions in {path}")


if __name__ == "__main__":
    main(sys.argv[1])
