"""Rebuild Table 3 as a single 5-column table ( Panels A/B/C share one grid).

Usage: python3 scripts/rebuild_table3_5col.py LIVE.docx OUT.docx TABLE3.md

The previous split approach failed because Google Docs merges adjacent tables and
rebuilds the shared grid on save. This rebuild keeps one w:tbl but pads the shorter
panels with an empty column so every row has 5 cells and the grid is fixed at 5 cols.

The resulting table will have one caption row, then the body rows. The grid is
proportional: [3.0, 2.0, 4.0, 3.0, 1.0] for Panel A (4 real + 1 empty), [3.2, 1.7, 3.1,
1.7, 2.0] for Panel B, [3.2, 4.0, 2.4, 2.4, 1.0] for Panel C.
"""
import copy
import sys
import zipfile
from xml.etree import ElementTree as ET

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
TEXT_BLOCK = 9360

WEIGHTS = {
    "A": [3.0, 2.0, 4.0, 3.0, 1.0],  # Panel A: 4 real + 1 empty
    "B": [3.2, 1.7, 3.1, 1.7, 2.0],  # Panel B: 5 real
    "C": [3.2, 4.0, 2.4, 2.4, 1.0],  # Panel C: 4 real + 1 empty
}


def ptext(el):
    return "".join(t.text or "" for t in el.iter(f"{{{W}}}t"))


def load_md(md):
    """Panel captions (3), then 3 pipe tables."""
    lines = [l.strip() for l in open(md, encoding="utf8").read().splitlines()]
    blocks, cur = [], []
    for line in lines:
        if line.startswith("|"):
            cur.append(line)
        elif cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    if len(blocks) != 3:
        raise SystemExit(f"expected 3 pipe tables in {md}, found {len(blocks)}")
    tables = []
    for blk in blocks:
        cells = [[c.strip() for c in r.strip("|").split("|")] for r in blk]
        header = cells[0]
        body = [r for r in cells[1:] if not set("".join(r)) <= set("-: ")]
        tables.append((header, body))
    caps = [l for l in lines if l.startswith("Panel ")]
    if len(caps) != 3:
        raise SystemExit(f"expected 3 panel captions, found {len(caps)}")
    return caps, tables


