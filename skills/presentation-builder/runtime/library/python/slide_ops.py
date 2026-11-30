"""Slide-level operations python-pptx lacks, kept valid for PowerPoint.

Pass a slide either as a 0-based index, like ``prs.slides[index]``, or as the slide
object itself; a slide object stays correct after earlier inserts, moves, or deletes.
Place a slide with ``before=`` or ``after=`` another slide (it joins that slide's
section), or with a final ``index`` (it joins the section of the slide before it).
Every operation keeps the slide-ID list, its relationships, links, custom shows, and
slide sections consistent.
"""

import copy
import re

from lxml import etree
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.packuri import PackURI
from pptx.oxml.ns import qn

import template_ops

__all__ = ["add_slide", "delete_slide", "duplicate_slide", "move_slide", "set_layout"]

_P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
_SECTION = f"{{{_P14}}}section"
_SECTION_SLIDE = f"{{{_P14}}}sldId"
_RELATIONSHIP_NAMESPACE = qn("r:id").rsplit("}", 1)[0] + "}"
_SLIDE_REFERENCES = (qn("a:hlinkClick"), qn("a:hlinkHover"), qn("a:hlinkMouseOver"), qn("p:sld"), qn("p:sldId"))
_COPIED_RELATIONSHIPS = (
    RT.CHART,
    "http://schemas.microsoft.com/office/2014/relationships/chartEx",
    RT.DIAGRAM_DATA,
    "http://schemas.microsoft.com/office/2007/relationships/diagramDrawing",
)
_OWNED_RELATIONSHIPS = (
    *_COPIED_RELATIONSHIPS,
    RT.PACKAGE,
    RT.OLE_OBJECT,
    RT.CHART_USER_SHAPES,
    RT.DIAGRAM_LAYOUT,
    RT.DIAGRAM_COLORS,
    RT.DIAGRAM_QUICK_STYLE,
    "http://schemas.microsoft.com/office/2011/relationships/chartStyle",
    "http://schemas.microsoft.com/office/2011/relationships/chartColorStyle",
)
_SKIPPED_RELATIONSHIPS = (RT.SLIDE_LAYOUT, RT.NOTES_SLIDE, RT.COMMENTS)
_TITLE_PLACEHOLDERS = (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE, PP_PLACEHOLDER.VERTICAL_TITLE)
_TEXT_PLACEHOLDERS = (
    PP_PLACEHOLDER.BODY,
    PP_PLACEHOLDER.OBJECT,
    PP_PLACEHOLDER.SUBTITLE,
    PP_PLACEHOLDER.VERTICAL_BODY,
    PP_PLACEHOLDER.VERTICAL_OBJECT,
)


def add_slide(prs, layout, index=None, *, before=None, after=None):
    """Add a slide with ``layout`` (default: at the end) and return it.

    Unlike ``prs.slides.add_slide``, the new part name never collides with an existing
    one, which would corrupt decks whose slide part names have gaps. See ``move_slide``
    for placement. The slide gets the footer, date, and slide number that most of the deck's
    slides on ``layout`` carry (most of all its slides when none uses ``layout``), with their text.
    """
    index, plan = _placement(prs, None, len(prs.slides), index, before, after)
    neighbours = [other for other in prs.slides if other.slide_layout == layout] or list(prs.slides)
    slide = _new_slide(prs, layout)
    template_ops._match_footers(slide, neighbours)
    _place(prs, prs.slides._sldIdLst[-1], index, plan)
    return slide


def _new_slide(prs, layout):
    slide = prs.slides.add_slide(layout)
    taken = {str(part.partname) for part in prs.part.package.iter_parts() if part is not slide.part}
    if str(slide.part.partname) in taken:
        number = 1
        while f"/ppt/slides/slide{number}.xml" in taken:
            number += 1
        slide.part.partname = PackURI(f"/ppt/slides/slide{number}.xml")
    return slide


def delete_slide(prs, slide):
    """Delete ``slide`` and every link (slides, notes, masters), custom-show, or section entry that points to it."""
    entry = prs.slides._sldIdLst[_index(prs, slide)]
    slide_part = prs.part.related_part(entry.rId)
    _remove_from_sections(prs, entry.id)
    for part in list(prs.part.package.iter_parts()):
        rids = [rid for rid, rel in part.rels.items() if not rel.is_external and rel.target_part is slide_part]
        if not rids:
            continue
        element = getattr(part, "_element", None)
        parsed = None if element is not None or not part.content_type.endswith("xml") else etree.fromstring(part.blob)
        tree = element if element is not None else parsed
        for rid in rids:
            if tree is not None:
                for node in [node for node in tree.iter(*_SLIDE_REFERENCES) if node.get(qn("r:id")) == rid]:
                    node.getparent().remove(node)
            if element is not None:
                part.drop_rel(rid)
            else:
                part.rels.pop(rid)
        if parsed is not None:
            part._blob = etree.tostring(parsed, xml_declaration=True, encoding="UTF-8", standalone=True)


