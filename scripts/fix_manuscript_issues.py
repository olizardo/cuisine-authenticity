#!/usr/bin/env python3
"""Apply the non-Results repairs (Discussion verbs, the chief typo, curly quotes) and
Table 3's panel fix to a manuscript docx.

    python3 scripts/fix_manuscript_issues.py LIVE.docx OUT.docx TABLES3.md

Repairs, in order:
  1. "chief pole" -> "chef pole"                          (R4 intro, typo)
  2. "We show that elite culinary consumption" -> "We find that ..."  (Discussion)
  3. "Social conservatism pulls respondents toward institutionalized hierarchy and
     professional technique" -> a people-subject, state-verb sentence (Discussion)
  4. Straight quotes and apostrophes -> curly, whole document, via generate_references.
     Table 3 is handled separately, by scripts/rebuild_table3.py.
"""
import copy
import sys
import zipfile
from xml.etree import ElementTree as ET

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

TEXT_FIXES = [
    ("at the chief pole and near zero elsewhere",
     "at the chef pole and near zero elsewhere"),
    ("We show that elite culinary consumption instead organizes around two competing "
     "evaluative schemas.",
     "We find that elite culinary consumption instead organizes around two competing "
     "evaluative schemas."),
    ("Social conservatism pulls respondents toward institutionalized hierarchy and professional "
     "technique, and in subaltern cuisines it does so against the grain.",
     "Social conservatives are more likely to rate cuisines toward institutionalized hierarchy "
     "and professional technique, and in subaltern cuisines they do so against the grain."),
]


def ptext(p):
    return "".join(t.text or "" for t in p.iter(f"{{{W}}}t"))


def replace_text(p, old, new):
    for t in p.iter(f"{{{W}}}t"):
        if t.text and old in t.text:
            t.text = t.text.replace(old, new)
            t.set(XML_SPACE, "preserve")
            return True
    return False


def clone_paragraph(template_p, text):
    """A copy of template_p carrying only `text`, cleared of images/fields."""
    q = copy.deepcopy(template_p)
    for tag in ("w:r",):
        for r in q.findall(f"{{{W}}}r"):
            q.remove(r)
    # build a single run from the template's first run properties
    run = copy.deepcopy(template_p.find(f"{{{W}}}r")) if template_p.find(f"{{{W}}}r") is not None else None
    if run is None:
        run = ET.SubElement(q, f"{{{W}}}r")
    else:
        for child in list(run):
            if child.tag not in (f"{{{W}}}rPr", f"{{{W}}}t"):
                run.remove(child)
        q.append(run)
    t = run.find(f"{{{W}}}t")
    if t is None:
        t = ET.SubElement(run, f"{{{W}}}t")
    t.text = text
    t.set(XML_SPACE, "preserve")
    return q


def main(src, out):
    zin = zipfile.ZipFile(src)
    root = ET.fromstring(zin.read("word/document.xml"))
    ps = list(root.iter(f"{{{W}}}p"))

    # 1-3: text repairs
    hits = {old[:40]: 0 for old, _ in TEXT_FIXES}
    for p in ps:
        for old, new in TEXT_FIXES:
            if replace_text(p, old, new):
                hits[old[:40]] += 1
    print("text repairs:", hits)

    # 4: Table 3 is rebuilt from its generated markdown by scripts/rebuild_table3.py,
    # which also removes the loose Panel paragraphs. Nothing to do here.

    xml = ET.tostring(root, encoding="UTF-8", xml_declaration=True)

    # 5: curly quotes on the whole document text (generate_references owns the normalizer)
    sys.path.insert(0, "scripts")
    from generate_references import curly_quotes  # noqa: E402

    r2 = ET.fromstring(xml)
    for t in r2.iter(f"{{{W}}}t"):
        if t.text and ('"' in t.text or "'" in t.text):
            t.text = curly_quotes(t.text)
    xml = ET.tostring(r2, encoding="UTF-8", xml_declaration=True)

    zout = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "word/document.xml":
            data = xml
        zout.writestr(item, data)
    zout.close()

    r3 = ET.fromstring(zipfile.ZipFile(out).read("word/document.xml"))
    txt = "".join(t.text or "" for t in r3.iter(f"{{{W}}}t"))
    print("straight double:", txt.count('"'), "straight single:", txt.count("'"))
    print("chief pole present:", "chief pole" in txt, "| paragraphs:", len(list(r3.iter(f"{{{W}}}p"))))
    tbl = [el for el in r3.iter(f"{{{W}}}tbl")]
    print("tables:", len(tbl))
    if len(tbl) > 3:
        print("| table 3 rows:", len(tbl[3].findall(f"{{{W}}}tr")))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
