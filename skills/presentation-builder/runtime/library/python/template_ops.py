"""Helpers for building new slides from an uploaded template's layouts.

``inspect_template`` summarises the theme, layouts, and sample slides a plan needs.
``placeholder`` finds a slide's placeholder by role, ``fill_text`` writes paragraphs
into it, ``take_box`` swaps it for a chart, table, or picture, and
``remove_empty_placeholders`` deletes the ones left unused.
``add_footers`` adds the layout's footer, slide-number, and optionally date placeholders.
``leftover_template_text`` lists what still shows the template's prompts or samples.
``prompt_placeholders`` turns text boxes into empty placeholders that prompt with their
text, for a template the user fills in.
"""

import copy
import re
from collections import Counter

from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.enum.text import PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.oxml.shapes.autoshape import CT_Shape
from pptx.shapes.group import GroupShape

import slide_ops

__all__ = [
    "add_footers",
    "fill_text",
    "inspect_template",
    "leftover_template_text",
    "placeholder",
    "prompt_placeholders",
    "remove_empty_placeholders",
    "take_box",
]

_ROLES = {
    "title": (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE, PP_PLACEHOLDER.VERTICAL_TITLE),
    "subtitle": (PP_PLACEHOLDER.SUBTITLE,),
    "body": (PP_PLACEHOLDER.BODY, PP_PLACEHOLDER.OBJECT, PP_PLACEHOLDER.VERTICAL_BODY, PP_PLACEHOLDER.VERTICAL_OBJECT),
    "picture": (PP_PLACEHOLDER.PICTURE, PP_PLACEHOLDER.BITMAP),
    "chart": (PP_PLACEHOLDER.CHART,),
    "table": (PP_PLACEHOLDER.TABLE,),
}
_FOOTERS = (PP_PLACEHOLDER.DATE, PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.SLIDE_NUMBER)
_FOOTER_SHAPES = "./p:cSld/p:spTree/p:sp[p:nvSpPr/p:nvPr/p:ph[@type='dt' or @type='ftr' or @type='sldNum']]"
_PROMPT = re.compile(
    r"(?-i:\[[A-Z][A-Z_ ]{1,48}\])|\{\{[^{}\n]{1,64}\}\}|"
    r"\b(?:lorem ipsum|click (?:icon )?to (?:add|edit)|insert (?:text|title) here)\b|"
    r"\b(?:cliquez (?:pour|sur l'icône pour) (?:ajouter|modifier)|modifie[rz] (?:le style du titre|les styles du texte du masque))|"
    r"\b(?:klicken sie,? um|haga clic (?:para|en el icono))",
    re.IGNORECASE,
)
_GENERIC_LABELS = {
    "title", "subtitle", "text", "titre", "sous-titre", "texte", "titel", "untertitel",
    "título", "subtítulo", "texto", "titolo", "sottotitolo", "testo",
    "footer", "document title", "presentation title", "pied de page", "titre du document",
    "titre de la présentation", "fußzeile", "dokumenttitel", "pie de página", "título del documento",
}
_DEFAULT_ACCENTS = {"4472C4", "4F81BD", "156082", "5B9BD5"}
_PARSER = etree.XMLParser(resolve_entities=False, no_network=True)
_EMU_PER_INCH = 914400
_SVG_BLIP = "{http://schemas.microsoft.com/office/drawing/2016/SVG/main}svgBlip"
_SAME_ROW = _EMU_PER_INCH // 10
_COPIED_BOX = _EMU_PER_INCH // 20  # a copy of a layout's box, rounded to 0.01 in
_RELATIONSHIP_NAMESPACE = qn("r:id").rsplit("}", 1)[0] + "}"
_FIRST_PROMPT_IDX = 13  # layouts number their date, footer, and slide-number placeholders 10 to 12
_LAYOUT_ID_FLOOR = 2147483648
_BULLET_TAGS = tuple(qn(f"a:{name}") for name in ("buNone", "buAutoNum", "buChar", "buBlip"))
_BULLET_STYLE_TAGS = tuple(
    qn(f"a:{name}") for name in ("buClrTx", "buClr", "buSzTx", "buSzPct", "buSzPts", "buFontTx", "buFont")
)
_AUTOFIT_TAGS = tuple(qn(f"a:{name}") for name in ("noAutofit", "normAutofit", "spAutoFit"))
_AFTER_LATIN_TAGS = tuple(qn(f"a:{name}") for name in ("ea", "cs", "sym", "hlinkClick", "hlinkMouseOver", "rtl", "extLst"))


