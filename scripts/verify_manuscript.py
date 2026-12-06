#!/usr/bin/env python3
"""Post-upload verification for the manuscript docx.

    python3 scripts/verify_manuscript.py DOCX [--expect-headings N] [--expect-tables N]

Run on the *re-downloaded* Google file, never on the local build. Prints one line
per check and exits non-zero if any fails. Checks:

  structure   paragraph / heading counts, breakdown by heading level, tables, drawings
  text        no straight quotes, no known stale strings, references count
  slots       every Results prose slot present by its opening words (content anchors)
  table 3     row/column counts and full-width grid for each of the three panel tables

The anchor list here is the contract the install scripts use; keep them in step.
"""
import argparse
import collections
import sys
import zipfile

from xml.etree import ElementTree as ET

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
TEXT_BLOCK = 9360

# Each Results prose slot, keyed by its opening words. The install script resolves
# slots by these same anchors and refuses to run if one is missing.
SLOT_ANCHORS = [
    "We evaluate predictive fit",
    "Because the relaxed threshold",
    "Held at their sample means",
    # Omar's 2026-12-05 ~23:41Z edit merged the R2 tier-extent paragraph into the
    # "Held at their sample means" umbrella paragraph; the standalone opener is gone.
    "Note. The figures combine the six boundary-specific estimates",
    # R3's six H3 headers and their five separate body paragraphs were removed
    # 2026-12-05: the five mechanism paragraphs merged into one (its opener is
    # "Across all eighteen specifications"), sociodemographic controls kept as a
    # headerless paragraph (its opener unchanged).
    "Across all eighteen specifications",
    "People who attend highbrow arts events more often are about 32 percent",
    "Respondents who prefer the exotic and the authentic are about 20 percent",
    # 2026-12-05 ~23:59Z: Omar merged/reworded the sociodemographic characteristics paragraph.
    # Omar's 2026-12-05 23:06Z edit merged the R4 instrument and reliability-tail
    # paragraphs into one; the anchor list tracks the merged paragraph.
    # 2026-12-05: the estimator/interval/specification-count machinery moved to a
    # note under Figure 4; the main-text paragraph now opens on the regions.
    "We group the seven response categories",
    "Social conservatives are far more likely to rate a cuisine as a developed",
    "People with more formal education are about 36 percent",
    "People who attend highbrow arts events more often are about 32 percent",
    "Respondents who prefer the exotic and the authentic are about 20 percent",
    "People with more diverse friendship networks are about 24 percent",
    "The pooled ranges and the region-by-region changes",
    "Social conservatives are more likely to rate a cuisine toward the chef pole in thirteen",
    "Respondents with more education are more likely to rate a cuisine",
    "People who attend highbrow arts events are more likely to rate a cuisine",
    "People with more diverse networks are more likely to rate",
    "The results so far describe",
    "The cuisines that command the most",
    "Read together, the two dimensions",
    "Social conservatism is the strongest",
    "Agreement is lower among social conservatives",
]

STALE = [
    "chief pole",
    "We show that elite",
    "Social conservatism pulls",
    "raise the odds of a rating",
    "Does the Mechanism Vary",
    "is disconfirmed",
    "The sociodemographic anchors",
    "keeps its sign",
]


def body_paragraphs(root):
    parent = {c: e for e in root.iter() for c in e}

    def in_table(p):
        q = parent.get(p)
        while q is not None:
            if q.tag == f"{{{W}}}tbl":
                return True
            q = parent.get(q)
        return False

    return [p for p in root.find(f"{{{W}}}body").iter(f"{{{W}}}p") if not in_table(p)]


