"""Unit tests for docxkit on a synthetic document (no Drive, no real manuscript).

Run:  python3 scripts/mspipeline/test_docxkit.py   (or pytest)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import docx
from docx.shared import Inches

import docxkit as dk


def make_doc():
    d = docx.Document()
    d.add_paragraph("H1 TITLE")
    d.add_paragraph("First prose paragraph about something.")
    d.add_paragraph("Figure 7. Baseline consensus by cuisine.")
    d.add_paragraph("Prose citing Figure 7 and also Figure 9.")
    d.add_paragraph("Figure 9. Joint space.")
    d.add_paragraph("Last paragraph.")
    return d


# ---- text access -----------------------------------------------------------

def test_ptext_and_find_unique():
    d = make_doc()
    p = dk.find_unique(d, "First prose")
    assert p.text.startswith("First prose")
    try:
        dk.find_unique(d, "Figure")  # two captions start with it
        raise AssertionError("should have refused")
    except ValueError as e:
        assert "2 hits" in str(e)


def test_find_unique_zero_hits():
    d = make_doc()
    try:
        dk.find_unique(d, "absent anchor")
        raise AssertionError("should have refused")
    except ValueError:
        pass


# ---- text edits ------------------------------------------------------------

def test_set_text_preserves_formatting_and_runs():
    d = make_doc()
    p = dk.find_unique(d, "First prose")
    r1 = p.add_run(" extra")
    r1.bold = True
    dk.set_text(p, "Rewritten paragraph.")
    assert p.text == "Rewritten paragraph."
    assert len(p.runs) == 1
    assert p.style.name == d.paragraphs[1].style.name  # unchanged


def test_set_text_on_runless_paragraph():
    d = docx.Document()
    p = d.add_paragraph("")  # no runs at all
    dk.set_text(p, "Now it has text.")
    assert p.text == "Now it has text."


def test_append_sentence():
    d = make_doc()
    p = dk.find_unique(d, "First prose")
    dk.append_sentence(p, " Added sentence.")
    assert p.text.endswith("Added sentence.")
    # other paragraphs untouched
    assert dk.find_unique(d, "Last paragraph").text == "Last paragraph."


def test_delete_paragraph_and_table_after():
    d = make_doc()
    cap = dk.find_unique(d, "Figure 7.")
    t = d.add_table(rows=2, cols=2)
    cap._element.addnext(t._element)
    note = d.add_paragraph("Note. Agreement is the discrimination parameter.")
    t._element.addnext(note._element)
    n = dk.delete_after(cap, [dk.is_table,
                              lambda el: dk.is_note(el)])
    assert n == 2
    texts = [p.text for p in d.paragraphs]
    assert "Note. Agreement is the discrimination parameter." not in texts


# ---- images ----------------------------------------------------------------

def test_insert_image_after(tmp_path):
    # 1x1 red PNG
    import struct, zlib
    def png():
        def chunk(typ, data):
            c = struct.pack(">I", len(data)) + typ + data
            return c + struct.pack(">I", zlib.crc32(typ + data))
        ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00"))
                + chunk(b"IEND", b""))
    img = tmp_path / "tiny.png"
    img.write_bytes(png())

    d = make_doc()
    anchor = dk.find_unique(d, "Last paragraph")
    img_p, cap_p = dk.insert_image_after(
        d, anchor, str(img), "Figure 8. New forest.", width_inches=2.0)
    assert dk.has_image(img_p._element)
    assert cap_p.text == "Figure 8. New forest."
    assert cap_p.runs[0].bold
    # image immediately precedes caption, both after anchor
    assert img_p._element.getnext() is cap_p._element
    assert anchor._element.getnext() is img_p._element


# ---- renumbering -----------------------------------------------------------

def test_renumber_figures_captions_and_pointers():
    d = make_doc()
    dk.renumber_figures(d, {7: 8, 9: 10})
    texts = [p.text for p in d.paragraphs]
    assert any(t.startswith("Figure 8. Baseline") for t in texts)
    assert any(t.startswith("Figure 10. Joint") for t in texts)
    assert any("citing Figure 8 and also Figure 10" in t for t in texts)
    assert not any("Figure 7" in t or "Figure 9" in t for t in texts)


def test_renumber_no_double_application():
    d = make_doc()
    dk.renumber_figures(d, {7: 8, 8: 9})  # chained: 7->8 must not become 9
    texts = [p.text for p in d.paragraphs]
    assert any(t.startswith("Figure 8. Baseline") for t in texts)
    assert any(t.startswith("Figure 9. Joint") for t in texts)


def test_renumber_rewrites_captions_and_pointers():
    d = make_doc()
    dk.renumber_figures(d, {7: 8})
    texts = [p.text for p in d.paragraphs]
    assert any(t.startswith("Figure 8. Baseline") for t in texts)
    assert any("citing Figure 8" in t for t in texts)


def test_renumber_preserves_images(tmp_path):
    # regression: assigning run.text on a drawing run deletes the image
    import struct, zlib
    def png():
        def chunk(typ, data):
            return struct.pack(">I", len(data)) + typ + data + struct.pack(">I", zlib.crc32(typ + data))
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00")) + chunk(b"IEND", b""))
    img = tmp_path / "tiny.png"
    img.write_bytes(png())

    d = make_doc()
    anchor = dk.find_unique(d, "Last paragraph")
    d.add_paragraph("Prose citing Figure 7 and also Figure 9 again.")
    img_p, _ = dk.insert_image_after(d, anchor, str(img), "Figure 11. Temp.", width_inches=1.0)
    before = sum(1 for p in d.paragraphs if dk.has_image(p._element))
    dk.renumber_figures(d, {7: 8, 9: 10})
    after = sum(1 for p in d.paragraphs if dk.has_image(p._element))
    assert before == 1 and after == 1, "renumber must not delete drawings"
    assert any("citing Figure 8 and also Figure 10 again" in p.text for p in d.paragraphs)


# ---- typography ------------------------------------------------------------

def test_curly():
    assert dk.curly('He said "hi" and it\u2019s fine') == (
        "He said \u201chi\u201d and it\u2019s fine")
    assert dk.curly("don't") == "don\u2019t"
    assert "\u201c" in dk.curly('("quoted")')


# ---- style restoration -----------------------------------------------------

def test_restore_headings():
    d = make_doc()
    registry = [[1, "H1 TITLE"], [2, "Figure 7. Baseline consensus by cuisine."]]
    n = dk.restore_headings(d, registry)
    assert n == 2
    assert d.paragraphs[0].style.name == "Heading 1"
    assert dk.find_unique(d, "Figure 7.").style.name == "Heading 2"
    # prose untouched
    assert d.paragraphs[1].style.name != "Heading 1"


def test_restore_headings_repeated_title_same_level():
    d = make_doc()
    d.add_paragraph("H1 TITLE")  # second occurrence later in the doc
    registry = [[1, "H1 TITLE"], [1, "H1 TITLE"]]
    n = dk.restore_headings(d, registry)
    assert n == 2
    assert d.paragraphs[0].style.name == "Heading 1"
    assert d.paragraphs[-1].style.name == "Heading 1"


def test_restore_headings_missing_title_fails():
    d = make_doc()
    registry = [[1, "H1 TITLE"], [1, "NOT IN DOC"]]
    try:
        dk.restore_headings(d, registry)
        raise AssertionError("should have failed on missing title")
    except ValueError as e:
        assert "NOT IN DOC" in str(e)


def test_restore_headings_too_few_occurrences_fails():
    d = make_doc()  # only ONE "H1 TITLE" in the doc
    try:
        dk.restore_headings(d, [[1, "H1 TITLE"], [1, "H1 TITLE"]])
        raise AssertionError("should have failed on unconsumed pair")
    except ValueError as e:
        assert "no matching paragraph" in str(e)


def test_restore_headings_idempotent():
    d = make_doc()
    registry = [[1, "H1 TITLE"]]
    n1 = dk.restore_headings(d, registry)
    n2 = dk.restore_headings(d, registry)
    assert n1 == 1 and n2 == 0  # second pass changes nothing


# ---- image / table integration ---------------------------------------------

def test_has_image_false_on_plain_paragraph():
    d = make_doc()
    assert not dk.has_image(d.paragraphs[1]._element)


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
