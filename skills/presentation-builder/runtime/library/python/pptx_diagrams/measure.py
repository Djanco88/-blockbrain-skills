"""Text widths in the deck's font. D2 measures labels in its own narrow font, so boxes it sizes are too small
for the text PowerPoint draws; boxes are sized from these widths instead."""

import functools
import json
import unicodedata
from pathlib import Path

from fontTools.ttLib import TTFont

FONT_DIRECTORY = Path(__file__).resolve().parent.parent.parent / ".bundled"
# Bundled fonts with the same widths as common deck fonts.
SUBSTITUTES = {
    "arial": "liberation sans",
    "helvetica": "liberation sans",
    "arial narrow": "liberation sans narrow",
    "times new roman": "liberation serif",
    "courier new": "liberation mono",
    "calibri": "carlito",
    "cambria": "caladea",
    "georgia": "gelasio",
}
# Arial's advance widths, in thousandths of an em, for " " to "~": the measure when the deck font is not bundled.
ARIAL = {
    True: [
        278,
        333,
        474,
        556,
        556,
        889,
        722,
        238,
        333,
        333,
        389,
        584,
        278,
        333,
        278,
        278,
        556,
        556,
        556,
        556,
        556,
        556,
        556,
        556,
        556,
        556,
        333,
        333,
        584,
        584,
        584,
        611,
        975,
        722,
        722,
        722,
        722,
        667,
        611,
        778,
        722,
        278,
        556,
        722,
        611,
        833,
        722,
        778,
        667,
        778,
        722,
        667,
        611,
        722,
        667,
        944,
        667,
        667,
        611,
        333,
        278,
        333,
        584,
        556,
        333,
        556,
        611,
        556,
        611,
        556,
        333,
        611,
        611,
        278,
        278,
        556,
        278,
        889,
        611,
        611,
        611,
        611,
        389,
        556,
        333,
        611,
        556,
        778,
        556,
        556,
        500,
        389,
        280,
        389,
        584,
    ],  # fmt: skip
    False: [
        278,
        278,
        355,
        556,
        556,
        889,
        667,
        191,
        333,
        333,
        389,
        584,
        278,
        333,
        278,
        278,
        556,
        556,
        556,
        556,
        556,
        556,
        556,
        556,
        556,
        556,
        278,
        278,
        584,
        584,
        584,
        556,
        1015,
        667,
        667,
        722,
        722,
        667,
        611,
        778,
        722,
        278,
        500,
        667,
        556,
        833,
        722,
        778,
        667,
        778,
        722,
        667,
        611,
        722,
        667,
        944,
        667,
        667,
        611,
        278,
        278,
        278,
        469,
        556,
        333,
        556,
        556,
        500,
        556,
        556,
        278,
        556,
        556,
        222,
        222,
        500,
        222,
        833,
        556,
        556,
        556,
        556,
        333,
        500,
        278,
        556,
        500,
        722,
        500,
        500,
        500,
        334,
        260,
        334,
        584,
    ],  # fmt: skip
}
# An unknown font may be wider than Arial.
UNKNOWN = 1.08
# A box label is a bold title line, then smaller regular subtitle lines, LINE font sizes apart.
SUBTITLE = 0.75
LINE = 1.2
# Room between a box's text and its edges, in font sizes.
PAD_X, PAD_Y = 0.6, 0.5
MIN_W = 3.5  # the narrowest box, in text sizes
# The share of a shape's width and height its text can use.
SHARE = {
    "diamond": (0.6, 0.45),
    "oval": (0.8, 0.65),
    "hexagon": (0.75, 1.0),
    "parallelogram": (0.8, 1.0),
    "cylinder": (1.0, 0.7),
}


def width(line, size, font=None, bold=True):
    """Width of one line of text drawn at `size` in `font`, in the units of `size`."""
    advance = _advances((font or "Arial").strip().lower(), bool(bold))
    return size * sum(advance(c) for c in line)


def widest(lines, size, font=None, bold=True):
    return max((width(s, size, font, bold) for s in lines), default=0.0)


def text_box(label, size, font=None, bold=None):
    """(w, h) of a box's label: a bold title line, then subtitle lines. `bold` sets every line's weight."""
    title, *rest = label.split("\n")
    w = max(
        width(title, size, font, True if bold is None else bold),
        widest(rest, size * SUBTITLE, font, bool(bold)),
    )
    return w, size * LINE * (1 + SUBTITLE * len(rest))


def box_size(kind, label, size, font=None, bold=None):
    """(w, h) of a `kind` box that fits its label with room around it."""
    w, h = text_box(label, size, font, bold)
    share_w, share_h = SHARE.get(kind, (1.0, 1.0))
    w, h = w / share_w + 2 * PAD_X * size, h / share_h + 2 * PAD_Y * size
    return max(w + PAD_X * size if kind == "page" else w, MIN_W * size), h


def room(kind, w, size):
    """The width a `kind` box `w` wide has for its text."""
    if kind == "page":
        w -= PAD_X * size
    return (w - 2 * PAD_X * size) * SHARE.get(kind, (1.0, 1.0))[0]


@functools.cache
def _faces():
    """(family, bold) -> path of the upright bundled face.

    Opening every face on the skill's lazy mount costs tens of seconds, so the faces come from
    the index the build writes beside them; a payload built without one has each face opened.
    """
    try:
        index = json.loads((FONT_DIRECTORY / "fonts.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return _scan_faces()
    faces = {}
    for name, face in sorted(index.items()):
        if face["style"] in ("regular", "bold"):
            faces.setdefault((face["family"].lower(), face["style"] == "bold"), FONT_DIRECTORY / name)
    return faces


def _scan_faces():
    faces = {}
    for path in sorted(FONT_DIRECTORY.glob("*.ttf")):
        try:
            font = TTFont(path, lazy=True)
            family = font["name"].getDebugName(1)
            selection = font["OS/2"].fsSelection
        except Exception:  # an unreadable font is measured as Arial
            continue
        if family and not selection & 0x01:
            faces.setdefault((family.lower(), bool(selection & 0x20)), path)
    return faces


@functools.cache
def _advances(family, bold):
    """Character -> advance width in ems."""
    family = SUBSTITUTES.get(family, family)
    faces = _faces()
    path = faces.get((family, bold))
    # A family with no bold face is drawn as faux bold, a little wider.
    scale = 1.0 if path or (family, not bold) not in faces else 1.05
    path = path or faces.get((family, not bold))
    if path is None:
        table, scale = ARIAL[bold], 1.0 if family == "liberation sans" else UNKNOWN
        return lambda c: (
            table[ord(c) - 32] / 1000 * scale if " " <= c <= "~" else _missing(c)
        )
    font = TTFont(path, lazy=True)
    em = font["head"].unitsPerEm
    metrics = font["hmtx"].metrics
    widths = {
        code: metrics[glyph][0] / em * scale
        for code, glyph in font.getBestCmap().items()
        if glyph in metrics
    }
    return lambda c: widths[ord(c)] if ord(c) in widths else _missing(c)


def _missing(c):
    """A character the font does not have, drawn from a fallback font: wide for CJK, about average otherwise."""
    if unicodedata.combining(c):
        return 0.0
    return 1.0 if unicodedata.east_asian_width(c) in "WF" else 0.6