def ptext(el):
    return "".join(t.text or "" for t in el.iter(f"{{{W}}}t"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("--expect-headings", type=int, default=50)
    ap.add_argument("--expect-tables", type=int, default=4)
    args = ap.parse_args()

    root = ET.fromstring(zipfile.ZipFile(args.docx).read("word/document.xml"))
    body = root.find(f"{{{W}}}body")
    ps = body_paragraphs(root)
    all_text = ptext(root)
    failures = []

    def report(ok, label, detail):
        print(f"{'PASS' if ok else 'FAIL'}  {label:34s} {detail}")
        if not ok:
            failures.append(label)

    levels = collections.Counter()
    for p in ps:
        st = p.find(f"./{{{W}}}pPr/{{{W}}}pStyle")
        v = st.get(f"{{{W}}}val") if st is not None else "normal"
        # Google re-serializes style ids in mixed case ("heading1", "Heading2") from save to
        # save, so key them case-insensitively and title-case them for the breakdown.
        levels[v.lower() if v.lower().startswith("heading") else v] += 1
    for k in [k for k in levels if isinstance(k, str) and k.lower().startswith("heading")]:
        levels["H" + k[-1]] += levels.pop(k)
    n_headings = sum(levels[f"H{i}"] for i in range(1, 5))
    report(n_headings == args.expect_headings, "heading count",
           f"{n_headings} (1-4: {levels['H1']}/{levels['H2']}/{levels['H3']}/{levels['H4']})")
    # Registry-derived style census: the registry is the source of truth for the
    # per-level counts (it moves with structural edits; see heading_registry.json).
    import json as _json
    try:
        reg = _json.load(open("docs/manuscript/reorg/heading_registry.json"))
        want_levels = collections.Counter(l for l, _ in reg)
        report(all(levels[f"H{i}"] == want_levels.get(i, 0) for i in range(1, 5)),
               "heading styles intact",
               "/".join(f"H{i}={levels[f'H{i}']}" for i in range(1, 5)))
    except (OSError, ValueError):
        report(levels["H1"] == 8 and levels["H2"] == 15 and levels["H3"] == 25 and levels["H4"] <= 1,
               "heading styles intact",
               "/".join(f"H{i}={levels[f'H{i}']}" for i in range(1, 5)))

    tables = list(body.iter(f"{{{W}}}tbl"))
    report(len(tables) == args.expect_tables, "table count", str(len(tables)))
    drawings = len(list(body.iter(f"{{{W}}}drawing")))
    # Expected count derives from the figure registry (single source of truth):
    # 13 through the R4 install; 14 once the R6 agreement forest lands (Fig 8).
    try:
        import json
        reg = json.load(open("docs/manuscript/reorg/figure_registry.json"))
        want_drawings = len(reg)
    except (OSError, ValueError):
        want_drawings = 14
    report(drawings == want_drawings, "drawing count", str(drawings))
    report(all_text.count('"') == 0 and all_text.count("'") == 0, "straight quotes",
           f'double {all_text.count(chr(34))}, single {all_text.count(chr(39))}')

    found = [s for s in STALE if s in all_text]
    report(not found, "no stale strings", ", ".join(found) or "none")

    # Anchors may legitimately repeat (a phrase can close one paragraph and open another), so
    # each must open at least one paragraph, not exactly one.
    missing = [a for a in SLOT_ANCHORS if not any(ptext(p).startswith(a) for p in ps)]
    report(not missing, "Results slot anchors present", f"{len(SLOT_ANCHORS) - len(missing)}/{len(SLOT_ANCHORS)}")

    # Table 3 is ONE table with a uniform five-column grid (2026-12-05). Google merges
    # adjacent tables on import and rebuilds the grid on save, so the only layout that
    # survives the round trip has the same cell count in every data row; the two panel
    # rows are the only spanning rows. Panel A (baseline by cuisine) was retired into
    # Figure 7 on 2026-12-05. Expected: 1 caption + 6 (B) + 6 (C) = 13 rows.
    if len(tables) >= 4:
        t3 = tables[3]
        rows = t3.findall(f"{{{W}}}tr")
        cells = [len(r.findall(f"{{{W}}}tc")) for r in rows]
        panels = [r for r in rows if len(r.findall(f"{{{W}}}tc")) == 1
                  and r.find(f"./{{{W}}}tc/{{{W}}}tcPr/{{{W}}}gridSpan") is not None]
        report(len(rows) == 13, "Table 3 rows", str(len(rows)))
        report(len(panels) == 2, "Table 3 panel rows", str(len(panels)))
        a_rows = [r for r in rows if "Panel A." in "".join(t.text or "" for t in r.iter(f"{{{W}}}t"))]
        boost = [r for r in rows if "Baseline agreement by cuisine" in "".join(t.text or "" for t in r.iter(f"{{{W}}}t"))]
        report(not a_rows and not boost, "no Panel A rows", f"{len(a_rows) + len(boost)}")
        report(all(c == 5 for r, c in zip(rows, cells) if c != 1),
               "Table 3 uniform five cells", " ".join(map(str, cells)))
        grid = t3.find(f"{{{W}}}tblGrid")
        widths = [int(g.get(f"{{{W}}}w")) for g in grid.findall(f"{{{W}}}gridCol")]
        report(sum(widths) == TEXT_BLOCK and len(widths) == 5, "Table 3 grid width",
               f"{sum(widths)} twips across {len(widths)} columns")

    print()
    print(f"{'ALL CHECKS PASS' if not failures else str(len(failures)) + ' FAILED'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