def inspect_template(prs):
    """Return a printable summary of the theme, layouts, and slides of ``prs``."""
    lines = [f"Slide size: {_inches(prs.slide_width)} x {_inches(prs.slide_height)} in"]
    usage = Counter(id(slide.slide_layout.part) for slide in prs.slides)
    for m, master in enumerate(prs.slide_masters):
        lines.extend(_theme_lines(m, master))
        for n, layout in enumerate(master.slide_layouts):
            used = usage[id(layout.part)]
            lines.append(
                f"    prs.slide_masters[{m}].slide_layouts[{n}] {layout.name!r}: used by {used} slide{'' if used == 1 else 's'}"
            )
            boxes = {}
            for ph in layout.placeholders:
                fmt = ph.placeholder_format
                box = _box(ph)
                note = f"; same box as idx {boxes[box]}" if box in boxes else ""
                boxes.setdefault(box, fmt.idx)
                vertical = " vertical text" if ph._element.ph.get("orient") == "vert" else ""
                if fmt.type in _ROLES["picture"]:
                    note += "; needs an image"
                note += _text_cues(ph, master)
                lines.append(f"      idx {fmt.idx} {fmt.type.name}{vertical} {_describe_box(box)}{note}")
            lines.extend(_decoration_lines(layout))
    colours = Counter(
        node.get("val").upper()
        for part in _design_elements(prs)
        for node in part.iter(qn("a:srgbClr"))
        if node.get("val")
    )
    if colours:
        listed = ", ".join(f"{value} x{count}" for value, count in colours.most_common(8))
        lines.append(f"Direct RGB colours on masters, layouts, and slides: {listed}")
    lines.append("Slides:")
    for index, slide in enumerate(prs.slides):
        lines.append(f"  slide {index + 1} (prs.slides[{index}]) layout {slide.slide_layout.name!r}")
        for shape in _walk(slide.shapes):
            lines.append(f"    {_describe_shape(shape)}")
    return "\n".join(lines)


def placeholder(slide, role, nth=0):
    """Return the ``nth`` placeholder with ``role`` on ``slide``, in reading order.

    Roles are ``title``, ``subtitle``, ``body`` (body and content placeholders),
    ``picture``, ``chart``, and ``table``. A placeholder stacked on the same box as an
    earlier one is skipped; ``remove_empty_placeholders`` deletes it if left empty.
    """
    if role not in _ROLES:
        raise ValueError(f"Unknown role {role!r}; use one of {', '.join(_ROLES)}.")
    matches = []
    boxes = set()
    candidates = [ph for ph in slide.placeholders if ph.placeholder_format.type in _ROLES[role]]
    for ph in _reading_order(candidates):
        box = _box(ph)
        if box not in boxes:
            boxes.add(box)
            matches.append(ph)
    if nth >= len(matches):
        found = [f"idx {ph.placeholder_format.idx} {ph.placeholder_format.type.name}" for ph in slide.placeholders]
        raise LookupError(
            f"Layout {slide.slide_layout.name!r} has {len(matches)} {role} placeholder(s), not {nth + 1}; "
            f"it has: {', '.join(found) or 'no placeholders'}."
        )
    return matches[nth]


def fill_text(shape, paragraphs):
    """Replace the text of ``shape`` with ``paragraphs``.

    Each item is a string or a ``(level, string)`` pair; levels nest bullets, and a
    newline inside a string becomes a line break. Each level keeps the direct formatting
    of the shape's first paragraph at that level; other levels inherit the layout's styling.
    """
    if isinstance(paragraphs, str):
        paragraphs = [paragraphs]
    items = [(0, item) if isinstance(item, str) else item for item in paragraphs]
    if not items:
        raise ValueError("fill_text needs at least one paragraph.")
    text_frame = shape.text_frame
    styles = {}
    for paragraph in text_frame.paragraphs:
        run = paragraph._p.find(qn("a:r"))
        run_properties = None if run is None or run.rPr is None else copy.deepcopy(run.rPr)
        if run_properties is not None:
            for link in run_properties.findall(qn("a:hlinkClick")) + run_properties.findall(qn("a:hlinkMouseOver")):
                run_properties.remove(link)
        # The first paragraph with a run sets its level's style; an empty one only stands in.
        if paragraph.level not in styles or (styles[paragraph.level][1] is None and run_properties is not None):
            styles[paragraph.level] = (copy.deepcopy(paragraph._p.pPr), run_properties)
    first = text_frame.paragraphs[0]
    for extra in text_frame.paragraphs[1:]:
        text_frame._txBody.remove(extra._p)
    for child in list(first._p):
        if child.tag in (qn("a:pPr"), qn("a:r"), qn("a:br"), qn("a:fld")):
            first._p.remove(child)
    for number, (level, text) in enumerate(items):
        paragraph = first if number == 0 else text_frame.add_paragraph()
        paragraph_properties, run_properties = styles.get(level, (None, None))
        if paragraph_properties is not None:
            paragraph._p.insert(0, copy.deepcopy(paragraph_properties))
        paragraph.level = level
        for line_number, line in enumerate(re.split(r"\r\n|[\n\v]", text)):
            if line_number:
                paragraph.add_line_break()
            run = paragraph.add_run()
            if run_properties is not None:
                run._r.replace(run._r.get_or_add_rPr(), copy.deepcopy(run_properties))
            run.text = line
    return shape