def move_slide(prs, slide, index=None, *, before=None, after=None):
    """Move ``slide`` right ``before`` or ``after`` another slide, or so it ends up at ``index``.

    With ``before``/``after`` the slide joins that slide's section; with ``index`` it joins
    the section of the slide before it (the first section at index 0). To put a slide first
    in a section, place it ``before`` that section's first slide.
    """
    old_index = _index(prs, slide)
    entry = prs.slides._sldIdLst[old_index]
    if index == old_index and before is None and after is None:
        return
    index, plan = _placement(prs, entry.id, None, index, before, after)
    _place(prs, entry, index, plan)


def duplicate_slide(prs, slide, index=None, *, before=None, after=None):
    """Copy ``slide`` (default: right after it) and return the copy.

    The copy has its own charts (classic and Office 2016), chart data, and SmartArt
    data. Pictures, media, and other embedded objects are shared with the source, as
    PowerPoint does. Notes text, the hidden state, and every slide-level setting
    (transition, animations, colour mapping) are copied. See ``move_slide`` for placement.
    """
    source = prs.slides[_index(prs, slide)]
    if index is None and before is None and after is None:
        after = source
    index, plan = _placement(prs, None, None, index, before, after)
    target = _new_slide(prs, source.slide_layout)
    for shape in list(target.shapes):
        shape._element.getparent().remove(shape._element)
    new_ids, clones = {}, {}
    for rid, rel in source.part.rels.items():
        if rel.reltype in _SKIPPED_RELATIONSHIPS:
            continue
        if rel.is_external:
            new_ids[rid] = target.part.relate_to(rel.target_ref, rel.reltype, is_external=True)
        elif rel.reltype in _COPIED_RELATIONSHIPS:
            new_ids[rid] = target.part.relate_to(_copy_part(rel.target_part, clones), rel.reltype)
        else:
            new_ids[rid] = target.part.relate_to(rel.target_part, rel.reltype)
    for name, value in source._element.attrib.items():
        target._element.set(name, value)
    for element in source.shapes._spTree.iterchildren():
        if element.tag not in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
            target.shapes._spTree.append(_with_ids(element, new_ids))
    background = source._element.cSld.bg
    if background is not None:
        target._element.cSld.insert(0, _with_ids(background, new_ids))
    for element in target._element[1:]:
        target._element.remove(element)
    for element in source._element[1:]:
        if element.tag != qn("p:extLst"):
            target._element.append(_with_ids(element, new_ids))
    if source.has_notes_slide:
        text = source.notes_slide.notes_text_frame.text if source.notes_slide.notes_text_frame else ""
        if text:
            target.notes_slide.notes_text_frame.text = text
    _place(prs, prs.slides._sldIdLst[-1], index, plan)
    return target


def set_layout(prs, slide, layout):
    """Switch ``slide`` to ``layout`` of the same deck in place and return the names of placeholders left unmatched.

    The slide keeps its id, shapes, notes, comments, and animations. Each placeholder
    moves to the new layout's placeholder with the same index, else to the next free
    one of the same kind (title, text, or the same type); its text and its own
    formatting stay, and a text placeholder takes the new layout's position. An
    unmatched placeholder keeps its old position and size and moves to an index the
    new layout doesn't use. The new layout's other placeholders are added empty, as
    ``add_slide`` does.
    """
    slide = prs.slides[_index(prs, slide)]
    if layout.part.package is not prs.part.package:
        raise ValueError("layout is not in this presentation")
    if layout.part is slide.slide_layout.part:
        return []
    targets = list(layout.placeholders)
    claimed, matches, unmatched = set(), {}, []
    placeholders = list(slide.placeholders)
    free_index = 1 + max((item.placeholder_format.idx for item in placeholders + targets), default=0)
    for same_index in (True, False):
        for placeholder in placeholders:
            if placeholder.shape_id in matches:
                continue
            kind = _placeholder_kind(placeholder)
            target = next(
                (
                    item
                    for item in targets
                    if item.shape_id not in claimed
                    and _placeholder_kind(item) == kind
                    and (not same_index or item.placeholder_format.idx == placeholder.placeholder_format.idx)
                ),
                None,
            )
            if target is not None:
                matches[placeholder.shape_id] = target
                claimed.add(target.shape_id)
    for placeholder in placeholders:
        target = matches.get(placeholder.shape_id)
        if target is None:
            box = {name: getattr(placeholder, name) for name in ("left", "top", "width", "height")}
            for name, value in box.items():
                if value is not None:
                    setattr(placeholder, name, value)
            placeholder._element.ph.set("idx", str(free_index))
            free_index += 1
            unmatched.append(placeholder.name)
            continue
        for name in ("type", "idx"):
            value = target._element.ph.get(name)
            if value is None:
                placeholder._element.ph.attrib.pop(name, None)
            else:
                placeholder._element.ph.set(name, value)
        if placeholder._element.tag == qn("p:sp"):
            xfrm = placeholder._element.spPr.find(qn("a:xfrm"))
            if xfrm is not None:
                placeholder._element.spPr.remove(xfrm)
    for target in layout.iter_cloneable_placeholders():
        if target.shape_id not in claimed:
            slide.shapes.clone_placeholder(target)
    old = [rid for rid, rel in slide.part.rels.items() if rel.reltype == RT.SLIDE_LAYOUT]
    slide.part.relate_to(layout.part, RT.SLIDE_LAYOUT)
    for rid in old:
        slide.part.rels.pop(rid)
    return unmatched


