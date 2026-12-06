"""docxkit — small, tested helpers for surgical edits on the manuscript docx.

Every manuscript-affecting script in mspipeline goes through this module so the
OpenXML mechanics (run preservation, anchor lookup, image insertion, figure
renumbering, style restoration) are defined and unit-tested in exactly one place.

Conventions carried over from the audited scripts:
  * Text is located by content anchors (opening words), never by paragraph index.
  * set_text writes into runs[0] and drops the other runs, keeping paragraph
    formatting — same behaviour install_results_prose.py relied on.
  * renumber_figures is a single pass with sentinels, so no number is applied twice.
  * restore_headings applies a level→titles registry by exact text match; anything
    not in the registry is left untouched (never flattened to body prose).
"""
from __future__ import annotations

import copy
import re

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


# --------------------------------------------------------------------------
# text access
# --------------------------------------------------------------------------

def ptext(el) -> str:
    """Full visible text of a paragraph element (runs + any nested w:t)."""
    return "".join(t.text or "" for t in el.iter(f"{W}t"))


def body_paragraphs(doc):
    """Body-level paragraphs only (skips table cells and drawing textboxes)."""
    parent = {child: el for el in doc.element.body.iter() for child in el}

    def nested(el):
        par = parent.get(el)
        while par is not None and par is not doc.element.body:
            if par.tag in (f"{W}tbl", f"{W}txbxContent"):
                return True
            par = parent.get(par)
        return False

    return [p for p in doc.element.body.iter(f"{W}p") if not nested(p)]


def find_unique(doc_or_ps, stub: str):
    """The single paragraph whose text starts with `stub`. Refuses 0 or >1 hits."""
    ps = doc_or_ps.paragraphs if hasattr(doc_or_ps, "paragraphs") else doc_or_ps
    hits = [p for p in ps if p.text.strip().startswith(stub)]
    if len(hits) != 1:
        raise ValueError(f"anchor {stub!r}: {len(hits)} hits (need exactly 1)")
    return hits[0]


def find_all(ps, stub: str):
    """Every paragraph whose text starts with `stub`, in document order."""
    return [p for p in ps if p.text.strip().startswith(stub)]


# --------------------------------------------------------------------------
# text edits
# --------------------------------------------------------------------------

def set_text(p, text: str) -> None:
    """Write `text` into runs[0], drop the remaining runs; paragraph formatting kept.

    Refuses paragraphs that carry a drawing: dropping the other runs would delete
    the image (python-docx run.text assignment replaces run children wholesale).
    """
    if has_image(p._element if hasattr(p, "_element") else p):
        raise ValueError("set_text: paragraph carries an image; refusing")
    if not p.runs:
        p.add_run("")
    p.runs[0].text = text
    for r in p.runs[1:]:
        r._element.getparent().remove(r._element)


def append_sentence(p, text: str) -> None:
    """Append `text` to the paragraph's last run without touching other runs."""
    if not p.runs:
        p.add_run("")
    p.runs[-1].text = p.runs[-1].text.rstrip() + text


def delete_paragraph(p) -> None:
    el = p._element if hasattr(p, "_element") else p
    parent = el.getparent()
    if parent is not None:
        parent.remove(el)


def delete_after(p, predicates) -> int:
    """Delete the elements immediately following `p` while any predicate holds.

    Used to remove a caption's table / note trailing furniture in one motion.
    """
    el = p._element
    n = 0
    while True:
        nxt = el.getnext()
        if nxt is None:
            break
        if not any(pred(nxt) for pred in predicates):
            break
        el.getparent().remove(nxt)
        n += 1
    return n


def is_table(el) -> bool:
    return el.tag == f"{W}tbl"


def is_note(el, openers=("Note. Agreement", "Note. Consensus")) -> bool:
    if el.tag != f"{W}p":
        return False
    return ptext(el).strip().startswith(openers)


# --------------------------------------------------------------------------
# images
# --------------------------------------------------------------------------

def has_image(el) -> bool:
    return bool(el.findall(".//" + A + "blip"))