def take_box(shape):
    """Delete placeholder ``shape`` and return its ``(left, top, width, height)``.

    Use it to put a chart, table, or picture where a content placeholder was.
    """
    box = _box(shape)
    shape._element.getparent().remove(shape._element)
    return box


def remove_empty_placeholders(slide):
    """Delete placeholders without text or content from ``slide``; return their idx values.

    Empty placeholders show prompts such as "Click to add text" while the deck is edited.
    """
    removed = []
    for ph in list(slide.placeholders):
        if _is_empty_placeholder(ph):
            removed.append(ph.placeholder_format.idx)
            ph._element.getparent().remove(ph._element)
    return removed


def add_footers(slide, text=None, *, date=None):
    """Add the footer and slide-number placeholders of the slide's layout that ``slide`` lacks.

    ``add_slide`` copies only those most of the deck's slides carry; this copies the rest
    as PowerPoint's Header & Footer does, so the slide number stays live. ``text`` replaces
    the footer text, also on a footer the slide already has. The date is added only when
    ``date`` gives its text, since the layout's holds the template's authoring date.
    Returns the added placeholders.
    """
    present = {ph.placeholder_format.type: ph for ph in slide.placeholders}
    added = []
    for ph in slide.slide_layout.placeholders:
        kind = ph.placeholder_format.type
        if kind not in _FOOTERS or kind in present or (kind == PP_PLACEHOLDER.DATE and date is None):
            continue
        added.append(_copy_shape(ph, slide))
        if kind == PP_PLACEHOLDER.DATE:
            fill_text(added[-1], date)
        elif kind == PP_PLACEHOLDER.FOOTER and text is not None:
            fill_text(added[-1], text)
    for kind, value in ((PP_PLACEHOLDER.FOOTER, text), (PP_PLACEHOLDER.DATE, date)):
        if kind in present and value is not None:
            fill_text(present[kind], value)
    return added


def _match_footers(slide, slides):
    """Copy onto ``slide`` the layout's footer placeholders that most of ``slides`` carry, with their most common text.

    The text body is copied whole, so a date field stays live as on the other slides.
    """
    carried = {}
    for other in slides:
        footers = {sp.ph_type: sp for sp in other._element.xpath(_FOOTER_SHAPES)}
        for kind, sp in footers.items():
            carried.setdefault(kind, []).append((other, sp))
    for ph in slide.slide_layout.placeholders:
        donors = carried.get(ph.placeholder_format.type, [])
        if 2 * len(donors) <= len(slides):
            continue
        added = _copy_shape(ph, slide)
        if ph.placeholder_format.type == PP_PLACEHOLDER.SLIDE_NUMBER:
            continue
        texts = [_text(other.shapes._shape_factory(sp)) for other, sp in donors]
        other, sp = donors[texts.index(Counter(texts).most_common(1)[0][0])]
        body = sp.find(qn("p:txBody"))
        if body is not None:
            added._element.replace(added.text_frame._txBody, _copy_element(body, other.part, slide.part))


def align_slide_numbers(prs):
    """Align each slide number copied from its layout to the side its box sits on.

    A layout's sample paragraph does not style a slide's, so a copy that keeps its
    alignment can sit the number away from its edge: the Mistral template's left-aligned
    sample puts it left of the footer's divider. A copy keeps its layout's box, to rounding;
    a number placed by hand has its own and stays as it is. The save hook runs this, and
    the editor's slide-number setting aligns the number the same way
    (``slideNumberPosition`` in ``deck-style.ts``).
    """
    width = prs.slide_width
    for slide in prs.slides:
        for ph in slide.placeholders:
            if ph.placeholder_format.type != PP_PLACEHOLDER.SLIDE_NUMBER or not ph.has_text_frame:
                continue
            layout = slide.slide_layout.placeholders.get(idx=ph.placeholder_format.idx)
            if layout is None or None in (ph.left, ph.top, ph.width, layout.left, layout.top):
                continue
            sample = layout.text_frame.paragraphs[0].alignment if layout.has_text_frame else None
            paragraphs = ph.text_frame.paragraphs
            if sample is None or any(p.alignment != sample for p in paragraphs):
                continue
            if max(abs(ph.left - layout.left), abs(ph.top - layout.top)) > _COPIED_BOX:
                continue
            center = ph.left + ph.width / 2
            if abs(center - width / 2) < width * 0.1:
                side = PP_ALIGN.CENTER
            else:
                side = PP_ALIGN.LEFT if center < width / 2 else PP_ALIGN.RIGHT
            for paragraph in paragraphs:
                paragraph.alignment = side


