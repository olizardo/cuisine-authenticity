"""Rebuild Table 3 as ONE table with a uniform five-column grid.

Usage: python3 scripts/rebuild_table3_uniform.py LIVE.docx OUT.docx TABLE3.md

Why one table. Google Docs merges adjacent tables on import and rebuilds the grid on
save, so three per-panel tables came back as one 31-row table sharing Panel B's 6-column
grid; the 4-cell rows of Panels A and C then inherited two 1-twip columns and the last
column rendered squeezed. The only layout that survives the round trip is a single table
with the same number of cells in every row.

Layout (five columns, 9360 twips, fixed):
    Panel A    Cuisine   | Median | 95% CrI | Credibility | (blank)
    Panel B    Predictor | Median | 95% CrI | Spread      | Multiplier  [Credibility -> 6th?]
    Panel C    Predictor | Credibly signed | Median range | Spread (IQR) | (blank)

Panel B has six fields, so it is folded to five: Credibility is carried by the sign and
the interval (the table's own note says "reliably signed at the 95 percent level"), and
the word "Credibly Positive/Negative" added nothing the +/− median and the interval did
not. Every row therefore has exactly five cells and every column has the same meaning
down the table:
    1 label   2 median or count   3 interval or range   4 spread   5 multiplier

Each panel is introduced by a bold row spanning all five columns (the style the fused
table already used), and empty cells are truly empty (no dash, which would read as data).
"""
import copy
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

import docx

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
TEXT_BLOCK = 9360
NCOLS = 5
WEIGHTS = [3.3, 1.5, 2.6, 2.3, 1.6]   # label, median/count, interval/range, spread, multiplier


def ptext(el):
    return "".join(t.text or "" for t in el.iter(f"{{{W}}}t"))


def nth_tbl_span(xml, n):
    """Character span of the n-th TOP-LEVEL <w:tbl>...</w:tbl>, matched by depth.

    A non-greedy regex stops at the first </w:tbl>, which for a table containing nested
    tables is the inner one; that left a stray closing tag in an earlier build.
    """
    open_tag, close_tag = "<w:tbl>", "</w:tbl>"
    pos, count = 0, 0
    while True:
        i = xml.find(open_tag, pos)
        if i < 0:
            raise SystemExit(f"fewer than {n} top-level tables")
        depth, j = 1, i + len(open_tag)
        while depth:
            o = xml.find(open_tag, j)
            c = xml.find(close_tag, j)
            if c < 0:
                raise SystemExit("unbalanced <w:tbl>")
            if o != -1 and o < c:
                depth += 1
                j = o + len(open_tag)
            else:
                depth -= 1
                j = c + len(close_tag)
        count += 1
        if count == n:
            return i, j
        pos = j


def load_md(md):
    lines = [l.strip() for l in open(md, encoding="utf8").read().splitlines()]
    tables, cur = [], []
    for line in lines:
        if line.startswith("|"):
            cur.append(line)
        elif cur:
            tables.append(cur)
            cur = []
    if cur:
        tables.append(cur)
    if len(tables) != 3:
        raise SystemExit(f"expected 3 pipe tables in {md}, found {len(tables)}")
    out = []
    for blk in tables:
        cells = [[c.strip() for c in r.strip("|").split("|")] for r in blk]
        header = cells[0]
        body = [r for r in cells[1:] if not set("".join(r)) <= set("-: ")]
        out.append((header, body))
    caps = [l for l in lines if l.startswith("Panel ")]
    note = [l for l in lines if l.startswith("*Note.")]
    if len(caps) != 3 or len(note) != 1:
        raise SystemExit("panel captions or note missing from the markdown")
    note = note[0].strip("*").strip().replace("'", "\u2019")
    return out, caps, note


