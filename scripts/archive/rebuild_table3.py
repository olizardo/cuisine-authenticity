#!/usr/bin/env python3
"""Replace Table 3 with the programmatic build from cache/table3_consensus.md.

    python3 scripts/rebuild_table3.py LIVE.docx OUT.docx TABLE3.md

The two panels (B, C; Panel A retired into Figure 7 on 2026-12-05) become one table with a
spanning, bold panel row before each block, matching the generator's structure (Table 3
heading / Panel B rows / Panel C rows / Note). The old table, the loose "Panel B./C."
paragraphs, and any rows or headers left from the retired Panel A are removed. Cell text
comes from the generated markdown; table3_consensus.md is read the same way
sync_manuscript.py reads pipe tables.
"""
import copy
import sys
import zipfile
from xml.etree import ElementTree as ET

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

PANELS = [
    "Panel B. Global predictors of agreement (discrimination fixed effects, Model 4).",
    "Panel C. Cuisine-specific agreement slopes (net effect, Model 5).",
]


def ptext(el):
    return "".join(t.text or "" for t in el.iter(f"{{{W}}}t"))


def parse_md_tables(path):
    blocks, cur = [], []
    for line in open(path, encoding="utf8").read().splitlines():
        if line.strip().startswith("|"):
            cur.append(line.strip())
        elif cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    tables = []
    for blk in blocks:
        cells = [[c.strip() for c in row.strip("|").split("|")] for row in blk]
        header, body = cells[0], [r for r in cells[1:] if not set("".join(r)) <= set("-: ")]
        tables.append((header, body))
    return tables


def load_panels(md):
    """Read cache/table3_consensus.md, realigning each pipe table under its panel header.

    Two panels since 2026-12-05 (B, C); Panel A was retired into Figure 7."""
    blocks, cur = [], []
    for line in open(md, encoding="utf8").read().splitlines():
        if line.strip().startswith("|"):
            cur.append(line.strip())
        elif cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    parsed = []
    for blk in blocks:
        cells = [[c.strip() for c in row.strip("|").split("|")] for row in blk]
        header, body = cells[0], [r for r in cells[1:] if not set("".join(r)) <= set("-: ")]
        parsed.append((header, body))
    if len(parsed) != 2:
        raise SystemExit(f"expected 2 panel tables in {md}, found {len(parsed)}")
    (h_b, b), (h_c, c) = parsed
    return h_b, b, h_c, c