def prompt_placeholders(slide, name, *, title=None, body=()):
    """Turn text boxes on ``slide`` into empty placeholders that show their text as a prompt.

    ``title`` becomes the slide's title placeholder and each shape in ``body`` a body
    placeholder. They move to a new layout named ``name``, a copy of the slide's layout,
    as placeholders with a custom prompt: their text, frame, and formatting. The slide
    keeps an empty placeholder in each one's place, which PowerPoint and the editor show
    as that prompt until the user types there; typed text takes the shape's formatting
    and bullets. Pass top-level text boxes with text, not placeholders or autoshapes.
    Returns the layout.
    """
    shapes = ([] if title is None else [(title, PP_PLACEHOLDER.TITLE)]) + [
        (shape, PP_PLACEHOLDER.BODY) for shape in body
    ]
    if not shapes:
        raise ValueError("prompt_placeholders needs a title or at least one body shape.")
    if len({shape.shape_id for shape, _ in shapes}) < len(shapes):
        raise ValueError("A shape is passed more than once; pass each slot once, as title or in body.")
    tree = slide.shapes._spTree
    for shape, _ in shapes:
        if shape._element.getparent() is not tree or shape.is_placeholder or not _is_text_box(shape):
            raise ValueError(f"Shape {shape.shape_id} ({shape.name!r}) is not a top-level text box of this slide.")
        if not (_text(shape) or "").strip():
            raise ValueError(f"Shape {shape.shape_id} ({shape.name!r}) has no prompt text.")
    old_layout = slide.slide_layout
    taken = [ph.placeholder_format for ph in old_layout.placeholders]
    if title is not None and any(fmt.type in _ROLES["title"] for fmt in taken):
        raise ValueError(f"Layout {old_layout.name!r} already has a title placeholder; fill it instead.")
    layout = _copy_layout(old_layout, name)
    next_idx = max([_FIRST_PROMPT_IDX - 1, *(fmt.idx for fmt in taken)]) + 1
    layout_tree = layout.shapes._spTree
    next_id = max(int(node.get("id")) for node in layout_tree.iter(qn("p:cNvPr"))) + 1
    for shape, kind in shapes:
        idx = 0 if kind == PP_PLACEHOLDER.TITLE else next_idx
        next_idx += kind != PP_PLACEHOLDER.TITLE
        prompt = CT_Shape.new_placeholder_sp(next_id, shape.name, kind, "horz", "full", idx)
        next_id += 1
        prompt.nvSpPr.nvPr.ph.set("hasCustomPrompt", "1")
        prompt.replace(prompt.spPr, copy.deepcopy(shape._element.spPr))
        prompt.replace(prompt.txBody, _prompt_body(shape._element.txBody))
        layout_tree.insert_element_before(prompt, "p:extLst")
        empty = CT_Shape.new_placeholder_sp(shape.shape_id, shape.name, kind, "horz", "full", idx)
        shape._element.addprevious(empty)
        tree.remove(shape._element)
    layout_rels = [rid for rid, rel in slide.part.rels.items() if rel.reltype == RT.SLIDE_LAYOUT]
    slide.part.relate_to(layout.part, RT.SLIDE_LAYOUT)
    for rid in layout_rels:
        slide.part.rels.pop(rid)
    return layout


