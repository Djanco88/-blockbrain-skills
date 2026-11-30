"""Errors that stop a diagram, with a message that says how to fix it, and warnings printed after drawing."""

import math
import re

from . import measure
from .layout import D2Error, covered_boxes, through_boxes
from .source import (
    ARROW,
    BASE_FONT,
    EDGE_FONT,
    RESERVED,
    STRING,
    parent,
    split_key,
    unquote,
)

MAX_BOXES = 16
MAX_ACTORS = 7
MAX_MESSAGES = 14
MIN_PT = 10


def _reserved_message(word):
    return f"`{word}` is a D2 keyword and cannot name a shape: rename the key (for example `{word}_side`) and set its text with `label: {word.capitalize()}`"


def check_source(src):
    """Mistakes D2 reports without saying how to fix them."""
    errors = []
    depth, classes = 0, None  # `classes`: the depth of the classes block being read
    for line in src.split("\n"):
        line = STRING.sub('"s"', line).split("#", 1)[0]
        if classes is None and re.search(r"(?:^|[;{])\s*classes\s*:\s*\{", line):
            classes = depth
        inside = classes is not None
        depth += line.count("{") - line.count("}")
        if inside and depth <= classes:
            classes = None
        m = re.match(r"\s*([\w-]+)\s*:\s*\{", line)
        # A class may be named like a keyword: the `link` role is.
        if (
            m
            and not inside
            and m.group(1) in RESERVED - {"style", "label", "vars", "classes"}
        ):
            errors.append(_reserved_message(m.group(1)))
        for m in re.finditer(
            r"(?:^|[{;])\s*(top|left|width|height)\s*:\s*([^\s;{}]+)", line
        ):
            if not re.fullmatch(r"-?\d+", m.group(2)):
                errors.append(
                    f"`{m.group(1)}: {m.group(2)}` sets a position or size, which must be a number: name the shape differently and set its text with `label:`"
                )
        if not ARROW.search(line):
            continue
        chain = re.split(r"[:{]", line, maxsplit=1)[0]
        for end in ARROW.split(chain):
            for segment in split_key(end.strip().lstrip("(").split(")")[0].strip()):
                if unquote(segment) == segment and segment in RESERVED:
                    errors.append(_reserved_message(segment))
    if errors:
        raise D2Error("; ".join(dict.fromkeys(errors)))


def check_diagram(d, src):
    """Budgets and silent D2 mistakes, on the laid-out model."""
    errors = []
    leaves = [n for n in d.leaves() if not {"gap", "lane"} & set(n.classes)]
    if d.sequence is not None:
        if len(d.actors) > MAX_ACTORS:
            errors.append(
                f"{len(d.actors)} actors is over the budget of {MAX_ACTORS}: merge actors that always act together"
            )
        if len(d.edges) > MAX_MESSAGES:
            errors.append(
                f"{len(d.edges)} messages is over the budget of {MAX_MESSAGES}: drop replies that add nothing, or split the flow into two diagrams"
            )
        leaves = [n for n in leaves if n.key in d.actors]
    if len(leaves) > MAX_BOXES:
        errors.append(
            f"{len(leaves)} boxes is over the budget of {MAX_BOXES}: elide repeated nodes with one `class: gap` node, or merge nodes that always travel together"
        )
    emphasis = [k for k, n in d.nodes.items() if "emphasis" in n.classes]
    if len(emphasis) > 1:
        errors.append(
            f"{len(emphasis)} shapes use `class: emphasis` ({', '.join(emphasis)}): keep it on the single focal shape and use `primary` or `secondary` for the others"
        )
    # D2 turns `cls.member -> x` into a new untyped member.
    if re.search(r"shape\s*:\s*class\b", src):
        classes = {
            k
            for k, n in d.nodes.items()
            if n.table and any(r[0][:1] in "+-#~" for r in n.table["rows"])
        }
        for e in d.edges:
            if bad := next(
                (end for end in (e.src, e.dst) if parent(end) in classes), None
            ):
                errors.append(
                    f"`{bad}`: connect classes, not members. Use `{parent(bad)} -> ...`; the member already shows the type."
                )
    errors += _lint(d)
    if errors:
        raise D2Error("; ".join(dict.fromkeys(errors)))


