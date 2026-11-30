"""Slide transitions and builds python-pptx can't write, saved the way PowerPoint saves them.

``set_transition`` sets how a slide enters, ``add_build`` makes a shape (or each of its
paragraphs) enter or leave during the slide show, ``add_emphasis`` draws the eye to a
shape, ``add_motion`` moves a shape along a straight line, ``prune_builds`` drops the
builds of deleted shapes, ``clear_animations`` removes a slide's transition and builds,
and ``describe_builds`` says, as text, what the slide shows from the start and at each
click. Pass the slide object, like ``prs.slides[index]``, and a shape on that slide.
"""

import math
import re
from itertools import count

from lxml import etree
from pptx.oxml.ns import qn

__all__ = ["add_build", "add_emphasis", "add_motion", "clear_animations", "describe_builds", "prune_builds", "set_transition"]

_MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
_P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
_ALTERNATE_CONTENT = f"{{{_MC}}}AlternateContent"
_SPEEDS = (("fast", 500), ("med", 750), ("slow", 1000))
_SIDES = {"left": {}, "right": {"dir": "r"}, "up": {"dir": "u"}, "down": {"dir": "d"}}
_CORNERS = {
    **_SIDES,
    "left_up": {"dir": "lu"},
    "right_up": {"dir": "ru"},
    "left_down": {"dir": "ld"},
    "right_down": {"dir": "rd"},
}
_SPLITS = {
    "horizontal_out": {},
    "horizontal_in": {"dir": "in"},
    "vertical_out": {"orient": "vert"},
    "vertical_in": {"orient": "vert", "dir": "in"},
}
_TRANSITIONS = {
    "cut": ("p:cut", None),
    "fade": ("p:fade", None),
    "dissolve": ("p:dissolve", None),
    "push": ("p:push", _SIDES),
    "wipe": ("p:wipe", _SIDES),
    "cover": ("p:cover", _CORNERS),
    "uncover": ("p:pull", _CORNERS),
    "split": ("p:split", _SPLITS),
}
_TRIGGERS = {"on_click": "clickEffect", "with_previous": "withEffect", "after_previous": "afterEffect"}
_FLIES = {
    "bottom": (4, "#ppt_x", "1+#ppt_h/2"),
    "left": (8, "0-#ppt_w/2", "#ppt_y"),
    "right": (2, "1+#ppt_w/2", "#ppt_y"),
    "top": (1, "#ppt_x", "0-#ppt_h/2"),
    "bottom_left": (12, "0-#ppt_w/2", "1+#ppt_h/2"),
    "bottom_right": (6, "1+#ppt_w/2", "1+#ppt_h/2"),
    "top_left": (9, "0-#ppt_w/2", "0-#ppt_h/2"),
    "top_right": (3, "1+#ppt_w/2", "0-#ppt_h/2"),
}
_WIPES = {"bottom": (4, "wipe(down)"), "left": (8, "wipe(left)"), "right": (2, "wipe(right)"), "top": (1, "wipe(up)")}
_BARNS = {
    "vertical_out": (37, "barn(outVertical)"),
    "vertical_in": (21, "barn(inVertical)"),
    "horizontal_in": (26, "barn(inHorizontal)"),
    "horizontal_out": (42, "barn(outHorizontal)"),
}
_BUILDS = {
    "appear": None,
    "fade": None,
    "fly_in": _FLIES,
    "float_in": ("up", "down"),
    "wipe": _WIPES,
    "split": _BARNS,
    "zoom": ("in", "out"),
}
_ITERATES = {"letter": ("lt", 50), "word": ("wd", 200)}
_UNITS = {"lt": "letter", "wd": "word"}
# Each emphasis's preset and default length in ms.
_EMPHASES = {"pulse": (26, 500), "teeter": (32, 1000), "grow_shrink": (6, 2000), "spin": (8, 2000), "transparency": (9, 2000)}
# Teeter tilts 2 degrees, swings 4 each way, and settles back, in 60000ths of a degree.
_TEETER = (120000, -240000, 240000, -240000, 120000)
_EMU_PER_INCH = 914400
# The most the slide saves in a time, angle, size or repeat field (32 bits): about 24.8 days in ms.
_LARGEST = 2**31 - 1
_PATH_TOKENS = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?|[A-Za-z]")
_PATH_POINTS = {"m": 1, "l": 1, "c": 3}
_STARTS = {node_type: trigger.replace("_", " ") for trigger, node_type in _TRIGGERS.items()}
_CLASSES = {"entr": "entrance", "exit": "exit", "emph": "emphasis", "path": "motion path", "mediacall": "media"}
_TRANSITION_KINDS = {qn(tag): kind for kind, (tag, _) in _TRANSITIONS.items()}
_SHAPE_TAGS = {qn(f"p:{tag}") for tag in ("sp", "grpSp", "graphicFrame", "cxnSp", "pic")}
_FILLS = tuple(qn(f"a:{name}") for name in ("solidFill", "gradFill", "blipFill", "pattFill", "grpFill"))