def rebuild_table(template_tbl, caps, tables):
    """A single w:tbl with one caption row and 3 panel bodies."""
    tbl = copy.deepcopy(template_tbl)
    for tr in tbl.findall(f"{{{W}}}tr"):
        tbl.remove(tr)

    # Grid: fix width at TEXT_BLOCK, 5 columns, proportional
    grid = tbl.find(f"{{{W}}}tblGrid")
    for gc in grid.findall(f"{{{W}}}gridCol"):
        grid.remove(gc)
    widths = [int(round(w / sum(WEIGHTS["A"]) * TEXT_BLOCK)) for w in WEIGHTS["A"]]
    widths[-1] += TEXT_BLOCK - sum(widths)
    for w in widths:
        ET.SubElement(grid, f"{{{W}}}gridCol").set(f"{{{W}}}w", str(w))

    # tblW + fixed layout
    tblPr = tbl.find(f"{{{W}}}tblPr")
    tblW = tblPr.find(f"{{{W}}}tblW")
    if tblW is None:
        tblW = ET.SubElement(tblPr, f"{{{W}}}tblW")
    tblW.set(f"{{{W}}}w", str(TEXT_BLOCK))
    tblW.set(f"{{{W}}}type", "dxa")
    layout = tblPr.find(f"{{{W}}}tblLayout")
    if layout is None:
        layout = ET.SubElement(tblPr, f"{{{W}}}tblLayout")
    layout.set(f"{{{W}}}type", "fixed")

    # row template: first data row
    src_rows = template_tbl.findall(f"{{{W}}}tr")
    tmpl_row = src_rows[1]
    tmpl_cell = tmpl_row.findall(f"{{{W}}}tc")[0]

    def row(values, bold, span=False):
        tr = ET.Element(f"{{{W}}}tr")
        trpr = tmpl_row.find(f"{{{W}}}trPr")
        if trpr is not None:
            tr.append(copy.deepcopy(trpr))
        if span:
            values = [values]
        widths_ = [TEXT_BLOCK] if span else widths
        for j, text in enumerate(values):
            print(f"loop j={j}, text={text[:30] if len(text)>30 else text}")
            print(f"loop after j={j}, values={values}")
            tc = copy.deepcopy(tmpl_cell)
            # Clear the template text
            for r in tc.findall(f"{{{W}}}r"):
                tc.remove(r)
            tcpr = tc.find(f"{{{W}}}tcPr")
            if tcpr is None:
                tcpr = ET.Element(f"{{{W}}}tcPr")
                tc.insert(0, tcpr)
            for stale in tcpr.findall(f"{{{W}}}gridSpan"):
                tcpr.remove(stale)
            if span:
                ET.SubElement(tcpr, f"{{{W}}}gridSpan").set(f"{{{W}}}val", "5")
            w_el = tcpr.find(f"{{{W}}}tcW")
            if w_el is None:
                w_el = ET.SubElement(tcpr, f"{{{W}}}tcW")
            w_el.set(f"{{{W}}}w", str(widths_[j]))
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
            tr.append(tc)
        return tr

    # Caption row
    r0=tbl.append(row(caps[0], True, span=True))
    print(f"appended panel A caption")

    # Panel A: 4 columns + 1 empty, pad header to 5 cols
    a = tables[0]
    hdr_a = list(a[0]) + [""]
    tbl.append(row(hdr_a, True))
    for r in a[1]:
        if len(r) < 4:
            r = list(r) + [""] * (4 - len(r))
        if len(r) > 4:
            r = r[:4]
        tbl.append(row(list(r) + [""], False))

    # Panel B: 5 columns
    b = tables[1]
    tbl.append(row(b[0], True))
    print(f"appended panel B caption")
    for r in b[1]:
        if len(r) < 5:
            r = list(r) + [""] * (5 - len(r))
        if len(r) > 5:
            r = r[:5]
        tbl.append(row(r, False))

    # Panel C: 4 columns + 1 empty, pad header to 5 cols
    c = tables[2]
    print(f"built panel C, hdr={c[0]}")
    hdr_c = list(c[0]) + [""]
    tbl.append(row(hdr_c, True))
    print(f"appended panel C caption")
    for r in c[1]:
        if len(r) < 4:
            r = list(r) + [""] * (4 - len(r))
        if len(r) > 4:
            r = r[:4]
        tbl.append(row(list(r) + [""], False))

    return tbl


def main(src, out, md):
    caps, tables = load_md(md)
    zin = zipfile.ZipFile(src)
    root = ET.fromstring(zin.read("word/document.xml"))
    body = root.find(f"{{{W}}}body")
    children = list(body)

    tbls = [el for el in body.iter(f"{{{W}}}tbl")]
    if len(tbls) < 4:
        raise SystemExit(f"expected at least 4 tables, found {len(tbls)}")
    old = tbls[3]
    idx = children.index(old)

    cap = next(el for el in children[idx - 1:] if ptext(el).strip().startswith("Table 3."))
    note_el = next(el for el in children[idx + 1:] if ptext(el).strip().startswith("Note."))

    lo, hi = children.index(cap), children.index(note_el)
    for el in children[lo:hi + 1]:
        body.remove(el)

    new_tbl = rebuild_table(old, caps, tables)
    print(f"new_tbl has {len(new_tbl.findall(f"{W}tr"))} trs")
    at = children.index(cap) if cap in children else lo
    body.insert(at, new_tbl)

    xml = ET.tostring(root, encoding="UTF-8", xml_declaration=True)
    zout = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "word/document.xml":
            data = xml
        zout.writestr(item, data)
    zout.close()

    chk = ET.fromstring(zipfile.ZipFile(out).read("word/document.xml"))
    tables = [el for el in chk.find(f"{{{W}}}body").iter(f"{{{W}}}tbl")]
    sizes = [len(t.findall(f"{{{W}}}tr")) for t in tables]
    print("table row counts:", sizes)
    if len(tables) != 4 or sizes[3] != 29:  # 1 caption + 15 data rows
        raise SystemExit(f"readback: expected 4 tables with 16 rows in Table 3, got {sizes}")
    print("rebuild Table 3 with 5-column grid")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