def leftover_template_text(prs, slides=None, *, template=None, keep=()):
    """List text on ``slides`` that still comes from the template rather than the content.

    Reports empty placeholders, prompt text such as "Click to add text", and, when
    ``template`` (the uploaded template's path) is given, paragraphs copied unchanged
    from its slides outside footers. Strings in ``keep`` are allowed, for example a company
    name or a bracketed unit such as "[EUR M]"; each must match a whole shape, prompt, or paragraph.
    ``slides`` defaults to every slide; pass the slides you created, from ``prs`` or from
    the deck it was saved from. Findings follow deck order.
    """
    samples = set()
    if template is not None:
        for slide in Presentation(template).slides:
            for shape in _walk(slide.shapes):
                for _, text_frame in _text_frames(shape):
                    samples.update(_sample_paragraphs(text_frame))
    keep = {text.strip() for text in keep}
    samples.difference_update(keep)
    findings = []
    chosen = None if slides is None else {slide.slide_id for slide in slides}
    missing = (chosen or set()) - {slide.slide_id for slide in prs.slides}
    if missing:
        raise ValueError(f"Slides with slide_id {sorted(missing)} are not in this presentation.")
    for number, slide in enumerate(prs.slides, 1):
        if chosen is not None and slide.slide_id not in chosen:
            continue
        for shape in _walk(slide.shapes):
            where = f"slide {number} shape {shape.shape_id} ({_label(shape)})"
            if _is_empty_placeholder(shape):
                findings.append(f"{where}: empty placeholder; fill it or delete it")
                continue
            for cell, text_frame in _text_frames(shape):
                text = text_frame.text
                reasons = []
                if text.strip() not in keep:
                    prompts = [match.group() for match in _PROMPT.finditer(text)]
                    unkept = [repr(prompt) for prompt in prompts if prompt.strip() not in keep]
                    if unkept:
                        reasons.append(f"prompt text {', '.join(unkept)}")
                    elif not prompts and text.strip().lower() in _GENERIC_LABELS:
                        reasons.append(f"generic label {text.strip()!r}")
                copied = [repr(_excerpt(text)) for text in _sample_paragraphs(text_frame) if text in samples]
                if copied and not _is_footer(shape):
                    reasons.append(f"template sample text {', '.join(copied)}")
                if reasons:
                    findings.append(f"{where}{'' if cell is None else f' cell {cell}'}: {'; '.join(reasons)}")
    return findings


def _theme_lines(index, master):
    theme = etree.fromstring(master.part.part_related_by(RT.THEME).blob, _PARSER)
    scheme = theme.find(f"{qn('a:themeElements')}/{qn('a:clrScheme')}")
    fonts = theme.find(f"{qn('a:themeElements')}/{qn('a:fontScheme')}")
    slots = []
    for slot in scheme if scheme is not None else ():
        colour = next(iter(slot), None)
        value = None if colour is None else colour.get("val") if colour.tag == qn("a:srgbClr") else colour.get("lastClr")
        slots.append(f"{etree.QName(slot).localname} {value or '?'}")
    faces = {}
    for kind in ("major", "minor"):
        latin = None if fonts is None else fonts.find(f"{qn(f'a:{kind}Font')}/{qn('a:latin')}")
        faces[kind] = latin.get("typeface") if latin is not None else "?"
    name = scheme.get("name", "") if scheme is not None else ""
    lines = [
        f"Master {index}: colour scheme {name!r}; fonts {', '.join(f'{kind} {face!r}' for kind, face in faces.items())}",
        f"  theme colours: {', '.join(slots)}",
    ]
    styles = master._element.find(qn("p:txStyles"))
    for role, style, kind, use in (("title", "p:titleStyle", "major", "titles"), ("body", "p:bodyStyle", "minor", "text boxes")):
        defaults = _lvl1_defaults(None if styles is None else styles.find(qn(style)))
        latin = None if defaults is None else defaults.find(qn("a:latin"))
        typeface = "" if latin is None else latin.get("typeface", "")
        if typeface and not typeface.startswith("+") and typeface != faces[kind]:
            lines.append(f"  {role} text uses {typeface!r}, not the theme {kind} font {faces[kind]!r}; use it for added {use}")
    accent = dict(slot.split(" ", 1) for slot in slots).get("accent1", "").upper()
    if name.lower().startswith("office") or accent in _DEFAULT_ACCENTS:
        lines.append("  this looks like a default colour scheme; take the palette from the direct RGB colours below")
    lines.append("  layouts:")
    return lines


def _decoration_lines(layout):
    """Describe the text and pictures ``layout`` draws outside its placeholders."""
    lines = []
    for shape, box in _placed(layout.shapes):
        if shape.is_placeholder:
            continue
        text = (_text(shape) or "").strip()
        if text:
            lines.append(f"      layout text {_excerpt(text, 40)!r} {_describe_box(box)}; keep slide text clear of it")
        elif shape._element.tag == qn("p:pic"):
            lines.append(f"      layout picture {_describe_box(box)}{_svg_tag(shape)}")
    return lines


def _placed(shapes, place=None):
    """Yield ``(shape, box)`` for ``shapes`` and their group members, each box at its slide position."""
    for shape in shapes:
        box = _box(shape)
        yield shape, box if place is None or None in box else place(box)
        if isinstance(shape, GroupShape):
            yield from _placed(shape.shapes, _group_place(shape, place))


