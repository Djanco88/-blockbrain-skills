"""Diagrams from D2 text, laid out by TALA and drawn as native, editable shapes styled from the deck.

from pptx_diagrams import add_diagram, read_diagram

add_diagram(slide, "api -> db: reads", Inches(1), Inches(1.5), Inches(8), Inches(4))
d2 = read_diagram(slide, "d1")  # edit, then add_diagram(..., keep_positions=True)
"""

import itertools
import math
import re

from . import layout, shapes, source
from .checks import check_diagram, check_source, print_warnings
from .layout import D2Error
from .source import BASE_FONT
from .theme import deck_theme, describe, roles

__all__ = ["D2Error", "add_diagram", "read_diagram"]


def add_diagram(
    slide, d2, left, top, width, height, *, id="d1", palette=None, keep_positions=False
):
    """Lay out `d2` in the left/top/width/height area (EMU) and draw it as native shapes named `dg:<id>:...`,
    replacing the shapes of a previous diagram with the same id. `palette` ({"accents": [...], "text",
    "background", "font"}) overrides the colours read from that diagram or the deck. With `keep_positions`, boxes
    already on the slide stay where they are and arrows whose ends did not move keep their path. Returns the new
    shapes."""
    if not re.fullmatch(r"[\w-]+", id):
        raise ValueError(f"id {id!r}: use letters, digits, '_' or '-'")
    shapes.check_ungrouped(slide, id)
    d2 = source.join_broken_strings(d2)
    check_source(d2)
    d2 = source.mark_classes(d2)
    theme, origin = _theme(slide, id, palette)
    placed = (
        _kept(slide, d2, id, theme, left, top, width, height)
        if keep_positions
        else None
    )
    if placed is None:
        d, k = _fresh(d2, width, height, theme["font"], flip=not keep_positions)
        layout.stretch(d, k, width, height)
        placed = d, k, *_centre(d, k, left, top, width, height)
    d, k, ox, oy = placed
    source.resolve_rows(d, d2)
    check_diagram(d, d2)
    old = [shape._element for _, _, shape in shapes.diagram_shapes(slide, id)]
    created = _draw(slide, d, theme, id, k, ox, oy)
    # The redrawn diagram takes the old one's place in the z-order, under the shapes that were above it.
    anchor = old[0].getprevious() if old else None
    for el in old:
        el.getparent().remove(el)
    if anchor is not None:
        for shape in reversed(created):
            anchor.addnext(shape._element)
    print_warnings(d, k)
    print(describe(theme, origin))
    return created


def read_diagram(slide, id, *, palette=None):
    """D2 for the `dg:<id>:` shapes on the slide, with the text, roles and colours the user may have edited.
    Roles are read against the colours the diagram was drawn with, or `palette` when given. Positions are not in
    the text: `add_diagram(..., keep_positions=True)` keeps them."""
    shapes.check_ungrouped(slide, id)
    theme, _ = _theme(slide, id, palette)
    d, _ = shapes.read(slide, id, theme)
    if d is None:
        raise ValueError(
            f"no diagram {id!r} on this slide: its shapes are named dg:{id}:..."
        )
    return source.to_d2(d, positions=False)


def _draw(slide, d, theme, id, k, ox, oy):
    """shapes.draw, leaving the slide as it was when drawing fails."""
    tree = slide.shapes._spTree
    before = set(tree)
    try:
        return shapes.draw(slide, d, theme, id, k, ox, oy)
    except BaseException:
        for el in [el for el in tree if el not in before]:
            tree.remove(el)
        raise


def _theme(slide, id, palette):
    """Role styles for diagram `id`, and where they came from: the palette argument, else the deck's or, for a
    diagram already on the slide, the colours it was drawn with when they explain its shapes better."""
    theme, origin = deck_theme(slide, palette)
    drawn = None if palette else shapes.drawn_palette(slide, id, theme)
    if drawn is None:
        return theme, origin
    bg, text, accents, font = drawn
    best = shapes.explained(slide, id, theme)
    # The colours do not tell which accent is primary and which secondary: try every order.
    for order in itertools.permutations(accents):
        other = roles(bg, text, list(order), None, font)
        other["scheme"] = theme["scheme"]
        score = shapes.explained(slide, id, other)
        if score > best:
            best, theme, origin = score, other, "the diagram already on the slide"
    # Fonts do not tell roles apart: keep the diagram's whichever colours win.
    if font != theme["font"]:
        theme, origin = {**theme, "font": font}, "the diagram already on the slide"
    return theme, origin


