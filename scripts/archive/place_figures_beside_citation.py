#!/usr/bin/env python3
"""Move figures beside the paragraph that first cites them.

    python3 scripts/place_figures_beside_citation.py LIVE.docx OUT.docx

Moves, each as an image+caption pair:

  Figure 3  end of R3 (after Sociodemographic Characteristics)  -> after the R3 intro paragraph
  Figure 4  end of R3                                            -> after "Ideology (H2, H3)" ¶ in R3
  Figure 5  end of R4                                            -> after the R4 intro (second ¶)
  Figure 5a end of R5                                            -> after "Social Conservatism across Cuisines" ¶
  Figure 5b end of R5                                            -> after "Education across Cuisines" ¶
  Figure 5c end of R5                                            -> after "Practices and Dispositions" ¶
  Figure 5d end of R5                                            -> after "Practices and Dispositions" ¶
  Figure 5e end of R5                                            -> after "Cosmopolitan Capital across Cuisines" ¶
  Figure 6  R6 block after Table 3                               -> after "Which Cuisines Command Consensus" ¶
  Figure 7  R6 block after Table 3                               -> after "Consensus Slopes across Cuisines" ¶

Figure 8 and Figures 1-2 are already beside their first citation.

Every element is located by text. The script refuses to run if any caption is missing, if a caption
is not directly preceded by an image, or if an anchor paragraph is missing or ambiguous.
"""
import sys
import docx

A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'


def has_image(p):
    return bool(p._element.findall('.//' + A + 'blip'))


def find_para(ps, stub, exact=False):
    hits = [i for i, p in enumerate(ps)
            if (p.text.strip() == stub if exact else p.text.strip().startswith(stub))]
    if len(hits) != 1:
        raise SystemExit(f"anchor {stub!r}: {len(hits)} hits (need exactly 1)")
    return hits[0]


def find_caption(ps, stub):
    """Return (image_el, caption_el) for the caption opening with `stub`."""
    i = find_para(ps, stub)
    cap = ps[i]
    prev = ps[i - 1]
    if not has_image(prev):
        raise SystemExit(f"caption {stub!r} at {i} is not preceded by an image")
    return prev._element, cap._element


# (caption stub, anchor paragraph stub that the figure should follow)
MOVES = [
    ("Figure 3. Cross-specification",
     "The tables combine the six boundary-specific estimates"),
    ("Figure 4. Social conservatism and economic",
     "Across all eighteen specifications, social conservatives"),
    ("Figure 5. How one standard deviation",
     "We read reliability across the relaxed specifications"),
    ("Figure 5a. Ideology cuisine slopes.",
     "Social conservatives are more likely to rate a cuisine toward the chef pole in thirteen"),
    ("Figure 5b. Cultural capital cuisine slopes.",
     "Respondents with more education are more likely to rate a cuisine toward the chef pole in twelve"),
    ("Figure 5c. Dining practices cuisine slopes.",
     "People who attend highbrow arts events are more likely to rate a cuisine toward the chef pole in eleven"),
    ("Figure 5d. Taste dispositions cuisine slopes.",
     "People who attend highbrow arts events are more likely to rate a cuisine toward the chef pole in eleven"),
    ("Figure 5e. Cosmopolitan capital cuisine slopes.",
     "People with more diverse networks are more likely to rate a cuisine toward the chef pole in most"),
    ("Figure 6. Baseline consensus by cuisine",
     "The cuisines that command the most agreement"),
    ("Figure 7. Cuisine-specific consensus slopes",
     "Social conservatism reduces agreement in all fifteen cuisines"),
]


def main(src, out):
    d = docx.Document(src)
    ps = d.paragraphs

    # Resolve every pair BEFORE mutating, so a failure leaves the file untouched.
    plan = []
    seen = set()
    for cap_stub, anchor_stub in MOVES:
        img_el, cap_el = find_caption(ps, cap_stub)
        anchor = ps[find_para(ps, anchor_stub)]
        key = (id(img_el), id(anchor._element))
        if key in seen:
            raise SystemExit(f"duplicate target: {cap_stub}")
        seen.add(key)
        if img_el.getparent() is not anchor._element.getparent():
            raise SystemExit(f"{cap_stub}: image and anchor have different parents")
        if anchor._element is img_el or anchor._element is cap_el:
            raise SystemExit(f"{cap_stub}: anchor would be inside the moved pair")
        plan.append((cap_stub, img_el, cap_el, anchor._element))

    # For the 5c/5d pair the anchors are identical: 5d must land after 5c. Apply in
    # list order; addnext on the anchor then addnext on 5c's caption-element keeps the
    # order c then d because each new element is inserted immediately after the anchor,
    # pushing the previous insertion down. Handle that explicitly.
    for n, (cap_stub, img_el, cap_el, anchor_el) in enumerate(plan):
        if n > 0 and plan[n - 1][3] is anchor_el:
            # same anchor as previous move: insert after the previously moved caption
            prev_cap = plan[n - 1][2]
            prev_cap.addnext(cap_el)
            prev_cap.addnext(img_el)
        else:
            anchor_el.addnext(cap_el)
            anchor_el.addnext(img_el)

    d.save(out)

    # Verify: re-open and print the resulting order of captions and headings.
    chk = docx.Document(out)
    order = []
    for p in chk.paragraphs:
        t = p.text.strip()
        if t.startswith('Figure ') or (p.style.name or '').startswith('Heading'):
            order.append(t[:52])
    print(f"moved {len(plan)} figures")
    for line in order:
        print("  ", line)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