def set_transition(
    slide,
    kind,
    *,
    direction=None,
    through_black=False,
    duration_ms=None,
    advance_on_click=True,
    advance_after_ms=None,
):
    """Set the transition into ``slide``, replacing any it had.

    ``kind`` is one of cut, fade, dissolve, push, wipe, cover, uncover, or split. push and wipe
    take a ``direction`` of left (default), right, up, or down; cover and uncover also
    take left_up, right_up, left_down, or right_down; split takes horizontal_out
    (default), horizontal_in, vertical_out, or vertical_in. ``through_black`` (cut and
    fade only) passes through black. ``duration_ms`` defaults to 500. The slide
    advances on a click unless ``advance_on_click`` is False, and after
    ``advance_after_ms`` when set.
    """
    if kind not in _TRANSITIONS:
        raise ValueError(f"unknown transition {kind!r}; use one of {', '.join(_TRANSITIONS)}")
    tag, directions = _TRANSITIONS[kind]
    if directions is None and direction is not None:
        raise ValueError(f"a {kind} transition takes no direction")
    if directions is not None and direction is not None and direction not in directions:
        raise ValueError(f"unknown {kind} direction {direction!r}; use one of {', '.join(directions)}")
    if through_black and kind not in ("cut", "fade"):
        raise ValueError("only cut and fade transitions can pass through black")
    duration = 500 if duration_ms is None else _milliseconds(duration_ms, "duration_ms", minimum=1)
    if advance_after_ms is not None:
        _milliseconds(advance_after_ms, "advance_after_ms", minimum=0)
    effect = {"thruBlk": "1"} if through_black else {}
    if directions is not None:
        effect.update(directions[direction or next(iter(directions))])
    speed, speed_ms = min(_SPEEDS, key=lambda item: abs(item[1] - duration))

    root = slide._element
    _remove_children(root, (qn("p:transition"),))

    def transition(parent, p14_duration=None):
        element = etree.SubElement(parent, qn("p:transition"), spd=speed)
        if p14_duration is not None:
            element.set(f"{{{_P14}}}dur", str(p14_duration))
        if not advance_on_click:
            element.set("advClick", "0")
        if advance_after_ms is not None:
            element.set("advTm", str(advance_after_ms))
        etree.SubElement(element, qn(tag), effect)
        return element

    if duration == speed_ms:
        holder = transition(root)
    else:
        holder = etree.SubElement(root, _ALTERNATE_CONTENT, nsmap={"mc": _MC})
        choice = etree.SubElement(holder, f"{{{_MC}}}Choice", {"Requires": "p14"}, nsmap={"p14": _P14})
        transition(choice, duration)
        transition(etree.SubElement(holder, f"{{{_MC}}}Fallback"))
    _last_child(root, (qn("p:cSld"), qn("p:clrMapOvr"))).addnext(holder)


def add_build(
    slide,
    shape,
    effect,
    *,
    direction=None,
    trigger="on_click",
    delay_ms=0,
    duration_ms=None,
    by_paragraph=False,
    exit=False,
    iterate=None,
    iterate_delay_ms=None,
):
    """Make ``shape`` enter (or leave, with ``exit=True``) during the slide show.

    ``effect`` is one of appear, fade, fly_in, float_in, wipe, split, or zoom. fly_in
    takes a ``direction`` of bottom (default), left, right, top, bottom_left,
    bottom_right, top_left, or top_right; float_in takes up or down (default up to
    enter, down to leave); wipe takes bottom (default), left, right, or top; split takes
    vertical_out (default), vertical_in, horizontal_in, or horizontal_out; zoom fades as
    it grows unless ``direction`` is in or out. ``trigger`` is on_click (default),
    with_previous, or after_previous; the build starts ``delay_ms`` after its trigger and
    lasts ``duration_ms`` (default 500; appear is instant unless set). With
    ``by_paragraph`` each non-empty paragraph builds in turn, each on the same trigger;
    the shape's background, when it has one, builds with the first paragraph. With
    ``iterate`` set to letter or word (appear and fade only) the text builds a letter or
    a word at a time, ``iterate_delay_ms`` apart (default 50 for a letter, 200 for a
    word). Builds play in the order they are added.
    """
    if effect not in _BUILDS:
        raise ValueError(f"unknown build effect {effect!r}; use one of {', '.join(_BUILDS)}")
    directions = _BUILDS[effect]
    if directions is None and direction is not None:
        raise ValueError(f"a {effect} build takes no direction")
    if directions is not None and direction is not None and direction not in directions:
        raise ValueError(f"unknown {effect} direction {direction!r}; use one of {', '.join(directions)}")
    if trigger not in _TRIGGERS:
        raise ValueError(f"unknown trigger {trigger!r}; use one of {', '.join(_TRIGGERS)}")
    delay = _milliseconds(delay_ms, "delay_ms", minimum=0)
    duration = None if duration_ms is None else _milliseconds(duration_ms, "duration_ms", minimum=1)
    if iterate is not None and iterate not in _ITERATES:
        raise ValueError(f"unknown iterate {iterate!r}; use one of {', '.join(_ITERATES)}")
    if iterate is not None and effect not in ("appear", "fade"):
        raise ValueError("only appear and fade builds can play by letter or word")
    if iterate is None and iterate_delay_ms is not None:
        raise ValueError("iterate_delay_ms needs iterate")
    if iterate is not None:
        unit, interval = _ITERATES[iterate]
        if iterate_delay_ms is not None:
            interval = _milliseconds(iterate_delay_ms, "iterate_delay_ms", minimum=1)
    root = slide._element
    element = shape._element
    if not any(ancestor is root for ancestor in element.iterancestors()):
        raise ValueError("the shape is not on this slide")
    if iterate is not None and not (shape.has_text_frame and shape.text_frame.text.strip()):
        raise ValueError(f"the shape has no text to build by {iterate}")
    steps = [None]
    if by_paragraph:
        paragraphs = shape.text_frame.paragraphs if shape.has_text_frame else []
        steps = [index for index, paragraph in enumerate(paragraphs) if paragraph.text]
        if not steps:
            raise ValueError("the shape has no text to build by paragraph")
        if _has_background(element):
            steps.insert(0, "bg")
    _refuse_newer_timing(root)

    preset, subtype, behaviours = _motion(effect, direction, exit)
    if duration is None:
        duration = 0 if effect == "appear" else 500
    if trigger == "after_previous" and len(steps) > 1:
        # Each paragraph starts when the one before ends: check the last fits before adding any.
        lengths = []
        for step in steps[:-1]:
            if step == "bg":
                continue
            lengths.append(delay + max(duration, 1))
            if iterate is None:
                continue
            text = _paragraph_text(shape.text_frame.paragraphs[step]._p)
            lengths.append((max(len(text) if unit == "lt" else len(text.split()), 1) - 1) * interval)
        _check_start(_after_start(root) + sum(lengths))
    spid = str(shape.shape_id)
    timing, group_id, ids = _timing(root, spid)
    sequence = _main_sequence(timing, ids)
    for index, step in enumerate(steps):
        # The background starts the first paragraph's step, so no step shows an empty shape.
        step_trigger = "with_previous" if index and steps[index - 1] == "bg" else trigger
        parent = _effect_parent(sequence, step_trigger, ids)
        node = _node(
            _node(parent, "par"),
            "cTn",
            id=next(ids),
            presetID=preset,
            presetClass="exit" if exit else "entr",
            presetSubtype=subtype,
            fill="hold",
            grpId=group_id,
            nodeType=_TRIGGERS[step_trigger],
        )
        _starts(node, delay)
        if iterate is not None and step != "bg":
            _node(_node(node, "iterate", type=unit), "tmAbs", val=interval)
        children = _node(node, "childTnLst")
        target = (spid, step)
        if not exit:
            _visibility(children, ids, target, "visible", max(duration - 1, 0) if effect == "appear" else 0)
        for behaviour in behaviours:
            _behaviour(children, ids, target, behaviour, duration, exit)
        if exit:
            _visibility(children, ids, target, "hidden", max(duration - 1, 0))
    if element.tag != qn("p:sp"):
        return
    build = _node(_build_list(timing), "bldP", spid=spid, grpId=group_id)
    if by_paragraph:
        build.set("build", "p")
    if not by_paragraph or steps[0] == "bg":
        build.set("animBg", "1")


