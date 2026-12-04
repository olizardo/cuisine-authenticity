#!/usr/bin/env python3
"""Format the manuscript docx figures and tables to house rules.

- Tables: full text-block width (fixed layout, tblW + proportional tblGrid/tcW).
- Figure image paragraphs: no first-line/left indent, centered.
- Figure/table caption paragraphs ("Figure N." / "Table N."): no first-line/left indent.

Operates in place on the given docx path. Idempotent.

Usage: python3 scripts/format_figures_tables.py PATH.docx
"""

import sys
import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

EMU_PER_TWIP = 635


def text_block_twips(section):
    w = section.page_width - section.left_margin - section.right_margin
    return int(round(w / EMU_PER_TWIP))


def set_no_indent(paragraph):
    """Remove first-line and left indent on a paragraph (w:ind firstLine=0 left=0)."""
    pPr = paragraph._p.get_or_add_pPr()
    ind = pPr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        pPr.append(ind)
    ind.set(qn("w:left"), "0")
    ind.set(qn("w:firstLine"), "0")
    # drop any conflicting hanging indent
    if ind.get(qn("w:hanging")) is not None:
        del ind.attrib[qn("w:hanging")]


def set_table_width(table, total_twips):
    """Set table to full width with proportional fixed columns."""
    tbl = table._tbl
    tblPr = tbl.tblPr
    # tblW
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    tblW.set(qn("w:w"), str(total_twips))
    tblW.set(qn("w:type"), "dxa")
    # fixed layout
    layout = tblPr.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tblPr.append(layout)
    layout.set(qn("w:type"), "fixed")
    # proportionally scale grid columns to total_twips
    grid = tbl.find(qn("w:tblGrid"))
    gridcols = grid.findall(qn("w:gridCol"))
    cur = [int(gc.get(qn("w:w"))) for gc in gridcols]
    s = sum(cur)
    new = [int(round(c / s * total_twips)) for c in cur]
    # fix rounding drift on the last column
    new[-1] += total_twips - sum(new)
    for gc, w in zip(gridcols, new):
        gc.set(qn("w:w"), str(w))
    # per-cell tcW so the widths stick
    for row in table.rows:
        for cell, w in zip(row.cells, new):
            tcPr = cell._tc.get_or_add_tcPr()
            tcW = tcPr.find(qn("w:tcW"))
            if tcW is None:
                tcW = OxmlElement("w:tcW")
                tcPr.append(tcW)
            tcW.set(qn("w:w"), str(w))
            tcW.set(qn("w:type"), "dxa")


def main(path):
    d = docx.Document(path)
    total = text_block_twips(d.sections[0])
    print(f"text-block width: {total} twips")

    # tables
    for t in d.tables:
        set_table_width(t, total)
    print(f"formatted {len(d.tables)} tables to {total} twips")

    n_fig = n_cap = 0
    for p in d.paragraphs:
        has_draw = p._p.findall(".//" + qn("w:drawing"))
        txt = p.text.strip()
        if has_draw:
            set_no_indent(p)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            n_fig += 1
        elif txt.startswith("Figure ") or txt.startswith("Table "):
            set_no_indent(p)
            n_cap += 1
    print(f"formatted {n_fig} figure paragraphs, {n_cap} captions")

    d.save(path)
    print("saved", path)


if __name__ == "__main__":
    main(sys.argv[1])