def _group_place(group, place):
    """Return a function mapping a box inside ``group`` to slide position, after the outer ``place``."""
    xfrm = group._element.find(f"{qn('p:grpSpPr')}/{qn('a:xfrm')}")
    parts = [None if xfrm is None else xfrm.find(qn(f"a:{name}")) for name in ("off", "ext", "chOff", "chExt")]
    if any(part is None for part in parts):
        return place
    off, ext, child_off, child_ext = parts
    scale_x = int(ext.get("cx")) / int(child_ext.get("cx")) if int(child_ext.get("cx")) else 1
    scale_y = int(ext.get("cy")) / int(child_ext.get("cy")) if int(child_ext.get("cy")) else 1

    def inner(box):
        left, top, width, height = box
        mapped = (
            round(int(off.get("x")) + (left - int(child_off.get("x"))) * scale_x),
            round(int(off.get("y")) + (top - int(child_off.get("y"))) * scale_y),
            round(width * scale_x),
            round(height * scale_y),
        )
        return mapped if place is None else place(mapped)

    return inner


def _text_cues(ph, master):
    """Describe the lvl1 font size (except for titles), fixed line spacing, and columns ``ph`` inherits; empty for
    non-text placeholders."""
    kind = ph.placeholder_format.type
    title = kind in _ROLES["title"]
    if not title and kind not in _ROLES["subtitle"] + _ROLES["body"]:
        return ""
    owners = {p.placeholder_format.type: p._element for p in master.placeholders}
    owner = owners.get(kind, owners.get(PP_PLACEHOLDER.TITLE if title else PP_PLACEHOLDER.BODY))
    styles = master._element.find(qn("p:txStyles"))
    list_style = f"{qn('p:txBody')}/{qn('a:lstStyle')}"
    sources = (
        ph._element.find(list_style),
        None if owner is None else owner.find(list_style),
        None if styles is None else styles.find(qn("p:titleStyle" if title else "p:bodyStyle")),
    )
    cues = ""
    size = _lvl1_style(sources, f"{qn('a:defRPr')}[@sz]")
    if size is not None and not title:
        cues += f"; text {int(size.get('sz')) / 100:g} pt"
    spacing = _lvl1_style(sources, qn("a:lnSpc"))
    points = None if spacing is None else spacing.find(qn("a:spcPts"))
    if points is not None:
        cues += f"; line spacing {int(points.get('val')) / 100:g} pt fixed"
    for element in (ph._element, owner):
        body = None if element is None else element.find(f"{qn('p:txBody')}/{qn('a:bodyPr')}[@numCol]")
        if body is not None:
            if int(body.get("numCol")) > 1:
                cues += f"; {int(body.get('numCol'))} columns"
            break
    return cues


def _lvl1_style(sources, path):
    """Return the nearest node at ``path`` under the lvl1 paragraph style of ``sources``, where a
    list style's ``defPPr`` applies when its ``lvl1pPr`` does not set it."""
    for source in sources:
        if source is None:
            continue
        for level in ("a:lvl1pPr", "a:defPPr"):
            node = source.find(f"{qn(level)}/{path}")
            if node is not None:
                return node
    return None


def _lvl1_defaults(list_style):
    if list_style is None:
        return None
    return list_style.find(f"{qn('a:lvl1pPr')}/{qn('a:defRPr')}")


def _svg_tag(shape):
    return " [svg]" if shape._element.find(f".//{_SVG_BLIP}") is not None else ""


def _is_text_box(shape):
    """Whether ``shape`` is a text box: an autoshape's ``p:style`` fill, outline, and text colour would not reach its prompt."""
    element = shape._element
    properties = element.find(f"{qn('p:nvSpPr')}/{qn('p:cNvSpPr')}")
    return element.tag == qn("p:sp") and properties is not None and properties.get("txBox") in ("1", "true")


def _copy_layout(layout, name):
    """Add a copy of ``layout`` to its master, named ``name``, and return it."""
    master = layout.slide_master
    part = slide_ops._copy_part(layout.part, {})
    element = part._element
    for attribute in ("type", "matchingName"):
        element.attrib.pop(attribute, None)
    element.cSld.set("name", name)
    package = layout.part.package
    presentation = package.presentation_part._element
    ids = [int(entry.get("id")) for entry in presentation.iter(qn("p:sldMasterId"))]
    for each in package.presentation_part.presentation.slide_masters:
        ids.extend(int(entry.get("id")) for entry in each._element.iter(qn("p:sldLayoutId")))
    entry = master._element.get_or_add_sldLayoutIdLst()._add_sldLayoutId()
    entry.set("id", str(max([_LAYOUT_ID_FLOOR - 1, *ids]) + 1))
    entry.set(qn("r:id"), master.part.relate_to(part, RT.SLIDE_LAYOUT))
    return part.slide_layout