def _fresh(d2, width, height, font, flip, fill=0.5, small_pt=12, gain=1.15):
    """Lay out `d2` and fit it to the area. With `flip`, a diagram that fills less than `fill` of the area with
    box text under `small_pt` (below what reads comfortably on a slide) is also laid out the other way round,
    and that version is kept when its text is at least `gain` times larger."""
    d = layout.layout(d2, width, height, font=font)
    k = layout.fit(d, width, height)
    x0, y0, x1, y1 = d.bbox
    pt = BASE_FONT * k / 12700
    other = source.flipped(d2) if flip else None
    if (
        other is None
        or pt >= small_pt
        or (x1 - x0) * (y1 - y0) * k * k >= fill * width * height
    ):
        return d, k
    try:
        d_other = layout.layout(other[0], width, height, font=font)
    except D2Error:
        return d, k
    k_other = layout.fit(d_other, width, height)
    pt_other = BASE_FONT * k_other / 12700
    if pt_other < pt * gain:
        return d, k
    print(
        f"pptx_diagrams: laid out with direction: {other[1]}, which fits larger text ({pt_other:.0f} pt vs {pt:.0f} pt)"
    )
    return d_other, k_other


def _centre(d, k, left, top, width, height):
    """Where the diagram's origin goes so that, scaled by `k`, it sits in the middle of the area."""
    x0, y0, x1, y1 = d.bbox
    x = left + (width - (x1 - x0) * k) / 2 - x0 * k
    y = top + (height - (y1 - y0) * k) / 2 - y0 * k
    return x, y


def _room(old, width, height):
    """The area (0, 0, width, height) grown to cover the old diagram's box `old`."""
    return min(0, old[0]), min(0, old[1]), max(width, old[2]), max(height, old[3])


def _inside(bbox, old, width, height, slack=0.01):
    """True when `bbox` fits in the area (0, 0, width, height) grown to cover the old diagram."""
    x0, y0, x1, y1 = _room(old, width, height)
    sx, sy = (x1 - x0) * slack, (y1 - y0) * slack
    return (
        bbox[0] >= x0 - sx
        and bbox[1] >= y0 - sy
        and bbox[2] <= x1 + sx
        and bbox[3] <= y1 + sy
    )


def _on_slide(slide, bbox, k, left, top):
    """True when `bbox`, drawn at scale `k` from (left, top), stays on the slide."""
    prs = slide.part.package.presentation_part.presentation
    return (
        left + bbox[0] * k >= 0
        and top + bbox[1] * k >= 0
        and left + bbox[2] * k <= prs.slide_width
        and top + bbox[3] * k <= prs.slide_height
    )


# ---------- keep_positions ----------


def _kept(slide, d2, id, theme, left, top, width, height):
    """(diagram, scale, x, y) laid out around the boxes already on the slide, or None to lay out afresh."""
    old, k = shapes.read(slide, id, theme, left, top)
    if old is None:
        return None
    if source.skips_pinning(d2):
        print(
            "pptx_diagrams: tables, classes and sequence diagrams cannot keep positions; laid out again"
        )
        return None
    d = _relayout(d2, old, width, height, theme["font"])
    if d is None:
        return None
    if _inside(d.bbox, old.bbox, width / k, height / k):
        return d, k, left, top
    if _on_slide(slide, d.bbox, k, left, top):
        print(
            "pptx_diagrams: kept the positions, but the diagram now reaches past its area: check it does not cover other shapes"
        )
        return d, k, left, top
    layout.squeeze(d, _room(old.bbox, width / k, height / k))
    if _inside(d.bbox, old.bbox, width / k, height / k):
        print(
            "pptx_diagrams: the new boxes did not fit around the kept positions, so the gaps between boxes were closed up to make room"
        )
        return d, k, left, top
    print(
        "pptx_diagrams: the diagram outgrew its area with the kept positions, so it was scaled to fit again"
    )
    k = layout.fit(d, width, height)
    return d, k, *_centre(d, k, left, top, width, height)


def _relayout(d2, old, width, height, font):
    """Lay out `d2` with every box that was already drawn pinned where it is (in the old diagram's units), then
    give back their path to arrows whose two ends did not move. New and relabelled boxes are sized for their
    text in `font`. None when nothing can be kept."""
    new = layout.parse(layout.render(source.repair_classes(d2), seed=1))
    containers = old.containers | new.containers
    kept = {
        key: n
        for key, n in old.nodes.items()
        if key in new.nodes
        and key not in containers
        and n.kind not in ("lane", "table")
        and new.nodes[key].kind != "table"
    }
    if not kept:
        return None
    pins = _kept_pins(kept, new, containers)
    # d2 rejects a negative top or left, e.g. a box the user dragged above the area: lay out with every
    # top-level pin moved by (dx, dy), then move the result back.
    top = [p for key, p in pins.items() if not source.parent(key)]
    dx = max(0, -min((p[0] for p in top), default=0))
    dy = max(0, -min((p[1] for p in top), default=0))
    pins = {
        key: (x + dx, y + dy) if not source.parent(key) else (x, y)
        for key, (x, y) in pins.items()
    }
    lines = []
    for key, (x, y) in pins.items():
        lines += [
            f"{source.quoted(key)}.top: {round(y)}",
            f"{source.quoted(key)}.left: {round(x)}",
        ]
        n = kept.get(key)
        if n is not None and n.kind != "text" and _same_text(n, new.nodes[key]):
            lines += [
                f"{source.quoted(key)}.width: {round(n.w)}",
                f"{source.quoted(key)}.height: {round(n.h)}",
            ]
    if not source.has_sizes(d2):
        same = {k for k, n in kept.items() if _same_text(n, new.nodes[k])}
        for key, (w, h) in layout.box_sizes(new, font, set(new.nodes) - same).items():
            lines += [
                f"{source.quoted(key)}.width: {round(w)}",
                f"{source.quoted(key)}.height: {round(h)}",
            ]
    try:
        d = layout.layout(
            d2.rstrip("\n") + "\n" + "\n".join(lines) + "\n",
            width,
            height,
            pinned=True,
            font=font,
        )
    except D2Error as e:  # e.g. a box kept inside a grid container
        print(
            f"pptx_diagrams: could not keep the positions, laid out again: {str(e)[:200]}"
        )
        return None
    _translate(d, -dx, -dy)
    _keep_edges(d, old, kept)
    layout.beside_lines(d)
    return d


