#!/usr/bin/env python3
"""Move the R6 joint-space block so Figure 8 is cited after Figure 7.

    python3 scripts/move_r6_joint_space.py LIVE.docx OUT.docx

The R6 section discussed the joint space (Figure 8) before the consensus slopes (Figure 7),
so the figure pointers ran out of order. Numbers were correct; only the reading order was
wrong.

The block to move is the H3 "The Joint Space of Orientation and Agreement" and its single
prose paragraph. It currently sits between "Which Cuisines Command Consensus" and
"Who Introduces Dispersion". It is moved to just before the H3 "Reading the Two Dimensions
Together", so the order becomes:

    Which Cuisines Command Consensus   (Figure 6)
    Who Introduces Dispersion
    Consensus Slopes across Cuisines   (Figure 7)
    The Joint Space of Orientation ... (Figure 8)
    Reading the Two Dimensions Together (Figure 8)

Both the heading and its paragraph move together, in order, as one unit. Nothing else is
touched; the figure images and captions stay where they are.
"""
import sys

import docx


def ptext(p):
    return p.text.strip()


def main(src, out):
    d = docx.Document(src)
    ps = d.paragraphs

    def find(text):
        hits = [p for p in ps if ptext(p) == text]
        if len(hits) != 1:
            raise SystemExit(f"expected one paragraph {text!r}, found {len(hits)}")
        return hits[0]

    head_el = find("The Joint Space of Orientation and Agreement")._element
    body_el = head_el.getnext()
    if body_el is None or not ptext_el(body_el).startswith("Read together, the two dimensions"):
        raise SystemExit("the paragraph after the joint-space heading is not its prose")
    target_el = find("Reading the Two Dimensions Together")._element

    # Guard: the target must come after the block, so this is a move forward, and the
    # Figure 7 discussion must lie between them.
    order = [i for i, p in enumerate(d.paragraphs) if p._element in (head_el, body_el, target_el)]
    if order != sorted(order) or len(order) != 3:
        raise SystemExit(f"unexpected block order: {order}")
    paras = d.paragraphs
    between = [ptext(p) for i, p in enumerate(paras) if order[0] < i < order[2]]
    if not any("Figure 7" in t for t in between):
        raise SystemExit("the Figure 7 discussion is not between the two blocks; refusing to move")

    parent = target_el.getparent()
    # re-insert the pair immediately before the target heading, preserving order
    parent.remove(head_el)
    parent.remove(body_el)
    target_el.addprevious(head_el)
    target_el.addprevious(body_el)

    d.save(out)
    print("moved: joint-space heading + paragraph, now immediately before "
          "'Reading the Two Dimensions Together'")


def ptext_el(el):
    W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    return "".join(t.text or "" for t in el.iter(f"{W}t")).strip()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