def _prompt_body(text_body):
    """Return the text body of a prompt placeholder: ``text_body``'s text, with the formatting of
    each level's first paragraph in its list style, so the text typed in its place keeps it."""
    prompt = copy.deepcopy(text_body)
    _pin_body_properties(prompt.find(qn("a:bodyPr")))
    list_style = prompt.find(qn("a:lstStyle"))
    if list_style is None:
        list_style = prompt.makeelement(qn("a:lstStyle"), {})
        prompt.find(qn("a:bodyPr")).addnext(list_style)
    for child in list(list_style):
        list_style.remove(child)
    levels = {}
    for paragraph in prompt.findall(qn("a:p")):
        properties = paragraph.find(qn("a:pPr"))
        level = 0 if properties is None else int(properties.get("lvl", "0"))
        if level not in levels:
            levels[level] = _level_properties(prompt, properties, paragraph.find(f"{qn('a:r')}/{qn('a:rPr')}"))
    for level in sorted(levels):
        list_style.append(levels[level])
    return prompt


def _pin_body_properties(body_properties):
    """Set what a text box leaves to its defaults, which a placeholder would take from its master."""
    defaults = {"wrap": "square", "lIns": "91440", "tIns": "45720", "rIns": "91440", "bIns": "45720", "anchor": "t"}
    for attribute, value in defaults.items():
        if body_properties.get(attribute) is None:
            body_properties.set(attribute, value)
    if not any(child.tag in _AUTOFIT_TAGS for child in body_properties):
        body_properties.insert(0, body_properties.makeelement(qn("a:noAutofit"), {}))


def _level_properties(owner, paragraph_properties, run_properties):
    """Return an ``a:lvlNpPr`` with the paragraph's and run's formatting and a text box's defaults
    for what they leave unset, so the master's title or body style does not show through."""
    level = 0 if paragraph_properties is None else int(paragraph_properties.get("lvl", "0"))
    source = owner.makeelement(qn("a:pPr"), {}) if paragraph_properties is None else paragraph_properties
    attributes = {key: value for key, value in source.attrib.items() if key != "lvl"}
    attributes.setdefault("marL", "0")
    attributes.setdefault("indent", "0")
    attributes.setdefault("algn", "l")
    result = owner.makeelement(qn(f"a:lvl{level + 1}pPr"), attributes)
    line_spacing = source.find(qn("a:lnSpc"))
    if line_spacing is None:
        line_spacing = etree.SubElement(owner.makeelement(qn("a:lnSpc"), {}), qn("a:spcPct"), val="100000").getparent()
    result.append(copy.deepcopy(line_spacing))
    space_before = source.find(qn("a:spcBef"))
    if space_before is None:
        space_before = etree.SubElement(owner.makeelement(qn("a:spcBef"), {}), qn("a:spcPts"), val="0").getparent()
    result.append(copy.deepcopy(space_before))
    for tag in (qn("a:spcAft"), *_BULLET_STYLE_TAGS):
        if source.find(tag) is not None:
            result.append(copy.deepcopy(source.find(tag)))
    bullet = next((child for child in source if child.tag in _BULLET_TAGS), None)
    result.append(copy.deepcopy(bullet) if bullet is not None else owner.makeelement(qn("a:buNone"), {}))
    if source.find(qn("a:tabLst")) is not None:
        result.append(copy.deepcopy(source.find(qn("a:tabLst"))))
    character = owner.makeelement(qn("a:defRPr"), {})
    if run_properties is not None:
        for key, value in run_properties.attrib.items():
            if key not in ("lang", "altLang", "dirty", "err", "smtClean"):
                character.set(key, value)
        for child in run_properties:
            if child.tag not in (qn("a:hlinkClick"), qn("a:hlinkMouseOver")):
                character.append(copy.deepcopy(child))
    if character.get("sz") is None:
        character.set("sz", "1800")
    if character.find(qn("a:latin")) is None:
        latin = owner.makeelement(qn("a:latin"), {"typeface": "+mn-lt"})
        successor = next((child for child in character if child.tag in _AFTER_LATIN_TAGS), None)
        if successor is None:
            character.append(latin)
        else:
            successor.addprevious(latin)
    result.append(character)
    return result


def _design_elements(prs):
    for master in prs.slide_masters:
        yield master._element
        for layout in master.slide_layouts:
            yield layout._element
    for slide in prs.slides:
        yield slide._element