def _lint(d):
    """Dotted keys that silently create shapes: an arrow into a shape's own child, a key whose whole path is
    the tail of a longer one (`api` next to `cloud.api`, `svc.api` next to `backend.svc.api`), or a key with
    the same name as a deeper shape in its own container (`backend.primary` next to `backend.db.primary`)."""
    errors = []
    for e in d.edges:
        a, b = e.src, e.dst
        if b.startswith(a + ".") or a.startswith(b + "."):
            outer, inner = sorted((a, b), key=len)
            errors.append(
                f"`{a} -> {b}` connects `{outer}` to a shape nested inside it: dotted keys put `{inner}` inside `{outer}`. For a hierarchy, declare sibling shapes and connect them (`cto -> platform`)"
            )
    ids = set(d.nodes)
    for i in sorted(ids):
        parts = split_key(i)
        twins = sorted(o for o in ids if o != i and _twin(parts, split_key(o)))
        if twins:
            errors.append(
                f"`{i}` is also declared as `{twins[0]}`: a reference outside its container must use the full path `{twins[0]}`, otherwise D2 creates a second, empty node"
            )
    return errors


def _twin(parts, other):
    """Whether `other` shadows `parts`: it ends with the whole path, or it sits deeper in the same container
    under the same name."""
    if other[-len(parts) :] == parts:
        return True
    return (
        len(other) > len(parts)
        and other[-1] == parts[-1]
        and other[: len(parts) - 1] == parts[:-1]
    )


def _small_text(what, size, factor, smaller):
    """How much larger the diagram must be drawn for MIN_PT text, else how to make it smaller. Both numbers
    round away from MIN_PT, so following the factor clears the warning."""
    return (
        f"{what} text is {math.floor(size * 10) / 10:.1f} pt; {MIN_PT} pt needs the diagram drawn about "
        f"{math.ceil(factor * 100) / 100:.2f}x larger. If that does not fit inside the slide's content margins, "
        f"make the diagram smaller instead: {smaller}, flip direction, or split it into two diagrams. "
        "Never grow the area past the margins."
    )


def print_warnings(d, k):
    """Print readability problems worth a second look; the diagram is drawn anyway."""
    out = []

    def pt(size):
        return size * k / 12700

    # Text the author made smaller than the default is fixed by its own `font-size`, not the diagram's size.
    shrunk = [
        n for n in d.nodes.values() if n.label and not n.table and n.size < BASE_FONT
    ]
    shrunk += [e for e in d.edges if e.label and e.size < EDGE_FONT]
    shrunk = [x for x in shrunk if pt(x.size) < MIN_PT]
    skip = {id(x) for x in shrunk}
    if shrunk:
        names = ", ".join(
            f"`{x.src} -> {x.dst}`" if hasattr(x, "src") else f"`{x.key}`"
            for x in shrunk
        )
        out.append(
            f"the text of {names} is under {MIN_PT} pt: raise its `style.font-size` to at least "
            f"{math.ceil(MIN_PT * 12700 / k)}"
        )
    small = [pt(n.size) for n in d.nodes.values() if n.table] + [
        pt(e.size) for e in d.edges if e.label and id(e) not in skip
    ]
    box = min(
        [
            pt(n.size)
            for n in d.nodes.values()
            if n.label and not n.table and id(n) not in skip
        ]
        or [pt(BASE_FONT)]
    )
    need = MIN_PT / min([box] + small)
    if box < MIN_PT:
        out.append(_small_text("box", box, need, "remove boxes or shorten labels"))
    elif need > 1:
        out.append(
            _small_text(
                "table or arrow label", min(small), need, "drop a column or a label"
            )
        )
    for n in d.leaves():
        if n.table or n.kind in ("lane", "text") or not n.label:
            continue
        needed = measure.text_box(n.label, n.size, d.font, n.bold)[0]
        if needed > 1.03 * measure.room(
            n.kind, n.w, n.size
        ):  # D2 rounds sizes to whole pixels
            out.append(
                f"the text of `{n.key}` may overflow its box: shorten it or break it with \\n"
            )
    for e, n in covered_boxes(d):
        out.append(
            f"the label of `{e.src} -> {e.dst}` covers `{n.key}`: give the arrow more room or shorten the label"
        )
    for e, n in through_boxes(d):
        out.append(
            f"the arrow `{e.src} -> {e.dst}` passes through `{n.key}`: reorder the declarations or connect through a different side"
        )
    containers = [
        d.nodes[c]
        for c in sorted(d.containers)
        if c in d.nodes and d.nodes[c].kind != "lane"
    ]
    for i, a in enumerate(containers):
        for b in containers[i + 1 :]:
            if a.key.startswith(b.key + ".") or b.key.startswith(a.key + "."):
                continue
            if (
                a.x < b.x + b.w
                and b.x < a.x + a.w
                and a.y < b.y + b.h
                and b.y < a.y + a.h
            ):
                out.append(
                    f"the groups `{a.key}` and `{b.key}` overlap: drop the positions that keep them apart or rebuild without keep_positions"
                )
    for message in dict.fromkeys(out):
        print(f"pptx_diagrams warning: {message}")
