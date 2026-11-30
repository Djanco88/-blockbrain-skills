"""Role styles from the deck: colours and font come from an explicit palette, the deck theme, or the colours the
slides actually use."""

import colorsys
from collections import Counter

from lxml import etree
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn

A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NSMAP = {"a": A, "p": "http://schemas.openxmlformats.org/presentationml/2006/main"}
SCHEME = {"bg1": "lt1", "tx1": "dk1", "bg2": "lt2", "tx2": "dk2"}


def _rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i : i + 2], 16) / 255 for i in (0, 2, 4))


def lum(c):
    def f(v):
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = map(f, _rgb(c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def blend(a, b, t):
    """t of a, 1 - t of b."""
    return "#" + "".join(
        f"{round((t * x + (1 - t) * y) * 255):02x}" for x, y in zip(_rgb(a), _rgb(b))
    )


def sat(c):
    return colorsys.rgb_to_hls(*_rgb(c))[2]


def hue_far(a, b):
    ha, la, _ = colorsys.rgb_to_hls(*_rgb(a))
    hb, lb, _ = colorsys.rgb_to_hls(*_rgb(b))
    dh = min(abs(ha - hb), 1 - abs(ha - hb))
    return dh > 0.06 or abs(la - lb) > 0.25


def _hex(value):
    return "#" + value.lower()


# ---------- the deck theme ----------


def _theme(slide):
    """Colour scheme (already mapped through the master's clrMap, so `bg1` is the background), minor font."""
    master = slide.slide_layout.slide_master
    theme = etree.fromstring(master.part.part_related_by(RT.THEME).blob)
    colors = {}
    for slot in theme.find(".//a:clrScheme", NSMAP):
        name = etree.QName(slot).localname
        colors[name] = _hex(
            _slot(slot) or ("000000" if name in ("dk1", "dk2") else "FFFFFF")
        )
    clr_map = master._element.find(qn("p:clrMap"))
    for alias, slot in SCHEME.items():
        colors[alias] = colors[
            clr_map.get(alias, slot) if clr_map is not None else slot
        ]
    minor = theme.find(".//a:minorFont/a:latin", NSMAP)
    font = minor.get("typeface") if minor is not None else None
    return colors, font or "Arial"


def _slot(slot):
    """The hex of a scheme slot written as srgbClr or sysClr with lastClr; None for the other forms (prstClr
    names a colour, it is no hex)."""
    srgb, system = slot.find("a:srgbClr", NSMAP), slot.find("a:sysClr", NSMAP)
    if srgb is not None:
        return srgb.get("val")
    return system.get("lastClr") if system is not None else None


def _tint(c, el):
    """`c` with the lumMod/lumOff that PowerPoint's theme colour shades add."""
    mod, off = el.find("a:lumMod", NSMAP), el.find("a:lumOff", NSMAP)
    if c is None or (mod is None and off is None):
        return c
    h, light, s = colorsys.rgb_to_hls(*_rgb(c))
    light *= int(mod.get("val")) / 100000 if mod is not None else 1
    light += int(off.get("val")) / 100000 if off is not None else 0
    rgb = colorsys.hls_to_rgb(h, min(max(light, 0), 1), s)
    return "#" + "".join(f"{round(v * 255):02x}" for v in rgb)


def _color(parent, colors):
    """(#rrggbb, is_scheme) of the colour element inside `parent`, or None."""
    if parent is None:
        return None
    srgb = parent.find("a:srgbClr", NSMAP)
    if srgb is not None:
        return _tint(_hex(srgb.get("val")), srgb), False
    scheme = parent.find("a:schemeClr", NSMAP)
    if scheme is not None and scheme.get("val") != "phClr":
        return _tint(colors.get(scheme.get("val")), scheme), True
    return None


def color(parent, colors):
    """The #rrggbb of the colour element inside `parent`, theme colours resolved; None for none."""
    found = _color(parent, colors)
    return found[0] if found else None


# ---------- the colours the slides use ----------


def _shapes(slide):
    for el in slide.shapes._spTree.iter(qn("p:sp"), qn("p:cxnSp")):
        c_nv_pr = el.find(".//" + qn("p:cNvPr"))
        if c_nv_pr is not None and c_nv_pr.get("name", "").startswith("dg:"):
            continue
        ext = el.find(qn("p:spPr") + "/" + qn("a:xfrm") + "/" + qn("a:ext"))
        if ext is None:
            continue
        yield el, int(ext.get("cx")), int(ext.get("cy"))


def usage(slides, colors):
    """Fill and line area painted with theme colours vs hard-coded ones, the hard-coded colours by area, run
    colours and typefaces by text length."""
    scheme_area, srgb_area = 0, 0
    fills, runs, fonts = Counter(), Counter(), Counter()
    for slide in slides:
        for el, w, h in _shapes(slide):
            sp_pr = el.find(qn("p:spPr"))
            line = sp_pr.find("a:ln", NSMAP)
            painted = [(_color(sp_pr.find("a:solidFill", NSMAP), colors), w * h)]
            if (
                sp_pr.find("a:solidFill", NSMAP) is None
                and sp_pr.find("a:noFill", NSMAP) is None
            ):
                painted.append(
                    (_color(el.find("p:style/a:fillRef", NSMAP), colors), w * h)
                )
            if line is not None:
                painted.append(
                    (
                        _color(line.find("a:solidFill", NSMAP), colors),
                        2 * (w + h) * int(line.get("w") or 12700),
                    )
                )
            for found, area in painted:
                if found is None or found[0] is None:
                    continue
                if found[1]:
                    scheme_area += area
                    continue
                srgb_area += area
                fills[found[0]] += area
            for r in el.iter(qn("a:r")):
                text = len(r.findtext(qn("a:t")) or "")
                r_pr = r.find(qn("a:rPr"))
                found = (
                    _color(r_pr.find("a:solidFill", NSMAP), colors)
                    if r_pr is not None
                    else None
                )
                if found and found[0] and not found[1]:
                    runs[found[0]] += text
                latin = r_pr.find("a:latin", NSMAP) if r_pr is not None else None
                if latin is not None and not latin.get("typeface", "+").startswith("+"):
                    fonts[latin.get("typeface")] += text
    return scheme_area, srgb_area, fills, runs, fonts


def _background(slide, colors):
    """The hard-coded slide background on the slide, its layout or master, else a full-bleed shape."""
    for part in (slide, slide.slide_layout, slide.slide_layout.slide_master):
        found = _color(
            part._element.find("p:cSld/p:bg/p:bgPr/a:solidFill", NSMAP), colors
        )
        if found and found[0]:
            return found[0]
    width, height = (
        slide.part.package.presentation_part.presentation.slide_width,
        slide.part.package.presentation_part.presentation.slide_height,
    )
    for el, w, h in _shapes(slide):
        found = _color(el.find("p:spPr/a:solidFill", NSMAP), colors)
        if found and found[0] and w * h >= 0.9 * width * height:
            return found[0]
    return None


# ---------- roles ----------


def roles(bg, text, candidates, muted_fill, font):
    """Role styles. Palette slots are not reliable (white or black accents, a coloured 'dark 1'), so accents are
    filtered by contrast against the background and the text, and de-duplicated by hue; saturated ones first."""
    candidates = [a for a in candidates if sat(a) >= 0.2] + [
        a for a in candidates if sat(a) < 0.2
    ]
    accents = []
    for a in candidates:
        if (
            contrast(a, bg) >= 2.2
            and contrast(a, text) >= 1.4
            and all(hue_far(a, o) for o in accents)
        ):
            accents.append(a)
    accents = accents or [text]
    primary = accents[0]
    secondary = accents[1] if len(accents) > 1 else blend(primary, bg, 0.55)
    link = accents[2] if len(accents) > 2 else primary
    muted = (
        muted_fill
        if muted_fill and contrast(muted_fill, text) > 4 and muted_fill != bg
        else blend(text, bg, 0.08)
    )
    return {
        "font": font,
        "node": {"fill": bg, "line": blend(text, bg, 0.7), "text": text},
        "roles": {
            "primary": {"accent": primary},
            "secondary": {"accent": secondary},
            "emphasis": {"accent": primary, "fill": text, "text": bg, "line": text},
            "muted": {
                "fill": muted,
                "line": blend(text, bg, 0.35),
                "text": blend(text, bg, 0.6),
            },
            "gap": {"plain": True},
            "link": {"edge": link, "label": link},
        },
        "edge": {"line": text, "label": text},
        "palette": {"background": bg, "text": text, "accents": accents},
    }


def _normal(value):
    value = value.strip().lower()
    return value if value.startswith("#") else "#" + value


def _readable_text(colors, bg):
    """The theme's text colour that stands out most on `bg`; its light colours when the slide is dark."""
    return max(
        (colors["tx1"], colors["tx2"], colors["bg1"], colors["bg2"]),
        key=lambda c: contrast(c, bg),
    )


def deck_theme(slide, palette=None):
    """Role styles for a diagram on `slide`, and a line saying where the palette came from. `scheme` holds the
    theme colours, to resolve the ones users pick from the theme."""
    theme, source = _deck_theme(slide, palette)
    theme["scheme"] = _theme(slide)[0]
    return theme, source


def _deck_theme(slide, palette):
    colors, minor = _theme(slide)
    if palette:
        bg = _normal(palette.get("background") or colors["bg1"])
        text = _normal(palette.get("text") or _readable_text(colors, bg))
        theme = roles(
            bg,
            text,
            [_normal(c) for c in palette.get("accents") or []]
            or [colors[f"accent{i}"] for i in range(1, 7)],
            None,
            palette.get("font") or minor,
        )
        return theme, "palette argument"
    slides = list(slide.part.package.presentation_part.presentation.slides)
    scheme_area, srgb_area, fills, runs, fonts = usage(slides, colors)
    if srgb_area > scheme_area:
        bg = next(
            (b for s in [slide, *slides] if (b := _background(s, colors))),
            colors["bg1"],
        )
        text = max(
            (c for c, _ in runs.most_common(3)),
            key=lambda c: contrast(c, bg),
            default=None,
        )
        text = text or _readable_text(colors, bg)
        accents = [c for c, area in fills.most_common() if area and c not in (bg, text)]
        font = fonts.most_common(1)[0][0] if fonts else minor
        return roles(bg, text, accents, None, font), "colours used on the slides"
    bg = _background(slide, colors) or colors["bg1"]
    text = _readable_text(colors, bg)
    # The other text colour is often the brand colour.
    other = [c for c in (colors["tx1"], colors["tx2"]) if c != text and sat(c) >= 0.2]
    accents = other + [colors[f"accent{i}"] for i in range(1, 7)]
    return roles(bg, text, accents, colors["bg2"], minor), "deck theme"


def describe(theme, source):
    p = theme["palette"]
    return f"pptx_diagrams palette ({source}): background {p['background']}, text {p['text']}, accents {', '.join(p['accents'])}, font {theme['font']}"