def add_emphasis(
    slide,
    shape,
    effect,
    *,
    trigger="on_click",
    delay_ms=0,
    duration_ms=None,
    repeat=1,
    scale=None,
    degrees=None,
    opacity=None,
):
    """Draw the eye to ``shape`` during the slide show, leaving it on the slide.

    ``effect`` is one of pulse (grows a little and back), teeter (rocks and settles),
    grow_shrink (scales by ``scale``, default 1.5, and stays so), spin (turns by
    ``degrees``, default 360, negative to turn counterclockwise), or transparency (fades
    to ``opacity``, default 0.5, and stays so). ``trigger``, ``delay_ms`` and the order
    work as in ``add_build``; ``duration_ms`` defaults to 500 for pulse, 1000 for teeter
    and 2000 for the rest. The effect plays ``repeat`` times (default 1). With
    ``repeat="until_end_of_slide"`` it plays until the slide ends, and nothing can follow
    it after_previous.
    """
    if effect not in _EMPHASES:
        raise ValueError(f"unknown emphasis {effect!r}; use one of {', '.join(_EMPHASES)}")
    for name, value, owner in (("scale", scale, "grow_shrink"), ("degrees", degrees, "spin"), ("opacity", opacity, "transparency")):
        if value is not None and effect != owner:
            raise ValueError(f"only {owner} takes {name}")
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))):
            raise ValueError(f"{name} must be a number")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError(f"{name} must be finite")
    scale = 1.5 if scale is None else scale
    degrees = 360 if degrees is None else degrees
    opacity = 0.5 if opacity is None else opacity
    # In the units the slide saves: 1000ths of a percent and 60000ths of a degree.
    size, angle = round(scale * 100000), round(degrees * 60000)
    if not 0 < size <= _LARGEST:
        raise ValueError(f"scale must be above 0 and at most {_LARGEST // 100000}")
    if not angle:
        raise ValueError("degrees must not be 0")
    if abs(angle) > _LARGEST:
        raise ValueError(f"degrees must be at most {_LARGEST // 60000} either way")
    if not 0 <= opacity < 1:
        raise ValueError("opacity must be at least 0 and below 1")
    if repeat != "until_end_of_slide" and (isinstance(repeat, bool) or not isinstance(repeat, int) or not 1 <= repeat <= _LARGEST // 1000):
        raise ValueError(f'repeat must be a whole number of times, from 1 to {_LARGEST // 1000}, or "until_end_of_slide"')
    if trigger not in _TRIGGERS:
        raise ValueError(f"unknown trigger {trigger!r}; use one of {', '.join(_TRIGGERS)}")
    delay = _milliseconds(delay_ms, "delay_ms", minimum=0)
    preset, duration = _EMPHASES[effect]
    duration = duration if duration_ms is None else _milliseconds(duration_ms, "duration_ms", minimum=1)
    root = slide._element
    if not any(ancestor is root for ancestor in shape._element.iterancestors()):
        raise ValueError("the shape is not on this slide")
    _refuse_newer_timing(root)

    attributes = {"presetID": preset, "presetClass": "emph", "presetSubtype": 0}
    if repeat != 1:
        attributes["repeatCount"] = "indefinite" if repeat == "until_end_of_slide" else repeat * 1000
    children, ids = _add_effect(root, shape, trigger, delay, attributes)
    target = (str(shape.shape_id), None)
    if effect == "pulse":
        _scale(children, ids, target, 105000, max(duration // 2, 1), autoRev=1)
    elif effect == "grow_shrink":
        _scale(children, ids, target, size, duration)
    elif effect == "spin":
        _rotation(children, ids, target, angle, duration, 0)
    elif effect == "teeter":
        edges = [duration * step // 8 for step in (0, 1, 3, 5, 7, 8)]
        for start, end, by in zip(edges, edges[1:], _TEETER):
            _rotation(children, ids, target, by, max(end - start, 1), start)
    else:
        behaviour = _node(children, "set")
        common = _node(behaviour, "cBhvr")
        _node(common, "cTn", id=next(ids), dur=duration, fill="hold")
        _target(common, target)
        _node(_node(common, "attrNameLst"), "attrName").text = "style.opacity"
        _node(_node(behaviour, "to"), "strVal", val=f"{opacity:g}")
        common = _node(_node(children, "animEffect", filter="image", prLst=f"opacity: {opacity:g}"), "cBhvr")
        _node(common, "cTn", id=next(ids), dur=duration, fill="hold")
        _target(common, target)


def add_motion(slide, shape, *, dx, dy, trigger="on_click", delay_ms=0, duration_ms=None):
    """Move ``shape`` in a straight line during the slide show, ``dx`` right and ``dy`` down.

    ``dx`` and ``dy`` are in EMU, rounded to whole EMU. The move starts where the shape is
    drawn, or where its last move on the slide ends, and it stays where it ends; that last
    move must have ended by the time this one starts, or this raises ValueError.
    ``trigger``, ``delay_ms`` and the order work as in ``add_build``; the move lasts
    ``duration_ms`` (default 2000).
    """
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) for value in (dx, dy)):
        raise ValueError("dx and dy must be finite numbers of EMU")
    dx, dy = round(dx), round(dy)
    if not (dx or dy):
        raise ValueError("dx and dy must not both round to 0 EMU")
    if trigger not in _TRIGGERS:
        raise ValueError(f"unknown trigger {trigger!r}; use one of {', '.join(_TRIGGERS)}")
    delay = _milliseconds(delay_ms, "delay_ms", minimum=0)
    duration = 2000 if duration_ms is None else _milliseconds(duration_ms, "duration_ms", minimum=1)
    root = slide._element
    if not any(ancestor is root for ancestor in shape._element.iterancestors()):
        raise ValueError("the shape is not on this slide")
    _refuse_newer_timing(root)

    width, height = _slide_size(slide)
    x, y = dx / width, dy / height
    spid = str(shape.shape_id)
    # PowerPoint measures every path from where the shape is drawn: start from the shape's last move.
    motions = [motion for motion in root.iter(qn("p:animMotion")) if _motion_spid(motion) == spid]
    _check_moves_ended(root, motions, trigger, delay)
    moves = [_path_points(motion.get("path")) for motion in motions]
    start_x, start_y = next((points[1] for points in reversed(moves) if points), (0.0, 0.0))
    # The path's midpoint, in 1000ths of a percent of the slide.
    middle = round((start_x + x / 2) * 100000), round((start_y + y / 2) * 100000)
    if any(abs(value) > _LARGEST for value in middle):
        raise ValueError("dx and dy move the shape farther than the slide can save")
    attributes = {"presetID": 0, "presetClass": "path", "presetSubtype": 0, "accel": 0, "decel": 0}
    children, ids = _add_effect(root, shape, trigger, delay, attributes)
    path = f"M {_fraction(start_x)} {_fraction(start_y)} L {_fraction(start_x + x)} {_fraction(start_y + y)} E"
    motion = _node(children, "animMotion", origin="layout", path=path, pathEditMode="relative", rAng=0, ptsTypes="AA")
    common = _node(motion, "cBhvr")
    _node(common, "cTn", id=next(ids), dur=duration, fill="hold")
    _target(common, (spid, None))
    names = _node(common, "attrNameLst")
    for attribute in ("ppt_x", "ppt_y"):
        _node(names, "attrName").text = attribute
    _node(motion, "rCtr", x=middle[0], y=middle[1])


def prune_builds(slide):
    """Drop the builds of shapes no longer on ``slide``; PowerPoint repairs a deck that keeps them.

    Call it after deleting a shape that had builds.
    """
    root = slide._element
    _refuse_newer_timing(root)
    timing = root.find(qn("p:timing"))
    if timing is None:
        return
    shape_ids = {element.get("id") for element in root.iter(qn("p:cNvPr"))}
    # A media node plays its own shape; an effect sits in the nearest par, seq or excl.
    owners = (qn("p:video"), qn("p:audio"), qn("p:par"), qn("p:seq"), qn("p:excl"))
    for target in list(timing.iter(qn("p:spTgt"))):
        node = next(target.iterancestors(*owners), None)
        if target.get("spid") not in shape_ids and node is not None and node.getparent() is not None:
            node.getparent().remove(node)
    builds = timing.find(qn("p:bldLst"))
    for build in [] if builds is None else list(builds):
        # An entry saved for several PowerPoint versions goes whole when any copy's shape is gone.
        entries = [entry for copy in build for entry in copy] if build.tag == _ALTERNATE_CONTENT else [build]
        if any(entry.get("spid") not in shape_ids for entry in entries):
            builds.remove(build)
    # An empty time node or build list is invalid: drop it, with the time node that holds it.
    while True:
        lists = timing.iter(qn("p:childTnLst"), qn("p:tnLst"), qn("p:bldLst"))
        empty = next((nodes for nodes in lists if not len(nodes)), None)
        if empty is None:
            break
        if empty.tag == qn("p:childTnLst"):
            empty = empty.getparent().getparent()
        empty.getparent().remove(empty)
    if not len(timing):
        root.remove(timing)


def clear_animations(slide):
    """Remove the transition into ``slide`` and all of its builds."""
    _remove_children(slide._element, (qn("p:transition"), qn("p:timing")))


def describe_builds(slide):
    """Describe how ``slide`` enters and builds, as text to print and check against the plan.

    It names the transition, the shapes on the slide from the start, and the click steps
    as saved, each effect with its trigger and delay. A preview cannot show this: it
    draws the slide after its last build.
    """
    root = slide._element
    elements = {node.get("id"): node.getparent().getparent() for node in root.iter(qn("p:cNvPr"))}
    timing = _saved(root, qn("p:timing"))
    effects = [] if timing is None else [node for node in timing.iter(qn("p:cTn")) if node.get("presetClass")]
    hidden, paragraphs = {}, set()
    for effect in effects:
        target = effect.find(f".//{qn('p:spTgt')}")
        # Emphasis and motion leave the shape as it is.
        if target is None or effect.get("presetClass") not in ("entr", "exit"):
            continue
        entrance = effect.get("presetClass") == "entr"
        # Paragraph builds hide only their paragraphs; the shape's first whole-shape effect decides the rest.
        if target.find(qn("p:txEl")) is None:
            hidden.setdefault(target.get("spid"), entrance)
        elif entrance:
            paragraphs.add(target.get("spid"))

    sequence = None if timing is None else timing.find(f"{qn('p:tnLst')}//{qn('p:cTn')}[@nodeType='mainSeq']")
    groups = [] if sequence is None else sequence.iterfind(f"{qn('p:childTnLst')}/{qn('p:par')}/{qn('p:cTn')}")
    names = _build_names()
    size = _slide_size(slide)
    steps, clicks, described, notes = [], 0, 0, []
    for group in groups:
        automatic = group.find(f"{qn('p:stCondLst')}/{qn('p:cond')}[@evt='onBegin']") is not None
        if not automatic:
            clicks += 1
            notes.append([None, False, False])
        heading = f"Click {clicks}" if not automatic else f"After click {clicks}, automatically"
        steps.append(f"{'When the slide appears' if not clicks else heading}:")
        for effect in group.iter(qn("p:cTn")):
            if not effect.get("presetClass") and effect.get("nodeType") not in _STARTS:
                continue
            described += bool(effect.get("presetClass"))
            target = effect.find(f".//{qn('p:spTgt')}")
            steps.append(f"  {_describe_effect(effect, target, elements, names, size)}")
            if notes and effect.get("presetClass") == "entr" and target is not None:
                notes[-1][1] = True
                notes[-1][2] = notes[-1][2] or _shows_content(target, elements)
        if not automatic:
            notes[-1][0] = len(steps)
    for index, entered, content in reversed(notes):
        if entered and not content:
            steps.insert(index, "  (this click shows no text, picture, chart or table)")

    shown = [
        _label(spid, element) + (", except paragraphs built later" if spid in paragraphs else "")
        for spid, element in _shown(root.find(f"{qn('p:cSld')}/{qn('p:spTree')}"), hidden)
    ]
    lines = [_describe_transition(_saved(root, qn("p:transition"))), "Shown from the start:" if shown else "Shown from the start: nothing"]
    lines += [f"  {label}" for label in shown]
    lines += steps or ["Builds: none"]
    others = len(effects) - described
    if others > 0:
        lines.append(f"Also {others} effect{'s' if others > 1 else ''} that play{'' if others > 1 else 's'} on a trigger or with media, not described here")
    return "\n".join(lines)


def _milliseconds(value, name, *, minimum):
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= _LARGEST:
        raise ValueError(f"{name} must be a whole number of milliseconds, from {minimum} to {_LARGEST}")
    return value


def _refuse_newer_timing(root):
    if any(_holds(child, (qn("p:timing"),)) for child in root if child.tag == _ALTERNATE_CONTENT):
        raise ValueError("the slide's builds are saved for newer PowerPoint versions; clear_animations first")


def _timing(root, spid):
    """The slide's timing (created after the transition when missing), the shape's next group id, and the next ids."""
    timing = root.find(qn("p:timing"))
    if timing is None:
        timing = etree.SubElement(root, qn("p:timing"))
        tags = (qn("p:cSld"), qn("p:clrMapOvr"), qn("p:transition"))
        _last_child(root, tags).addnext(timing)
    group_id = 1 + max((int(group) for group in _group_ids(timing, spid)), default=-1)
    ids = count(1 + max((int(node.get("id")) for node in timing.iter(qn("p:cTn"))), default=0))
    return timing, group_id, ids


def _build_list(timing):
    builds = timing.find(qn("p:bldLst"))
    if builds is None:
        builds = etree.SubElement(timing, qn("p:bldLst"))
        timing.find(qn("p:tnLst")).addnext(builds)
    return builds


def _add_effect(root, shape, trigger, delay, attributes):
    """Add one whole-shape effect after the slide's builds; return its behaviour list and the next ids."""
    spid = str(shape.shape_id)
    timing, group_id, ids = _timing(root, spid)
    parent = _effect_parent(_main_sequence(timing, ids), trigger, ids)
    node = _node(_node(parent, "par"), "cTn", id=next(ids), **attributes, fill="hold", grpId=group_id, nodeType=_TRIGGERS[trigger])
    _starts(node, delay)
    children = _node(node, "childTnLst")
    if shape._element.tag == qn("p:sp"):
        _node(_build_list(timing), "bldP", spid=spid, grpId=group_id, animBg=1)
    return children, ids


def _scale(parent, ids, target, size, duration, **timing):
    behaviour = _node(parent, "animScale")
    common = _node(behaviour, "cBhvr")
    _node(common, "cTn", id=next(ids), dur=duration, **timing, fill="hold")
    _target(common, target)
    _node(behaviour, "by", x=size, y=size)


def _rotation(parent, ids, target, by, duration, delay):
    common = _node(_node(parent, "animRot", by=by), "cBhvr")
    node = _node(common, "cTn", id=next(ids), dur=duration, fill="hold")
    if delay:
        _starts(node, delay)
    _target(common, target)
    _node(_node(common, "attrNameLst"), "attrName").text = "r"


def _slide_size(slide):
    presentation = slide.part.package.presentation_part.presentation
    return presentation.slide_width, presentation.slide_height


def _fraction(value):
    text = f"{value:.5f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def _motion_spid(motion):
    target = motion.find(f"{qn('p:cBhvr')}/{qn('p:tgtEl')}/{qn('p:spTgt')}")
    return None if target is None else target.get("spid")


def _check_moves_ended(root, motions, trigger, delay):
    """Raise unless each of a shape's moves is known to have ended when a move added now starts."""
    sequence = root.find(f"{qn('p:timing')}/{qn('p:tnLst')}//{qn('p:cTn')}[@nodeType='mainSeq']")
    clicks = [] if sequence is None else sequence.findall(f"{qn('p:childTnLst')}/{qn('p:par')}/{qn('p:cTn')}")
    # A move in a new click starts once every earlier click has played.
    start = None
    if trigger != "on_click" and clicks:
        last = clicks[-1].find(qn("p:childTnLst"))[-1][0]
        start = _start(last) + (_length(last) if trigger == "after_previous" else 0) + delay
    for motion in motions:
        # The effect, its sub-group, its click group, and the main sequence.
        nodes = list(motion.iterancestors(qn("p:cTn")))
        if len(nodes) < 4 or nodes[3] is not sequence:
            raise ValueError("the shape already moves on a trigger, so this move cannot tell where the shape starts")
        effect, subgroup, click = nodes[:3]
        end = _start(subgroup) + _start(effect) + _span(effect)
        if start is not None and click is clicks[-1] and end > start:
            raise ValueError(f"the shape is still moving {end} ms into the click, past this move's start at {start} ms; use after_previous, on_click or a longer delay_ms")


def _path_points(path):
    """Where a motion path begins and ends, in fractions of the slide, or None when it uses a command not read here."""
    point = start = (0.0, 0.0)
    begin = None
    tokens = _PATH_TOKENS.findall(path or "")
    index = 0
    while index < len(tokens):
        command = tokens[index]
        index += 1
        if command in ("E", "e"):
            break
        if command in ("Z", "z"):
            point = start
            continue
        if command.lower() not in _PATH_POINTS:
            return None
        numbers = []
        while index < len(tokens) and not tokens[index].isalpha():
            numbers.append(float(tokens[index]))
            index += 1
        size = 2 * _PATH_POINTS[command.lower()]
        if not numbers or len(numbers) % size:
            return None
        for end in range(size, len(numbers) + 1, size):
            x, y = numbers[end - 2], numbers[end - 1]
            point = (point[0] + x, point[1] + y) if command.islower() else (x, y)
            if command in ("M", "m") and end == size:
                start = point
                begin = point if begin is None else begin
    return (0.0, 0.0) if begin is None else begin, point


def _describe_motion(effect, size):
    motion = effect.find(f".//{qn('p:animMotion')}")
    points = None if motion is None else _path_points(motion.get("path"))
    if points is None:
        return "motion path"
    (begin_x, begin_y), (end_x, end_y) = points
    moves = []
    for share, side, directions in ((end_x - begin_x, size[0], ("left", "right")), (end_y - begin_y, size[1], ("up", "down"))):
        inches = round(abs(share) * side / _EMU_PER_INCH, 2)
        if inches:
            moves.append(f"{inches:.2f} in {directions[share > 0]}")
    return f"motion path, moves {' and '.join(moves)}" if moves else "motion path, ends where it starts"


def _holds(element, tags):
    if element.tag in tags:
        return True
    if element.tag != _ALTERNATE_CONTENT:
        return False
    return any(choice[0].tag in tags for choice in element if len(choice))


def _remove_children(root, tags):
    for child in list(root):
        if _holds(child, tags):
            root.remove(child)


def _last_child(root, tags):
    return [child for child in root if _holds(child, tags)][-1]


def _motion(effect, direction, exit):
    """The preset, its subtype, and its behaviours after the visibility switch."""
    if effect == "appear":
        return 1, 0, []
    if effect == "fade":
        return 10, 0, [("fade",)]
    if effect == "fly_in":
        subtype, x, y = _FLIES[direction or "bottom"]
        return 2, subtype, [("ppt_x", x, True), ("ppt_y", y, True)]
    if effect == "float_in":
        rising = (direction or ("down" if exit else "up")) == "up"
        preset = 42 if rising != exit else 47
        y = "#ppt_y+.1" if preset == 42 else "#ppt_y-.1"
        return preset, 0, [("fade",), ("ppt_x", "#ppt_x", False), ("ppt_y", y, False)]
    if effect == "wipe":
        subtype, name = _WIPES[direction or "bottom"]
        return 22, subtype, [(name,)]
    if effect == "split":
        subtype, name = _BARNS[direction or "vertical_out"]
        return 16, subtype, [(name,)]
    subtype = (32 if exit else 16) if direction is None else (16 if direction == "in" else 32)
    shrunk = (subtype == 16) != exit
    sizes = [("ppt_w", "0" if shrunk else "4*#ppt_w", False), ("ppt_h", "0" if shrunk else "4*#ppt_h", False)]
    if direction is None:
        return 53, subtype, [*sizes, ("fade",)]
    return 23, subtype, sizes


def _main_sequence(timing, ids):
    """The main sequence's list of click groups, created when the slide has none."""
    sequence = timing.find(f"{qn('p:tnLst')}//{qn('p:cTn')}[@nodeType='mainSeq']")
    if sequence is not None:
        groups = sequence.find(qn("p:childTnLst"))
        return _node(sequence, "childTnLst") if groups is None else groups
    roots = timing.find(qn("p:tnLst"))
    if roots is None:
        roots = etree.Element(qn("p:tnLst"))
        timing.insert(0, roots)
    root = roots.find(f".//{qn('p:cTn')}[@nodeType='tmRoot']")
    if root is None:
        root = _node(_node(roots, "par"), "cTn", id=next(ids), dur="indefinite", restart="never", nodeType="tmRoot")
    children = root.find(qn("p:childTnLst"))
    if children is None:
        children = _node(root, "childTnLst")
    seq = etree.Element(qn("p:seq"), concurrent="1", nextAc="seek")
    children.insert(0, seq)
    sequence = _node(seq, "cTn", id=next(ids), dur="indefinite", nodeType="mainSeq")
    for conditions, event in (("prevCondLst", "onPrev"), ("nextCondLst", "onNext")):
        _node(_node(_node(seq, conditions), "cond", evt=event, delay=0), "tgtEl").append(etree.Element(qn("p:sldTgt")))
    return _node(sequence, "childTnLst")


def _effect_parent(sequence, trigger, ids):
    """Where the next effect goes: a new click group, the last sub-group, or a new one after it."""
    groups = [par[0] for par in sequence]
    if trigger == "on_click" or not groups:
        group = _node(_node(sequence, "par"), "cTn", id=next(ids), fill="hold")
        conditions = _node(group, "stCondLst")
        _node(conditions, "cond", delay="indefinite")
        if trigger != "on_click":
            _node(_node(conditions, "cond", evt="onBegin", delay=0), "tn", val=sequence.getparent().get("id"))
        subgroups = _node(group, "childTnLst")
        start = 0
    else:
        subgroups = groups[-1].find(qn("p:childTnLst"))
        last = subgroups[-1][0]
        if trigger == "with_previous":
            return last.find(qn("p:childTnLst"))
        if any(par[0].get("repeatCount") == "indefinite" for par in last.find(qn("p:childTnLst"))):
            raise ValueError("an after_previous effect cannot follow one that repeats until the end of the slide; use with_previous or on_click")
        start = _start(last) + _length(last)
        _check_start(start)
    subgroup = _node(_node(subgroups, "par"), "cTn", id=next(ids), fill="hold")
    _starts(subgroup, start)
    return _node(subgroup, "childTnLst")


def _check_start(start):
    if start > _LARGEST:
        raise ValueError(f"an after_previous effect here would start {start} ms in, past the {_LARGEST} ms a slide can time; shorten what plays before it")


def _after_start(root):
    """When an after_previous effect added now would start in its click: after the main sequence's last sub-group."""
    groups = root.find(f"{qn('p:timing')}/{qn('p:tnLst')}//{qn('p:cTn')}[@nodeType='mainSeq']/{qn('p:childTnLst')}")
    if groups is None or not len(groups):
        return 0
    last = groups[-1][0].find(qn("p:childTnLst"))[-1][0]
    return _start(last) + _length(last)


def _length(subgroup):
    """How long a sub-group plays: until its last effect ends."""
    return max((_start(par[0]) + _span(par[0]) for par in subgroup.find(qn("p:childTnLst"))), default=0)


def _span(effect):
    """How long an effect plays from its start: its behaviours, a step per letter or word after the first, and its repeats."""
    end = 0
    for behaviour in effect.find(qn("p:childTnLst")):
        node = behaviour.find(f".//{qn('p:cTn')}")
        if node is not None and (node.get("dur") or "").isdigit():
            plays = 2 if node.get("autoRev") in ("1", "true") else 1
            end = max(end, _start(node) + int(node.get("dur")) * plays)
    iterate = effect.find(qn("p:iterate"))
    if iterate is not None and iterate.get("type") in _UNITS:
        end += (max(_units(effect, iterate.get("type")), 1) - 1) * _interval(iterate, end)
    # An endless repeat counts once.
    repeat = effect.get("repeatCount") or ""
    return end * int(repeat) // 1000 if repeat.isdigit() else end


def _units(effect, unit):
    """How many letters or words of text an effect's target builds through."""
    target = effect.find(f".//{qn('p:spTgt')}")
    if target is None:
        return 0
    root = effect.getroottree().getroot()
    element = next((node.getparent().getparent() for node in root.iter(qn("p:cNvPr")) if node.get("id") == target.get("spid")), None)
    text = "" if element is None else _target_text(target, element)
    return len(text) if unit == "lt" else len(text.split())


def _interval(iterate, span):
    """The time between letters or words: set in ms, or as a share of the effect in 1000ths of a percent."""
    absolute = iterate.find(qn("p:tmAbs"))
    if absolute is not None:
        value = absolute.get("val") or "0"
        return int(value) if value.isdigit() else 0
    share = iterate.find(qn("p:tmPct"))
    value = "0" if share is None else share.get("val") or "0"
    return span * int(value) // 100000 if value.isdigit() else 0


def _start(node):
    condition = node.find(f"{qn('p:stCondLst')}/{qn('p:cond')}")
    delay = "0" if condition is None else condition.get("delay") or "0"
    return int(delay) if delay.isdigit() else 0


def _group_ids(timing, spid):
    for build in timing.iterfind(f"{qn('p:bldLst')}/*[@spid='{spid}']"):
        yield build.get("grpId", "0")
    for node in timing.iter(qn("p:cTn")):
        target = node.find(f".//{qn('p:spTgt')}")
        if node.get("grpId") is not None and target is not None and target.get("spid") == spid:
            yield node.get("grpId")


def _has_background(element):
    """Whether a shape's fill or outline shows, so PowerPoint builds it before the text."""
    properties = element.find(qn("p:spPr"))
    style = element.find(qn("p:style"))
    line = None if properties is None else properties.find(qn("a:ln"))
    for parent, reference in ((properties, "a:fillRef"), (line, "a:lnRef")):
        if parent is not None and parent.find(qn("a:noFill")) is not None:
            continue
        if parent is not None and any(parent.find(tag) is not None for tag in _FILLS):
            return True
        styled = None if style is None else style.find(qn(reference))
        if styled is not None and styled.get("idx") != "0":
            return True
    return False


def _visibility(parent, ids, target, value, delay):
    behaviour = _node(parent, "set")
    common = _node(behaviour, "cBhvr")
    _starts(_node(common, "cTn", id=next(ids), dur=1, fill="hold"), delay)
    _target(common, target)
    _node(_node(common, "attrNameLst"), "attrName").text = "style.visibility"
    _node(_node(behaviour, "to"), "strVal", val=value)


def _behaviour(parent, ids, target, behaviour, duration, exit):
    if len(behaviour) == 1:
        common = _node(_node(parent, "animEffect", transition="out" if exit else "in", filter=behaviour[0]), "cBhvr")
        _node(common, "cTn", id=next(ids), dur=duration)
        _target(common, target)
        return
    attribute, far, additive = behaviour
    animation = _node(parent, "anim", calcmode="lin", valueType="num")
    common = _node(animation, "cBhvr", additive="base") if additive else _node(animation, "cBhvr")
    timing = _node(common, "cTn", id=next(ids), dur=duration)
    if not exit:
        timing.set("fill", "hold")
    _target(common, target)
    _node(_node(common, "attrNameLst"), "attrName").text = attribute
    values = (far, f"#{attribute}") if not exit else (f"#{attribute}", far)
    times = _node(animation, "tavLst")
    for time, value in zip((0, 100000), values):
        value = value.replace("#", "") if exit else value
        _node(_node(_node(times, "tav", tm=time), "val"), "fltVal" if value == "0" else "strVal", val=value)


def _target(parent, target):
    spid, step = target
    shape = _node(_node(parent, "tgtEl"), "spTgt", spid=spid)
    if step == "bg":
        _node(shape, "bg")
    elif step is not None:
        _node(_node(shape, "txEl"), "pRg", st=step, end=step)


def _starts(node, delay):
    _node(_node(node, "stCondLst"), "cond", delay=delay)


def _saved(root, tag):
    """``root``'s child with ``tag``, or its first copy saved for newer PowerPoint versions."""
    for child in root:
        if child.tag == tag:
            return child
        if child.tag == _ALTERNATE_CONTENT:
            saved = next((choice[0] for choice in child if len(choice) and choice[0].tag == tag), None)
            if saved is not None:
                return saved
    return None


def _describe_transition(transition):
    if transition is None:
        return "Transition: none"
    effects = [child for child in transition if child.tag not in (qn("p:sndAc"), qn("p:extLst"))]
    kind = "none"
    if effects:
        duration = transition.get(f"{{{_P14}}}dur") or dict(_SPEEDS).get(transition.get("spd", "fast"), 500)
        kind = f"{_transition_kind(effects[0])}, {duration} ms"
    click = transition.get("advClick", "1") not in ("0", "false")
    after = transition.get("advTm")
    if click and after:
        advance = f"advances on a click or after {after} ms"
    elif after:
        advance = f"advances after {after} ms"
    else:
        advance = "advances on a click" if click else "does not advance on a click"
    return f"Transition: {kind}, {advance}"


def _transition_kind(effect):
    """The set_transition kind, direction and through_black that a transition effect stands for."""
    kind = _TRANSITION_KINDS.get(effect.tag)
    if kind is None:
        return etree.QName(effect).localname
    directions = _TRANSITIONS[kind][1] or {}
    # Leave out the values a missing attribute means: left, horizontal, and out.
    saved = {name: value for name, value in effect.attrib.items() if name in ("dir", "orient") and value not in ("l", "horz", "out")}
    direction = next((name for name, attributes in directions.items() if attributes == saved), None)
    through_black = " through black" if effect.get("thruBlk") in ("1", "true") else ""
    return f"{kind}{f' {direction}' if direction else ''}{through_black}"


def _build_names():
    """The add_build effect, with its direction, or the add_emphasis effect that each preset stands for."""
    names = {}
    for exit in (False, True):
        for effect, directions in _BUILDS.items():
            # A named direction wins over the default it shares a preset with; zoom's default has its own.
            for direction in (*(directions or ()), None):
                preset, subtype, _ = _motion(effect, direction, exit)
                key = ("exit" if exit else "entr", str(preset), str(subtype))
                names.setdefault(key, effect if direction is None else f"{effect} {direction}")
    names.update({("emph", str(preset), "0"): effect for effect, (preset, _) in _EMPHASES.items()})
    return names


def _describe_effect(effect, target, elements, names, size):
    start = _STARTS.get(effect.get("nodeType"), "on a trigger")
    if _start(effect):
        start += f", delay {_start(effect)} ms"
    kind, preset = effect.get("presetClass"), effect.get("presetID")
    name = names.get((kind, preset, effect.get("presetSubtype") or "0"))
    what = f"{_CLASSES.get(kind, 'other')} {name}" if name else f"{_CLASSES.get(kind, 'other')} effect (preset {preset})"
    if kind == "path":
        what = _describe_motion(effect, size)
    iterate = effect.find(qn("p:iterate"))
    if iterate is not None and iterate.get("type") in _UNITS:
        share = iterate.find(qn("p:tmPct"))
        value = "0" if share is None else share.get("val") or "0"
        apart = f"{_interval(iterate, 0)} ms" if share is None else f"{int(value) / 1000 if value.isdigit() else 0:g}% of the effect"
        what += f", by {_UNITS[iterate.get('type')]} {apart} apart"
    repeat = effect.get("repeatCount") or ""
    if repeat == "indefinite":
        what += ", repeats until the end of the slide"
    elif repeat.isdigit() and repeat != "1000":
        what += f", plays {int(repeat) / 1000:g} times"
    if target is None:
        return f"{start}: {what}, not on a shape"
    spid = target.get("spid")
    element = elements.get(spid)
    part = ""
    paragraphs = target.find(f"{qn('p:txEl')}/{qn('p:pRg')}")
    if target.find(qn("p:bg")) is not None:
        part = "background of "
    elif paragraphs is not None:
        first, last = (int(paragraphs.get(edge, "0")) for edge in ("st", "end"))
        texts = [] if element is None else element.findall(f"{qn('p:txBody')}/{qn('a:p')}")
        part = f"paragraphs {first + 1}-{last + 1} of "
        if first == last:
            part = f'paragraph {first + 1} "{_text(texts[first])}" of ' if first < len(texts) else f"paragraph {first + 1} of "
    elif len(target):
        part = "part of "
    return f"{start}: {what}, {part}{_label(spid, element)}"


def _target_text(target, element):
    """The text a target builds: the whole shape's, or its paragraphs', with a space for each line break."""
    paragraphs = element.findall(f"{qn('p:txBody')}/{qn('a:p')}")
    span = target.find(f"{qn('p:txEl')}/{qn('p:pRg')}")
    if span is not None:
        paragraphs = paragraphs[int(span.get("st", "0")) : int(span.get("end", "0")) + 1]
    return " ".join(_paragraph_text(paragraph) for paragraph in paragraphs)


def _paragraph_text(paragraph):
    return "".join(" " if node.tag == qn("a:br") else node.text or "" for node in paragraph.iter(qn("a:t"), qn("a:br")))


def _shown(tree, hidden):
    """Each shape on the slide from the start, looking inside groups, with its id."""
    for element in tree:
        if element.tag not in _SHAPE_TAGS:
            continue
        properties = element.find(f"*/{qn('p:cNvPr')}")
        if properties is None or properties.get("hidden") in ("1", "true") or hidden.get(properties.get("id")):
            continue
        if element.tag == qn("p:grpSp"):
            yield from _shown(element, hidden)
            continue
        yield properties.get("id"), element


def _shows_content(target, elements):
    """Whether an entrance on ``target`` shows text, a picture, a chart, a table, or media."""
    if target.find(qn("p:bg")) is not None:
        return False
    if target.find(qn("p:txEl")) is not None:
        return True
    element = elements.get(target.get("spid"))
    if element is None:
        return False
    frames = (qn("p:pic"), qn("p:graphicFrame"))
    return element.tag in frames or next(element.iter(*frames), None) is not None or bool(_text(element))


def _label(spid, element):
    if element is None:
        return f"shape {spid} (not on the slide)"
    text = "" if element.tag == qn("p:grpSp") else _text(element)
    if text:
        return f'shape {spid} "{text}"'
    properties = element.find(f"*/{qn('p:cNvPr')}")
    name = None if properties is None else properties.get("name")
    return f"shape {spid} ({name})" if name else f"shape {spid}"


def _text(element):
    """The text of a shape or paragraph on one line, cut to about 40 characters."""
    paragraphs = (_paragraph_text(paragraph) for paragraph in element.iter(qn("a:p")))
    text = " ".join(" ".join(paragraphs).split())
    return text if len(text) <= 40 else f"{text[:39].rstrip()}…"


def _node(parent, tag, **attributes):
    return etree.SubElement(parent, qn(f"p:{tag}"), {name: str(value) for name, value in attributes.items()})