def _same_text(old, new):
    """Whether a kept box still fits its text: same label, size and weight."""
    return (old.label, round(old.size), old.bold) == (
        new.label,
        round(new.size),
        new.bold,
    )


def _translate(d, dx, dy):
    """Move the boxes and arrows by (dx, dy) layout units (never a sequence diagram: those are not pinned)."""
    for n in d.nodes.values():
        n.x, n.y = n.x + dx, n.y + dy
        n.label_y = n.label_y + dy if n.label_y is not None else None
    for e in d.edges:
        e.points = [(x + dx, y + dy) for x, y in e.points]
        e.label_at = (e.label_at[0] + dx, e.label_at[1] + dy) if e.label_at else None
    x0, y0, x1, y1 = d.bbox
    d.bbox = (x0 + dx, y0 + dy, x1 + dx, y1 + dy)


def _kept_pins(kept, new, containers):
    """top/left for every kept box and every container around one. A top-level pin is absolute; TALA places a
    pinned child at its container's top-left + PAD + its pin, so containers sit PAD above and left of their
    first child."""
    at = {key: (n.x, n.y) for key, n in kept.items()}
    for key in sorted(containers, key=lambda c: -c.count(".")):
        kids = [at[c] for c in at if source.parent(c) == key]
        if kids and key in new.nodes:
            at[key] = (
                min(p[0] for p in kids) - source.PAD,
                min(p[1] for p in kids) - source.PAD,
            )
    pins = {}
    for key, (x, y) in at.items():
        if source.parent(key) and source.parent(key) not in at:
            continue  # its container is not pinned, so neither is it
        px, py = (
            at.get(source.parent(key), (-source.PAD, -source.PAD))
            if source.parent(key)
            else (-source.PAD, -source.PAD)
        )
        pins[key] = (x - px - source.PAD, y - py - source.PAD)
    return pins


def _keep_edges(d, old, kept, moved=1.5, touch=8):
    """Boxes that stayed put take back their exact place (pins are whole units), and arrows between two of them
    keep the path they had, which may have been routed around boxes that are still there, unless a box now sits
    on that path."""
    for key, n in d.nodes.items():
        o = old.nodes.get(key)
        if o is None or o.kind == "lane":
            continue
        # A kept note holds its pin, but d2 centres it on its own text width rather than on our estimate.
        note = key in kept and o.kind == n.kind == "text" and _same_text(o, n)
        if not note and _moved(n, o) > moved:
            continue
        n.label_y = n.label_y + o.y - n.y if n.label_y is not None else None
        n.x, n.y, n.w, n.h = o.x, o.y, o.w, o.h
    before = {}
    for e in old.edges:
        before.setdefault((e.src, e.dst), []).append(e)
    seen = {}
    for e in d.edges:
        n = seen[(e.src, e.dst)] = seen.get((e.src, e.dst), -1) + 1
        olds = before.get((e.src, e.dst), [])
        if n >= len(olds) or e.src not in kept or e.dst not in kept:
            continue
        o = olds[n]
        a, b = kept[e.src], kept[e.dst]
        if (
            any(_moved(d.nodes[key], kept[key]) > 0 for key in (e.src, e.dst))
            or o.label != e.label
        ):
            continue
        if _gap(o.points[0], a) > touch or _gap(o.points[-1], b) > touch:
            continue  # the user moved a box after the arrow was drawn
        if layout.crossed_boxes(d, e.src, e.dst, o.points):
            continue  # a box added or moved since now sits on the old path
        e.points, e.label_at = o.points, o.label_at or e.label_at


def _moved(n, o):
    return max(abs(n.x - o.x), abs(n.y - o.y), abs(n.w - o.w), abs(n.h - o.h))


def _gap(p, n):
    dx = max(n.x - p[0], 0, p[0] - n.x - n.w)
    dy = max(n.y - p[1], 0, p[1] - n.y - n.h)
    return math.hypot(dx, dy)