def _copy_shape(shape, slide):
    """Append a copy of ``shape`` to ``slide`` with a fresh id and its relationships moved to the slide."""
    element = _copy_element(shape._element, shape.part, slide.part)
    element._nvXxPr.cNvPr.id = slide.shapes._next_shape_id
    slide.shapes._spTree.insert_element_before(element, "p:extLst")
    return slide.shapes._shape_factory(element)


def _copy_element(element, source, target):
    """Return a copy of ``element`` with its relationships moved from part ``source`` to part ``target``."""
    element = copy.deepcopy(element)
    for node in element.iter():
        for attribute, rid in node.attrib.items():
            if not attribute.startswith(_RELATIONSHIP_NAMESPACE) or rid not in source.rels:
                continue
            rel = source.rels[rid]
            target_ref = rel.target_ref if rel.is_external else rel.target_part
            node.set(attribute, target.relate_to(target_ref, rel.reltype, is_external=rel.is_external))
    return element


def _is_footer(shape):
    return shape.is_placeholder and shape.placeholder_format.type in _FOOTERS


def _is_empty_placeholder(shape):
    # A field such as the slide number is live content even when its cached text is blank.
    element = shape._element
    return (
        shape.is_placeholder
        and element.tag == qn("p:sp")
        and element.find(".//" + qn("a:fld")) is None
        and not (_text(shape) or "").strip()
    )


def _text(shape):
    """Return the text of ``shape``, or None when it cannot hold text, without adding a text body."""
    if not shape.has_text_frame:
        return None
    if shape._element.find(qn("p:txBody")) is None:
        return ""
    return shape.text_frame.text


def _walk(shapes):
    for shape in shapes:
        yield shape
        if isinstance(shape, GroupShape):
            yield from _walk(shape.shapes)


def _reading_order(shapes):
    """Sort ``shapes`` top to bottom, treating tops within a tenth of an inch as one row."""
    rows = []
    for shape in sorted(shapes, key=lambda shape: shape.top or 0):
        if rows and (shape.top or 0) - (rows[-1][0].top or 0) <= _SAME_ROW:
            rows[-1].append(shape)
        else:
            rows.append([shape])
    return [shape for row in rows for shape in sorted(row, key=lambda s: (s.left or 0, s.placeholder_format.idx))]


def _text_frames(shape):
    """Yield ``(cell, text_frame)`` for each non-empty text body in ``shape``; ``cell`` is a
    ``(row, column)`` pair inside a table and None elsewhere."""
    if shape.has_table:
        for row_number, row in enumerate(shape.table.rows):
            for column, cell in enumerate(row.cells):
                if not cell.is_spanned and cell.text.strip():
                    yield (row_number, column), cell.text_frame
    elif _text(shape):
        yield None, shape.text_frame


def _sample_paragraphs(text_frame):
    texts = (paragraph.text.strip() for paragraph in text_frame.paragraphs)
    return list(dict.fromkeys(text for text in texts if len(text) >= 12))


def _label(shape):
    if shape.is_placeholder:
        fmt = shape.placeholder_format
        return f"placeholder idx {fmt.idx} {fmt.type.name}"
    try:
        kind = shape.shape_type
    except NotImplementedError:  # a shape with no geometry
        kind = None
    return kind.name if kind is not None else type(shape).__name__


def _describe_shape(shape):
    parts = [f"shape_id {shape.shape_id} {_label(shape)} {shape.name!r}"]
    text = _text(shape)
    if text is not None:
        text = text.strip()
        if text:
            parts.append(repr(_excerpt(text)))
            if _PROMPT.search(text):
                parts.append("[prompt text]")
        elif shape.is_placeholder:
            parts.append("[empty]")
    elif getattr(shape, "has_chart", False) and shape.has_chart:
        parts.append("[chart]")
    elif getattr(shape, "has_table", False) and shape.has_table:
        parts.append("[table]")
    elif shape._element.tag == qn("p:pic") and shape.width is not None:
        parts.append(f"size {_inches(shape.width)} x {_inches(shape.height)} in{_svg_tag(shape)}")
    return " ".join(parts)


def _excerpt(text, limit=60):
    flat = " | ".join(line.strip() for line in re.split(r"[\n\v]", text) if line.strip())
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


def _box(shape):
    return (shape.left, shape.top, shape.width, shape.height)


def _describe_box(box):
    left, top, width, height = box
    if None in box:
        return "(position inherited from the master)"
    return f"at ({_inches(left)}, {_inches(top)}) size {_inches(width)} x {_inches(height)} in"


def _inches(emu):
    return f"{emu / _EMU_PER_INCH:.2f}"