def insert_image_after(doc, anchor_p, image_path: str, caption: str,
                       width_inches: float = 6.0, bold_caption: bool = True):
    """Insert an image paragraph + bold caption paragraph right after `anchor_p`.

    The two new paragraphs are deep copies of the anchor with their runs removed,
    so they inherit the anchor's paragraph style/spacing. Returns the new
    (image_p, caption_p).
    """
    img_el = copy.deepcopy(anchor_p._element)
    cap_el = copy.deepcopy(anchor_p._element)
    for el in (img_el, cap_el):
        for child in list(el):
            if child.tag == f"{W}r":
                el.remove(child)
    anchor_p._element.addnext(cap_el)
    anchor_p._element.addnext(img_el)

    # re-resolve through python-docx so we get live Paragraph wrappers
    ps = list(doc.paragraphs)
    i = next(k for k, p in enumerate(ps) if p._element is img_el)
    img_p, cap_p = ps[i], ps[i + 1]
    img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    img_p.paragraph_format.first_line_indent = Inches(0)
    img_p.add_run().add_picture(image_path, width=Inches(width_inches))
    cap_p.paragraph_format.first_line_indent = Inches(0)
    run = cap_p.add_run(curly(caption))
    run.bold = bold_caption
    return img_p, cap_p


# --------------------------------------------------------------------------
# renumbering
# --------------------------------------------------------------------------

_NUM_RE = re.compile(r"^Figure (\d+)([a-e]?)\.")


def figure_captions(doc_or_ps):
    """(paragraph, number:int|None, panel:str) for every 'Figure N.' caption."""
    ps = doc_or_ps.paragraphs if hasattr(doc_or_ps, "paragraphs") else doc_or_ps
    out = []
    for p in ps:
        m = _NUM_RE.match(p.text.strip())
        if m:
            out.append((p, int(m.group(1)), m.group(2)))
    return out


def renumber_figures(doc, mapping: dict, pointers=True) -> None:
    """Renumber figure captions and in-prose pointers in one sentinel pass.

    mapping: old number -> new number, e.g. {8: 9, 9: 10}.

    Operates on w:t text nodes, NEVER on python-docx run.text: assigning
    `run.text` on a run that carries a w:drawing deletes the image from the
    document (the failure that cost the manuscript its figures on 2026-12-05).
    Text nodes cannot contain drawings, so they are safe. A sentinel pass
    guarantees no renumbered value is renumbered again. Known limitation,
    inherited from the audited scripts: a "Figure N" string split across runs
    is not matched; captions are single-run in practice and the verifier's
    caption census catches any straggler.
    """
    if not mapping:
        return
    sentinel = {old: f"\u00a7{old}\u00a7" for old in mapping}

    def pass1(text):
        for old in mapping:
            text = text.replace(f"Figure {old}", sentinel[old])
        return text

    def pass2(text):
        for old, new in mapping.items():
            text = text.replace(sentinel[old], f"Figure {new}")
        return text

    targets = [t for t in doc.element.body.iter(f"{W}t") if t.text]
    for t in targets:
        if "Figure" in t.text:
            t.text = pass1(t.text)
    for t in targets:
        if "\u00a7" in t.text:
            t.text = pass2(t.text)


# --------------------------------------------------------------------------
# typography
# --------------------------------------------------------------------------

def curly(s: str) -> str:
    """Straight quotes -> curly, matching the manuscript's typography."""
    s = re.sub(r'(^|[\s(\[—–])"', lambda m: m.group(1) + "\u201c", s)
    s = s.replace('"', "\u201d")
    return s.replace("'", "\u2019")


# --------------------------------------------------------------------------
# style restoration
# --------------------------------------------------------------------------

def restore_headings(doc, pairs, matched: list | None = None) -> int:
    """Apply an ordered registry of (level, title) pairs by exact paragraph text.

    The registry is a document-order list like [[1, "INTRODUCTION"], [2, "Political
    Ideology"], ...]. Titles may repeat at the same or different levels; each
    occurrence in the document consumes the NEXT unused pair with that title, so
    order matters and is verified. Every pair must be consumed. Returns the
    number of styles changed.
    """
    # python-docx keys builtin styles by display name ("Heading 1"), not style id.
    styles = {1: "Heading 1", 2: "Heading 2", 3: "Heading 3", 4: "Heading 4"}
    pending = [list(pair) for pair in pairs]

    n = 0
    for p in doc.paragraphs:
        text = p.text.strip()
        if not text:
            continue
        idx = next((i for i, (lvl, title) in enumerate(pending) if title == text), None)
        if idx is None:
            continue
        level, _title = pending.pop(idx)
        style_name = styles[level]
        if p.style is None or p.style.name != style_name:
            try:
                p.style = doc.styles[style_name]
            except KeyError:
                raise ValueError(f"style {style_name!r} missing from the document")
            n += 1
    if matched is not None:
        consumed = [title for _, title in pairs]
        matched.extend((t, t in consumed) for t in {t for _, t in pairs})
    if pending:
        raise ValueError("registry headings with no matching paragraph: "
                         + "; ".join(f"H{lvl}:{title}" for lvl, title in pending))
    return n