def _placeholder_kind(placeholder):
    kind = placeholder.placeholder_format.type
    if kind in _TITLE_PLACEHOLDERS:
        return "title"
    if kind in _TEXT_PLACEHOLDERS:
        return "text"
    return kind


def _index(prs, slide):
    if isinstance(slide, int):
        count = len(prs.slides)
        if not 0 <= slide < count:
            raise IndexError(f"slide index {slide} is outside 0..{count - 1}")
        return slide
    for number, entry in enumerate(prs.slides._sldIdLst):
        if prs.part.related_part(entry.rId) is slide.part:
            return number
    raise ValueError("slide is not in this presentation")


def _placement(prs, slide_id, default, index, before, after):
    """Return the final index and section plan for ``slide_id`` (None for a new slide), computed before any change."""
    if sum(value is not None for value in (index, before, after)) > 1:
        raise ValueError("pass only one of index, before, after")
    order = [entry.id for entry in prs.slides._sldIdLst if entry.id != slide_id]
    if before is None and after is None:
        index = default if index is None else index
        if index is None:
            raise TypeError("pass index, before, or after")
        if not 0 <= index <= len(order):
            raise IndexError(f"index {index} is outside 0..{len(order)}")
        anchor_id, follows = (order[index - 1], True) if index else (order[0] if order else None, False)
    else:
        anchor_id = prs.slides._sldIdLst[_index(prs, before if before is not None else after)].id
        if anchor_id == slide_id:
            raise ValueError("a slide cannot be placed relative to itself")
        follows = after is not None
        index = order.index(anchor_id) + follows
    sections = list(prs.part._element.iter(_SECTION))
    for section in sections:
        ids = [int(item.get("id")) for item in section.iter(_SECTION_SLIDE) if int(item.get("id")) != slide_id]
        if anchor_id in ids:
            return index, (section, ids.index(anchor_id) + follows)
    return index, (sections[0], 0) if sections else None


def _place(prs, entry, index, plan):
    slides = prs.slides._sldIdLst
    slides.remove(entry)
    slides.insert(index, entry)
    _remove_from_sections(prs, entry.id)
    if plan is None:
        return
    section, position = plan
    holder = section.find(f"{{{_P14}}}sldIdLst")
    if holder is None:
        holder = section.makeelement(f"{{{_P14}}}sldIdLst", {})
        section.insert(0, holder)
    holder.insert(position, holder.makeelement(_SECTION_SLIDE, {"id": str(entry.id)}))


def _remove_from_sections(prs, slide_id):
    for entry in list(prs.part._element.iter(_SECTION_SLIDE)):
        if entry.get("id") == str(slide_id):
            entry.getparent().remove(entry)


def _with_ids(element, new_ids):
    clone = copy.deepcopy(element)
    _rewrite_ids(clone, new_ids)
    return clone


def _rewrite_ids(element, new_ids):
    for node in element.iter():
        for attribute, value in node.attrib.items():
            if attribute.startswith(_RELATIONSHIP_NAMESPACE) and value in new_ids:
                node.set(attribute, new_ids[value])


def _copy_part(part, clones):
    if part in clones:
        return clones[part]
    package = part.package
    template = re.sub(r"\d*(\.\w+)$", r"%d\1", str(part.partname))
    clone = clones[part] = type(part).load(
        PackURI(package.next_partname(template)), part.content_type, package, part.blob
    )
    new_ids = {}
    for rid, rel in part.rels.items():
        if rel.is_external:
            new_ids[rid] = clone.relate_to(rel.target_ref, rel.reltype, is_external=True)
        elif rel.reltype in _OWNED_RELATIONSHIPS:
            new_ids[rid] = clone.relate_to(_copy_part(rel.target_part, clones), rel.reltype)
        else:
            new_ids[rid] = clone.relate_to(rel.target_part, rel.reltype)
    element = getattr(clone, "_element", None)
    if element is not None:
        _rewrite_ids(element, new_ids)
    elif new_ids and part.content_type.endswith("xml"):
        element = etree.fromstring(part.blob)
        _rewrite_ids(element, new_ids)
        clone._blob = etree.tostring(element, xml_declaration=True, encoding="UTF-8", standalone=True)
    return clone