def main(src, out, md):
    (a, b, c), caps, note = load_md(md)
    zin = zipfile.ZipFile(src)
    src_xml = zin.read("word/document.xml").decode("utf8")

    # The table is rebuilt through python-docx, but ONLY the <w:tbl> element is spliced
    # back into the original document.xml. Re-serializing the whole body (as an earlier
    # version did) rewrote the paragraph properties and stripped the heading styles.
    d = docx.Document(src)
    old_el = d.tables[3]._tbl
    root = ET.fromstring(src_xml)
    # The raw document uses the default namespace (no prefix), so a snippet built from any
    # other root serializes as <tbl>/<tr>/... and must be re-prefixed before splicing.
    ET.register_namespace("w", W)
    body_root = root.find(f"{{{W}}}body")
    old = [el for el in body_root.iter(f"{{{W}}}tbl")][3]
    trs = old.findall(f"{{{W}}}tr")
    # Template pieces: a data row's trPr, a data cell (not the spanning panel row's cell)
    # the widest row in the current table (Panel B has six cells) is the cell template
    tmpl_row = max(trs, key=lambda tr: len(tr.findall(f"{{{W}}}tc")))
    tmpl_cell = tmpl_row.findall(f"{{{W}}}tc")[0]
    span_cell = next(tc for tr in trs for tc in tr.findall(f"{{{W}}}tc")
                     if tc.find(f"{{{W}}}tcPr/{{{W}}}gridSpan") is not None)

    widths = [int(round(w / sum(WEIGHTS) * TEXT_BLOCK)) for w in WEIGHTS]
    widths[-1] += TEXT_BLOCK - sum(widths)

    grid = old.find(f"{{{W}}}tblGrid")
    for gc in grid.findall(f"{{{W}}}gridCol"):
        grid.remove(gc)
    for w in widths:
        ET.SubElement(grid, f"{{{W}}}gridCol").set(f"{{{W}}}w", str(w))
    tblPr = old.find(f"{{{W}}}tblPr")
    tblW = tblPr.find(f"{{{W}}}tblW")
    tblW.set(f"{{{W}}}w", str(TEXT_BLOCK))
    tblW.set(f"{{{W}}}type", "dxa")
    layout = tblPr.find(f"{{{W}}}tblLayout")
    layout.set(f"{{{W}}}type", "fixed")

    def styled_cell(template, text, width, span=None, bold=False):
        tc = copy.deepcopy(template)
        for r in tc.findall(f"{{{W}}}r"):
            tc.remove(r)
        tcpr = tc.find(f"{{{W}}}tcPr")
        for stale in tcpr.findall(f"{{{W}}}gridSpan"):
            tcpr.remove(stale)
        if span:
            ET.SubElement(tcpr, f"{{{W}}}gridSpan").set(f"{{{W}}}val", str(span))
        w_el = tcpr.find(f"{{{W}}}tcW")
        if w_el is None:
            w_el = ET.SubElement(tcpr, f"{{{W}}}tcW")
        w_el.set(f"{{{W}}}w", str(width))
        w_el.set(f"{{{W}}}type", "dxa")
        for para in tc.findall(f"{{{W}}}p")[1:]:
            tc.remove(para)
        para = tc.find(f"{{{W}}}p")
        for r in para.findall(f"{{{W}}}r"):
            para.remove(r)
        run = ET.SubElement(para, f"{{{W}}}r")
        rpr = ET.SubElement(run, f"{{{W}}}rPr")
        if bold:
            ET.SubElement(rpr, f"{{{W}}}b")
        t = ET.SubElement(run, f"{{{W}}}t")
        t.text = text
        t.set(XML_SPACE, "preserve")
        return tc

    def row(values, bold=False):
        if len(values) != NCOLS:
            raise SystemExit(f"row has {len(values)} cells: {values}")
        tr = ET.Element(f"{{{W}}}tr")
        trpr = tmpl_row.find(f"{{{W}}}trPr")
        if trpr is not None:
            tr.append(copy.deepcopy(trpr))
        for j, text in enumerate(values):
            tr.append(styled_cell(tmpl_cell, text, widths[j], bold=bold))
        return tr

    def span_row(text):
        tr = ET.Element(f"{{{W}}}tr")
        trpr = tmpl_row.find(f"{{{W}}}trPr")
        if trpr is not None:
            tr.append(copy.deepcopy(trpr))
        tr.append(styled_cell(span_cell, text, TEXT_BLOCK, span=NCOLS, bold=True))
        return tr

    # Panel A: Cuisine | Median | 95% CrI | Credibility | (blank)
    rows_a = [span_row(caps[0]),
              row(["Cuisine", "Median", "95% CrI", "Credibility", ""], bold=True)]
    for vals in a[1]:
        rows_a.append(row(vals + [""]))
    # Panel B: Predictor | Median | 95% CrI | Spread | Multiplier   (Credibility folded away)
    if len(b[0]) == 6:
        keep = [0, 1, 2, 3, 4]        # drop the trailing Credibility cell
    else:
        keep = list(range(NCOLS))
    rows_b = [span_row(caps[1]), row([b[0][k] for k in keep], bold=True)]
    for vals in b[1]:
        rows_b.append(row([vals[k] for k in keep]))
    # Panel C: Predictor | Credibly signed | Median range | Spread (IQR) | (blank)
    rows_c = [span_row(caps[2]),
              row(["Predictor", "Credibly signed", "Median range", "Spread (IQR)", ""], bold=True)]
    for vals in c[1]:
        rows_c.append(row(vals + [""]))

    for tr in trs:
        old.remove(tr)
    for tr in rows_a + rows_b + rows_c:
        old.append(tr)

    # Serialize the rebuilt table and splice it in place of the original <w:tbl>.
    # ET.register_namespace("w", W) above makes every element serialize as <w:...>, which is
    # the prefix the raw document uses throughout.
    prefix = "w:"
    new_tbl = ET.tostring(old, encoding="unicode")
    if not new_tbl.startswith(f"<{prefix}tbl"):
        raise SystemExit(f"rebuilt table does not start with <{prefix}tbl: {new_tbl[:40]}")
    s0, s1 = nth_tbl_span(src_xml, 4)
    xml = src_xml[:s0] + new_tbl + src_xml[s1:]
    zout = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "word/document.xml":
            data = xml
        zout.writestr(item, data)
    zout.close()

    chk = ET.fromstring(zipfile.ZipFile(out).read("word/document.xml"))
    t = [el for el in chk.find(f"{{{W}}}body").iter(f"{{{W}}}tbl")][3]
    datas = [tr for tr in t.findall(f"{{{W}}}tr")
             if len(tr.findall(f"{{{W}}}tc")) == NCOLS]
    spans = [tr for tr in t.findall(f"{{{W}}}tr")
             if len(tr.findall(f"{{{W}}}tc")) == 1]
    print(f"rows {len(t.findall(f'{{{W}}}tr'))} ({len(datas)} five-cell, {len(spans)} panel)")
    if len(spans) != 3 or len(datas) != 3 + len(a[1]) + len(b[1]) + len(c[1]):
        raise SystemExit("readback: unexpected row structure")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