def main(src, out, md):
    zin = zipfile.ZipFile(src)
    root = ET.fromstring(zin.read("word/document.xml"))
    body = root.find(f"{{{W}}}body")
    tables = [el for el in body.iter(f"{{{W}}}tbl")]
    tbl = tables[3]
    # The earlier markdown sync put the three panels in as three separate tables with the
    # "Panel A./B./C." lines between them; those two extra tables are subsumed by the new
    # one and have to go, or the document shows the panels twice.
    for extra in tables[4:6]:
        if extra in list(body):
            body.remove(extra)

    h_b, b, h_c, c = load_panels(md)

    # A data row's column widths come from its own header's cells (authored proportions;
    # they sum to the text block). A flat division would misalign Panel C, whose four
    # columns are not equal, and format_figures_tables runs afterwards anyway.
    grid = tbl.find(f"{{{W}}}tblGrid")
    widths = [int(g.get(f"{{{W}}}w")) for g in grid.findall(f"{{{W}}}gridCol")]
    total = sum(widths)
    ncols = len(widths)

    # Template row for normal cells: a data row from the old table.
    old_rows = tbl.findall(f"{{{W}}}tr")
    template_row = old_rows[-1]
    base_cell = copy.deepcopy(template_row.findall(f"{{{W}}}tc")[0])

    def make_row(values, span=False, bold=False, col_w=None):
        """A table row. `values` is a list of cell strings, or one string for a
        spanning panel row. Cells are rebuilt from the template paragraph so the cell
        style (alignment, indent, size) carries over; bold is set explicitly."""
        tr = ET.Element(f"{{{W}}}tr")
        trpr = template_row.find(f"{{{W}}}trPr")
        if trpr is not None:
            tr.append(copy.deepcopy(trpr))
        texts = [values] if span else list(values)
        n = len(texts)
        if span:
            col_w = [total]
        elif col_w is None:
            col_w = [int(total / n)] * n
        for j, text in enumerate(texts):
            tc = copy.deepcopy(base_cell)
            for r in tc.findall(f"{{{W}}}r"):
                tc.remove(r)
            tcpr = tc.find(f"{{{W}}}tcPr")
            if tcpr is None:
                tcpr = ET.Element(f"{{{W}}}tcPr")
                tc.insert(0, tcpr)
            for stale in tcpr.findall(f"{{{W}}}rPr") + tcpr.findall(f"{{{W}}}gridSpan"):
                tcpr.remove(stale)
            w_el = tcpr.find(f"{{{W}}}tcW")
            if w_el is None:
                w_el = ET.SubElement(tcpr, f"{{{W}}}tcW")
            w_el.set(f"{{{W}}}w", str(col_w[j]))
            w_el.set(f"{{{W}}}type", "dxa")
            if span:
                ET.SubElement(tcpr, f"{{{W}}}gridSpan").set(f"{{{W}}}val", str(ncols))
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

    # Header cells are rebuilt through make_row too, so their widths come from the table
    # grid: Panel B is five cells under a six-column grid (trailing border column), Panel C
    # four. Grid columns are assigned to the non-credibility fields; the last column is the
    # sliver the generated header leaves unassigned, and any surplus goes to the last cell.
    def header_widths(n):
        if n == ncols:
            return list(widths)
        head, tail = widths[: n - 1], widths[n - 1:]
        return head + [sum(tail)]

    new_rows = [
        make_row(h_b, bold=True, col_w=header_widths(len(h_b))),
        make_row(PANELS[0], span=True, bold=True),
    ] + [make_row(r) for r in b] + [
        make_row(h_c, bold=True, col_w=header_widths(len(h_c))),
        make_row(PANELS[1], span=True, bold=True),
    ] + [make_row(r) for r in c]

    for tr in old_rows:
        tbl.remove(tr)
    for tr in new_rows:
        tbl.append(tr)

    # Drop every paragraph between the table and the note that is not the note, i.e. the
    # loose Panel A./B./C. lines the earlier markdown sync left behind.
    parent = {c: e for e in root.iter() for c in e}
    # Paragraph identity, not text: the new panel rows now carry the same text.
    keep = set(id(x) for tr in new_rows for x in tr.iter(f"{{{W}}}p"))
    for p in list(body.iter(f"{{{W}}}p")):
        if id(p) in keep or not ptext(p).startswith(("Panel B. Global",
                                                    "Panel C. Cuisine")):
            continue
        # A row-paragraph has no host among body children (it was already replaced when the
        # old rows were removed); removing it from the document root would drop the section.
        host = parent.get(p)
        if host is not None and host.tag == f"{{{W}}}body" and p in list(host):
            host.remove(p)

    xml = ET.tostring(root, encoding="UTF-8", xml_declaration=True)
    zout = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "word/document.xml":
            data = xml
        zout.writestr(item, data)
    zout.close()

    r2 = ET.fromstring(zipfile.ZipFile(out).read("word/document.xml"))
    t2 = [el for el in r2.find(f"{{{W}}}body").iter(f"{{{W}}}tbl")][3]
    rows = t2.findall(f"{{{W}}}tr")
    print("new table rows:", len(rows))
    for k in (0, 1, 2, 8, 9, 10, 12):
        tr = rows[k]
        cells = tr.findall(f"{{{W}}}tc")
        print(f"  row {k}:", len(cells), "|",
              " / ".join("".join(x.text or "" for x in tc.iter(f"{{{W}}}t"))[:70] for tc in cells))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
