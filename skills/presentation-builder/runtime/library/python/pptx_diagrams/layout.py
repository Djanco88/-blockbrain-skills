"""Run the d2 CLI with TALA and read its SVG back into a diagram model; pick the seed that suits the slide."""

import base64
import html
import itertools
import math
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from lxml import etree
from PIL import ImageColor

from . import measure, source
from .source import BASE_FONT, TABLE_TEXT, parent

NS = "{http://www.w3.org/2000/svg}"
EDGE_ID = re.compile(r"^(?:(.*)\.)?\((.+?) (->|<-|<->|--) (.+?)\)\[(\d+)\]$")
# A sequence actor's lifeline is an edge with no target.
LIFELINE = re.compile(r"^\((.+?) -- \)\[\d+\]$")
# Every theme colour is overridden with a value of this family, so any other colour in the SVG was set by the
# author and is kept; these ones get the role styles.
SENTINEL = "#0201"
THEME_KEYS = [f"N{i}" for i in range(1, 8)] + [f"B{i}" for i in range(1, 7)]
THEME_KEYS += ["AA2", "AA4", "AA5", "AB4", "AB5"]
SEEDS = (1, 2, 3, 4, 5)
# Average character width of a text label, in font sizes.
TEXT_WIDTH = 0.5
MAX_PT = 20


class D2Error(ValueError):
    pass


@dataclass
class Node:
    key: str
    kind: str  # rect, diamond, cylinder, oval, hexagon, parallelogram, page, text, table, lane
    x: float = 0
    y: float = 0
    w: float = 0
    h: float = 0
    label: str = ""
    size: float = BASE_FONT
    classes: list = field(default_factory=list)
    fill: str | None = None  # author colours; None takes the role style
    stroke: str | None = None
    color: str | None = None
    dashed: bool = False
    # Author looks, each None (or 0, False) for the default: D2's style.stroke-width, border-radius, bold
    # (False sets the whole label regular), opacity and shadow.
    border: float | None = None
    radius: float = 0
    bold: bool | None = None
    opacity: float | None = None
    shadow: bool = False
    table: dict | None = None
    # Containers and fragments: top of the label inside the box.
    label_y: float | None = None

    @classmethod
    def at(cls, key, kind, box, **kwargs):
        """A node in the (x, y, w, h) box."""
        x, y, w, h = box
        return cls(key=key, kind=kind, x=x, y=y, w=w, h=h, **kwargs)


@dataclass
class Edge:
    src: str
    dst: str
    points: list
    head: bool = False
    tail: bool = False
    dashed: bool = False
    label: str = ""
    label_at: tuple | None = None  # centre
    size: float = source.EDGE_FONT
    classes: list = field(default_factory=list)
    stroke: str | None = None
    color: str | None = None
    # Arrows have no fill; the field keeps the model uniform for source.to_d2.
    fill: str | None = None
    # Author looks, None for the default: D2's style.stroke-width, and the arrowhead shape at the source (head)
    # and target (tail) end: arrow, diamond or circle; None is a triangle.
    width: float | None = None
    head_shape: str | None = None
    tail_shape: str | None = None


@dataclass
class Diagram:
    nodes: dict
    edges: list
    bbox: tuple  # x0, y0, x1, y1
    sequence: str | None = None  # the sequence_diagram key ("" at the top level)
    actors: set = field(default_factory=set)
    lifelines: list = field(default_factory=list)  # (actor key, points)
    spans: list = field(default_factory=list)  # Node
    frags: list = field(default_factory=list)  # Node
    font: str | None = None  # the deck font its text is measured in

    @property
    def containers(self):
        return {parent(k) for k in self.nodes} - {""} - self.actors

    def leaves(self):
        containers = self.containers
        return [
            n for k, n in self.nodes.items() if k not in containers and n.kind != "text"
        ]


# ---------- the d2 CLI ----------


def find_d2():
    """LE_CHAT_D2, unpacked from LE_CHAT_BIN_ARCHIVE the first time a diagram needs it, else d2 on PATH."""
    target = os.environ.get("LE_CHAT_D2", "")
    archive = os.environ.get("LE_CHAT_BIN_ARCHIVE", "")
    if target and not os.path.isfile(target) and os.path.isfile(archive):
        _unpack(archive, os.path.dirname(target))
    if target and os.path.isfile(target):
        return target
    found = shutil.which("d2")
    if found:
        return found
    raise D2Error(
        "The d2 binary was not found: source activate.sh in the same command as the Python run"
    )


def _unpack(archive, directory):
    """Publish a complete extraction so concurrent runs never start a partly written binary."""
    os.makedirs(os.path.dirname(directory), exist_ok=True)
    staging = tempfile.mkdtemp(
        prefix=os.path.basename(directory) + ".", dir=os.path.dirname(directory)
    )
    try:
        with zipfile.ZipFile(archive) as z:
            z.extractall(staging)
        for name in os.listdir(staging):
            os.chmod(os.path.join(staging, name), 0o755)
        try:
            os.rename(staging, directory)
        except OSError:
            if not os.path.isdir(directory):  # another run published first otherwise
                raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def config(src="", seed=None, pinned=False):
    """Role classes and text sizes, which go before the author's source so the author's own classes and
    `font-size` win, and the theme sentinels, which go after it."""
    overrides = "; ".join(f'{k}: "{SENTINEL}{i:02x}"' for i, k in enumerate(THEME_KEYS))
    seeds = f"; data: {{ tala-seeds: [{seed}] }}" if seed is not None else ""
    vars_ = f"vars: {{ d2-config: {{ layout-engine: tala{seeds}; theme-overrides: {{ {overrides} }} }} }}\n"
    return (source.PINNED_CLASSES if pinned else source.CLASSES) + source.sizes(
        src
    ), "\n" + vars_


def render(src, seed=None, pinned=False, engine="tala"):
    """D2's SVG for `src`; line numbers in D2's errors are the author's."""
    before, after = config(src, seed, pinned)
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "in.d2").write_text(before + src + after, encoding="utf-8")
        try:
            res = subprocess.run(
                [find_d2(), "--layout", engine, "--pad", "0", "in.d2", "out.svg"],
                cwd=tmp,
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
        except subprocess.TimeoutExpired:
            raise D2Error(
                "layout took over 60 s: remove boxes or arrows, or split it into two diagrams"
            ) from None
        if res.returncode != 0:
            message = re.sub(r"\x1b\[[0-9;]*m", "", res.stderr).strip()
            shift = before.count("\n")
            message = re.sub(
                r"\S*in\.d2:(\d+):(\d+):",
                lambda m: f"line {int(m.group(1)) - shift}:{m.group(2)}:",
                message,
            )
            raise D2Error(
                message.replace("err: failed to compile in.d2: ", "") or "d2 failed"
            )
        out = Path(tmp) / "out.svg"
        if not out.is_file():  # D2 writes one SVG per board into an out/ folder instead
            raise D2Error(
                "`layers`, `scenarios` and `steps` are D2 keywords that start separate boards and cannot name a "
                "shape: rename the key (for example `steps_side`) and set its text with `label: Steps`"
            )
        return out.read_text(encoding="utf-8")


# ---------- SVG -> model ----------


def colour(value, clear=False):
    """An author colour as #rrggbb, or None for a theme sentinel, transparency or anything unreadable. With
    `clear`, transparency is "transparent": a fill or line the author removed."""
    value = (value or "").strip().lower()
    if clear and value == "transparent":
        return value
    if value.startswith(SENTINEL):
        return None
    try:
        return "#%02x%02x%02x" % ImageColor.getrgb(value)[:3]
    except ValueError:
        return None


def path_points(d):
    """Corner points of an absolute SVG path. TALA rounds orthogonal corners with `S`, whose second control
    point is the corner itself; curves (C, Q) are flattened."""
    toks = re.findall(r"[MLHVCSQZmlhvcsqz]|-?\d*\.?\d+(?:e-?\d+)?", d)
    pts, cur, cmd, i = [], (0.0, 0.0), None, 0
    while i < len(toks):
        if re.match(r"[A-Za-z]", toks[i]):
            cmd, i = toks[i], i + 1
            if cmd in "Zz":
                pts.append(pts[0])
                continue
        n = [
            float(t)
            for t in toks[
                i : i
                + {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4}.get(cmd, 0)
            ]
        ]
        if cmd in "ML":
            cur = (n[0], n[1])
            pts.append(cur)
        elif cmd == "H":
            cur = (n[0], cur[1])
            pts.append(cur)
        elif cmd == "V":
            cur = (cur[0], n[0])
            pts.append(cur)
        elif cmd == "S":
            pts += [(n[0], n[1]), (n[2], n[3])]
            cur = (n[2], n[3])
        elif cmd in "CQ":
            ctrl = [(n[j], n[j + 1]) for j in range(0, len(n), 2)]
            if cmd == "Q":
                q, end = ctrl
                ctrl = [
                    (
                        cur[0] + 2 / 3 * (q[0] - cur[0]),
                        cur[1] + 2 / 3 * (q[1] - cur[1]),
                    ),
                    (
                        end[0] + 2 / 3 * (q[0] - end[0]),
                        end[1] + 2 / 3 * (q[1] - end[1]),
                    ),
                    end,
                ]
            pts += _bezier(cur, *ctrl)
            cur = ctrl[-1]
        else:
            raise D2Error(f"unsupported SVG path command {cmd}")
        i += len(n)
        cmd = "L" if cmd == "M" else cmd
    return _simplify(pts)


def _bezier(p0, p1, p2, p3, steps=8):
    out = []
    for s in range(1, steps + 1):
        t = s / steps
        u = 1 - t
        out.append(
            tuple(
                u**3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t**3 * d
                for a, b, c, d in zip(p0, p1, p2, p3)
            )
        )
    return out


def _simplify(pts):
    """Drop repeated points and points in the middle of a straight run."""
    out = []
    for p in pts:
        if out and math.dist(out[-1], p) < 0.01:
            continue
        if len(out) >= 2:
            (ax, ay), (bx, by) = out[-2], out[-1]
            if abs((bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)) < 0.01 * max(
                1, math.dist((ax, ay), p)
            ):
                out[-1] = p
                continue
        out.append(p)
    return out


def _font(t):
    return float(
        re.search(r"font-size:(\d+(?:\.\d+)?)px", t.get("style") or "").group(1)
    )


def _text(g):
    t = g.find(f"{NS}text")
    if t is None:
        return "", None, BASE_FONT
    spans = t.findall(f"{NS}tspan")
    return (
        ("\n".join(s.text or "" for s in spans) if spans else (t.text or "")),
        t,
        _font(t),
    )


def _shape_g(g):
    return next(
        (
            c
            for c in g.findall(f"{NS}g")
            if (c.get("class") or "").split(" ")[0] == "shape"
        ),
        None,
    )


def _bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def _classify(shape_g):
    """Kind, box and the element carrying fill and stroke."""
    rect = shape_g.find(f"{NS}rect")
    if rect is not None:
        return "rect", _box(rect), rect
    ell = shape_g.find(f"{NS}ellipse")
    if ell is not None:
        cx, cy, rx, ry = (float(ell.get(a)) for a in ("cx", "cy", "rx", "ry"))
        return "oval", (cx - rx, cy - ry, 2 * rx, 2 * ry), ell
    paths = shape_g.findall(f"{NS}path")
    main = max(paths, key=lambda p: len(p.get("d")))
    pts = path_points(main.get("d"))
    x, y, w, h = _bbox(pts)
    # A page's folded corner is a diagonal; a cylinder's rim is a curve.
    if len(paths) >= 2:
        return (
            ("page" if any(" L " in p.get("d") for p in paths) else "cylinder"),
            (x, y, w, h),
            main,
        )
    ratio = (
        abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])))
        / 2
        / (w * h)
    )
    if ratio < 0.6:
        return "diamond", (x, y, w, h), main
    if ratio < 0.9 and abs(min(pts)[1] - (y + h / 2)) < h * 0.15:
        return "hexagon", (x, y, w, h), main
    return ("parallelogram" if ratio < 0.9 else "page"), (x, y, w, h), main


def _box(rect):
    return tuple(float(rect.get(a)) for a in ("x", "y", "width", "height"))


def _label_y(t, size):
    return float(t.get("y")) - size if t is not None else None


def _table(key, classes, shape_g):
    """sql_table: box, header height, title, rows of [name, type(, constraint)] and column widths."""
    rects = shape_g.findall(f"{NS}rect")
    x, y, w, h = _box(rects[0])
    header_h = float(
        next(r for r in rects if "class_header" in (r.get("class") or "")).get("height")
    )
    texts = shape_g.findall(f"{NS}text")
    size = _font(texts[-1]) * TABLE_TEXT
    rows_by_y = {}
    for t in texts[1:]:
        rows_by_y.setdefault(round(float(t.get("y"))), []).append(t)
    rows = [
        [t.text or "" for t in sorted(r, key=lambda t: float(t.get("x")))]
        for _, r in sorted(rows_by_y.items())
    ]
    rows = [r + [""] * (3 - len(r)) for r in rows]
    types = [
        float(t.get("x"))
        for r in rows_by_y.values()
        for t in sorted(r, key=lambda t: float(t.get("x")))[1:2]
    ]
    type_x = min(types) - x - 8 if types else w / 2
    title = _text(shape_g)[0].replace("\n", " · ")
    if any(r[2] for r in rows):
        last = max(len(r[2]) for r in rows) * size * 0.6 + 24
        cols = [type_x, w - type_x - last, last]
    else:
        rows, cols = [r[:2] for r in rows], [type_x, w - type_x]
    return Node.at(
        key,
        "table",
        (x, y, w, h),
        label=title,
        size=size,
        classes=classes,
        table={"rows": rows, "cols": cols, "header_h": header_h},
    )


def groups(inner):
    """(D2 id, D2 classes, <g>) for every keyed group of the inner <svg>, in drawing order."""
    out = []
    for g in inner.iter(f"{NS}g"):
        parts = (g.get("class") or "").split(" ")
        if not parts[0] or parts[0] in ("shape", "connection"):
            continue
        try:
            raw = base64.b64decode(parts[0], validate=True).decode()
        except ValueError:  # not base64: a group D2 adds for styling
            continue
        out.append((html.unescape(raw), parts[1:], g))
    return out


def parse(svg):
    """The diagram model of a d2 SVG. Keys are canonical D2 paths (source.quoted), whatever quoting d2 used."""
    inner = etree.fromstring(svg.encode()).find(f"{NS}svg")
    vx, vy, vw, vh = map(float, inner.get("viewBox").split())
    found = groups(inner)
    markers = {m.get("id"): m for m in inner.iter(f"{NS}marker")}
    actors = {
        source.quoted(m.group(1)) for k, _, _ in found if (m := LIFELINE.match(k))
    }
    sequences = {parent(a) for a in actors}
    d = Diagram(
        nodes={},
        edges=[],
        bbox=(vx, vy, vx + vw, vy + vh),
        sequence=next(iter(sequences), None),
        actors=actors,
    )
    for raw, classes, g in found:
        classes = [c for c in classes if c in source.ROLES]
        if m := LIFELINE.match(raw):
            path = g.find(f".//{NS}path")
            d.lifelines.append((source.quoted(m.group(1)), path_points(path.get("d"))))
            continue
        if m := EDGE_ID.match(raw):
            edge = _edge(m, g, classes, markers)
            if edge is not None:
                d.edges.append(edge)
            continue
        key = source.quoted(raw)
        shape_g = _shape_g(g)
        if key in sequences or shape_g is None:
            continue
        label, t, size = _text(g)
        rect = shape_g.find(f"{NS}rect")
        if any(
            "class_header" in (r.get("class") or "") for r in shape_g.iter(f"{NS}rect")
        ):
            d.nodes[key] = _table(key, classes, shape_g)
        elif parent(key) in actors and rect is not None and not label:
            d.spans.append(Node.at(key, "rect", _box(rect)))  # an activation bar
        elif parent(key) in sequences and "blend" in (shape_g.get("class") or ""):
            # A fragment: alt, loop, ...
            d.frags.append(
                Node.at(
                    key,
                    "rect",
                    _box(rect),
                    label=label,
                    size=size,
                    label_y=_label_y(t, size) if label else None,
                )
            )
        elif len(shape_g) == 0:
            d.nodes[key] = _text_node(key, classes, label, t, size)
        else:
            d.nodes[key] = _shape(key, classes, shape_g, label, t, size)
    for key in (d.containers | d.actors) & d.nodes.keys():
        d.nodes[key].bold = None  # D2 draws every container and actor label regular
    _fit_text(d)
    if d.actors:
        _lift_labels(d)
        _squeeze(d)
    return d


def _edge(m, g, classes, markers):
    path = g.find(f".//{NS}path")
    if path is None:
        return None
    scope, a, arrow, b, _ = m.groups()
    pre = f"{scope}." if scope else ""
    src, dst = source.quoted(pre + a), source.quoted(pre + b)
    pts = path_points(path.get("d"))
    head, tail = bool(path.get("marker-start")), bool(path.get("marker-end"))
    if tail:  # d2 stops paths short of the arrow tip
        pts[-1] = _extend(pts[-2], pts[-1], 3)
    if head:
        pts[0] = _extend(pts[1], pts[0], 3)
    head_shape, tail_shape = (
        _arrowhead(markers.get(re.sub(r"^url\(#(.*)\)$", r"\1", path.get(a) or "")))
        for a in ("marker-start", "marker-end")
    )
    if arrow == "<-":
        src, dst, pts, head, tail = dst, src, pts[::-1], tail, head
        head_shape, tail_shape = tail_shape, head_shape
    label, t, size = _text(g)
    label_at = (float(t.get("x")), float(t.get("y")) - size * 0.35) if label else None
    dashed = "stroke-dasharray" in (path.get("style") or "")
    return Edge(
        src=src,
        dst=dst,
        points=pts,
        head=head,
        tail=tail,
        dashed=dashed,
        label=label,
        label_at=label_at,
        size=size,
        classes=classes,
        stroke=colour(path.get("stroke"), clear=True),
        color=colour(t.get("fill")) if label else None,
        width=_stroke_width(path),
        head_shape=head_shape,
        tail_shape=tail_shape,
    )


def _stroke_width(el):
    """An author's stroke-width, None for D2's default 2."""
    m = re.search(r"stroke-width:\s*([\d.]+)", el.get("style") or "")
    return float(m.group(1)) if m and float(m.group(1)) != 2 else None


def _arrowhead(marker):
    """arrow, diamond or circle for an arrowhead D2 drew in `marker`; None for a triangle or a shape slides
    cannot draw."""
    if marker is None:
        return None
    if marker.find(f"{NS}circle") is not None:
        return "circle"
    poly = marker.find(f"{NS}polygon")
    if poly is None:
        return None
    pts = [tuple(map(float, p.split(","))) for p in poly.get("points").split()]
    if len(pts) != 4 or len({x for x, _ in pts}) != 3:  # a triangle, or a box
        return None
    xs, ys = [x for x, _ in pts], [y for _, y in pts]
    mid, tol = (min(ys) + max(ys)) / 2, (max(ys) - min(ys)) * 0.1
    # Both points on the midline are a diamond's ends; an arrow's are its tip and its notch.
    on_mid = sorted(x for x, y in pts if abs(y - mid) < tol)
    return "diamond" if on_mid == [min(xs), max(xs)] else "arrow"


def _text_node(key, classes, label, t, size):
    """`shape: text`. d2 draws only the <text>, with no width, so the box is estimated from the characters and
    narrowed later by _fit_text."""
    lines = label.split("\n")
    w, h = max(len(s) for s in lines) * size * TEXT_WIDTH, size * 1.25 * len(lines)
    x, y = float(t.get("x")) - w / 2, float(t.get("y")) - size
    return Node.at(
        key,
        "text",
        (x, y, w, h),
        label=label,
        size=size,
        classes=classes,
        color=colour(t.get("fill")),
    )


def _shape(key, classes, shape_g, label, t, size):
    kind, box, el = _classify(shape_g)
    if "lane" in classes:  # a lane is drawn as nothing but its children
        kind, label = "lane", ""
    opacity = re.search(r"opacity:\s*([\d.]+)", shape_g.getparent().get("style") or "")
    return Node.at(
        key,
        kind,
        box,
        label=label,
        size=size,
        classes=classes,
        fill=colour(el.get("fill"), clear=True),
        stroke=colour(el.get("stroke"), clear=True),
        color=colour(t.get("fill")) if t is not None else None,
        dashed="stroke-dasharray" in (el.get("style") or ""),
        label_y=_label_y(t, size),
        border=_stroke_width(el),
        radius=float(el.get("rx") or 0) if el.tag == f"{NS}rect" else 0,
        bold=False
        if t is not None and "text-bold" not in (t.get("class") or "")
        else None,
        opacity=float(opacity.group(1))
        if opacity and float(opacity.group(1)) < 1
        else None,
        shadow=bool(shape_g.get("filter")),
    )


def _fit_text(d):
    """Narrow each text box, around its centre, so it stops short of the boxes beside it."""
    for n in d.nodes.values():
        if n.kind != "text":
            continue
        cx = n.x + n.w / 2
        half = n.w / 2
        for o in d.nodes.values():
            if o is n or o.y >= n.y + n.h or n.y >= o.y + o.h:
                continue
            if o.x + o.w <= cx:
                half = min(half, cx - o.x - o.w)
            elif o.x >= cx:
                half = min(half, o.x - cx)
        n.x, n.w = cx - half, 2 * half


def _extend(a, b, by):
    dist = math.dist(a, b) or 1
    return (b[0] + (b[0] - a[0]) / dist * by, b[1] + (b[1] - a[1]) / dist * by)


def _lift_labels(d, gap=0.15):
    """D2 centres a message's label on its arrow; on a slide it sits just above, so the arrow stays visible."""
    for e in d.edges:
        if e.label_at and len({round(y, 1) for _, y in e.points}) == 1:
            lines = e.label.count("\n") + 1
            e.label_at = (
                e.label_at[0],
                e.points[0][1] - e.size * (gap + 0.625 * lines),
            )


def beside_lines(d, gap=0.15):
    """Arrow labels have no background, so a label TALA centred on its own straight segment moves just beside
    it, to the side that covers less of the boxes; the bounds grow to hold it."""
    boxes = [n for n in d.leaves() if n.kind != "lane" and "gap" not in n.classes]

    def covered(box):
        x, y, w, h = box
        return sum(
            max(min(x + w, n.x + n.w) - max(x, n.x), 0)
            * max(min(y + h, n.y + n.h) - max(y, n.y), 0)
            for n in boxes
        )

    for e in d.edges:
        if not e.label or not e.label_at:
            continue
        (cx, cy), pad = e.label_at, e.size * gap
        x, y, w, h = label_box(e.label, cx, cy, e.size, d.font)
        for a, b in _segments(e.points):
            if abs(a[0] - b[0]) < 0.5 and x < a[0] < x + w:
                if min(a[1], b[1]) < y + h and max(a[1], b[1]) > y:
                    spots = [(a[0] + w / 2 + pad, cy), (a[0] - w / 2 - pad, cy)]
                    break
            elif abs(a[1] - b[1]) < 0.5 and y < a[1] < y + h:
                if min(a[0], b[0]) < x + w and max(a[0], b[0]) > x:
                    spots = [(cx, a[1] - h / 2 - pad), (cx, a[1] + h / 2 + pad)]
                    break
        else:
            continue
        e.label_at = min(
            spots, key=lambda p: covered(label_box(e.label, *p, e.size, d.font))
        )
        x, y, w, h = label_box(e.label, *e.label_at, e.size, d.font)
        x0, y0, x1, y1 = d.bbox
        d.bbox = (min(x0, x), min(y0, y), max(x1, x + w), max(y1, y + h))


def make_room(d, clear=0.6):
    """TALA spaces boxes for labels measured in D2's font, narrower than the deck's, so an arrow label can fill
    the whole gap between two boxes. Along each axis, a gap too narrow for its label and `clear` times the
    label's font size on either side widens: everything past a free line through the gap moves out, and the
    label is centred in the wider gap. Boxes keep their size."""
    boxes = [n for n in d.leaves() if n.kind != "lane" and "gap" not in n.classes]

    def span(n, axis):
        return (n.x, n.x + n.w) if axis == 0 else (n.y, n.y + n.h)

    for e in d.edges:
        if not e.label or not e.label_at:
            continue
        for axis in (0, 1):
            box = label_box(e.label, *e.label_at, e.size, d.font)
            lo, hi = box[axis], box[axis] + box[axis + 2]
            across = (box[1 - axis], box[1 - axis] + box[3 - axis])
            centre = (lo + hi) / 2
            before, after = -math.inf, math.inf
            for n in boxes:
                a, b = span(n, 1 - axis)
                if b <= across[0] or a >= across[1]:
                    continue
                start, end = span(n, axis)
                if end <= centre:
                    before = max(before, end)
                elif start >= centre:
                    after = min(after, start)
                else:
                    break  # the label sits on a box: nothing to widen
            else:
                need = hi - lo + 2 * clear * e.size - (after - before)
                if math.isinf(before) or math.isinf(after) or need <= 0:
                    continue
                cut = _free_line([span(n, axis) for n in boxes], before, after, centre)
                if cut is None:
                    continue
                _shift(d, axis, cut, need)
                at = list(e.label_at)
                at[axis] = (before + after + need) / 2
                e.label_at = tuple(at)


def _free_line(spans, lo, hi, near):
    """The point between `lo` and `hi` nearest `near` that no span covers, or None."""
    free = [(lo, hi)]
    for a, b in spans:
        free = [
            part
            for x, y in free
            for part in ((x, min(y, a)), (max(x, b), y))
            if part[1] > part[0]
        ]
    if not free:
        return None
    # A part ends where a box starts: a line there would leave that box's start behind and stretch it.
    return min(
        (min(max(near, x), (x + y) / 2 if near >= y else y) for x, y in free),
        key=lambda v: abs(v - near),
    )


def _shift(d, axis, cut, by):
    """Move everything past `cut` along `axis` by `by` units; what spans the cut grows."""

    def f(v):
        return v + by if v > cut else v

    def moved(p):
        return (f(p[0]), p[1]) if axis == 0 else (p[0], f(p[1]))

    for n in d.nodes.values():
        if axis == 0:
            n.x, n.w = f(n.x), f(n.x + n.w) - f(n.x)
        else:
            n.y, n.h = f(n.y), f(n.y + n.h) - f(n.y)
            n.label_y = f(n.label_y) if n.label_y is not None else None
    for e in d.edges:
        e.points = [moved(p) for p in e.points]
        e.label_at = moved(e.label_at) if e.label_at else None
    x0, y0, x1, y1 = d.bbox
    d.bbox = (*moved((x0, y0)), *moved((x1, y1)))


def _squeeze(d, gap=8):
    """Sequence diagrams: D2 spaces messages about five text heights apart, which leaves tiny text on a slide.
    Every empty horizontal band shrinks to `gap`."""
    busy = [
        (min(p[1] for p in e.points) - 12, max(p[1] for p in e.points) + 12)
        for e in d.edges
    ]
    busy += [(n.y, n.y + n.h) for n in d.nodes.values()]
    busy += [
        (e.label_at[1] - e.size * 0.625 * lines, e.label_at[1] + e.size * 0.625 * lines)
        for e in d.edges
        if e.label_at and (lines := e.label.count("\n") + 1)
    ]
    busy += [
        (f.label_y, f.label_y + f.size * 1.7) for f in d.frags if f.label_y is not None
    ]
    merged = []
    for a, b in sorted(busy):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    knots, shift = [], 0.0  # (y in, y out), linear in between
    for i, (a, b) in enumerate(merged):
        if i:
            shift += max(0.0, a - merged[i - 1][1] - gap)
        knots += [(a, a - shift), (b, b - shift)]

    def fy(y):
        if not knots or y <= knots[0][0]:
            return y
        for (x0, y0), (x1, y1) in itertools.pairwise(knots):
            if y <= x1:
                return y0 + (y - x0) * (y1 - y0) / ((x1 - x0) or 1)
        # Lifelines run on past the last message.
        return knots[-1][1] + min(y - knots[-1][0], gap)

    for n in list(d.nodes.values()) + d.spans + d.frags:
        top, bottom = fy(n.y), fy(n.y + n.h)
        n.y, n.h = top, bottom - top
        n.label_y = fy(n.label_y) if n.label_y is not None else None
    for e in d.edges:
        e.points = [(x, fy(y)) for x, y in e.points]
        e.label_at = (e.label_at[0], fy(e.label_at[1])) if e.label_at else None
    d.lifelines = [(k, [(x, fy(y)) for x, y in pts]) for k, pts in d.lifelines]
    x0, y0, x1, y1 = d.bbox
    d.bbox = (x0, fy(y0), x1, fy(y1))


def stretch(d, k, width, height, most=1.5, gap=2.5):
    """Spread a diagram drawn at `k` EMU per unit that leaves part of the width x height area empty: along each
    axis the gaps between boxes grow, each to at most `gap` times, until the diagram is up to `most` times as
    long. Boxes and text keep their size. Not for sequence diagrams, whose rows are packed on purpose."""
    if d.sequence is not None:
        return
    for axis, room in ((0, width / k), (1, height / k)):
        lo, hi = d.bbox[axis], d.bbox[axis + 2]
        grow = min(most, room / max(hi - lo, 1)) - 1
        if grow > 0.02:
            _spread(d, axis, grow * (hi - lo), gap - 1)


def squeeze(d, room, most=0.6):
    """Bring a diagram that spills out of `room` (x0, y0, x1, y1, in layout units) back inside: along each axis
    the gaps between boxes shrink, each by at most `most` of its size, until it is no longer than the room, then
    it slides in. The reverse of `stretch`; boxes and text keep their size."""
    if d.sequence is not None:
        return
    for axis in (0, 1):
        lo, hi = room[axis], room[axis + 2]
        over = (d.bbox[axis + 2] - d.bbox[axis]) - (hi - lo)
        if over > 0:
            _spread(d, axis, -over, most)
        a, b = d.bbox[axis], d.bbox[axis + 2]
        by = lo - a if a < lo else min(0, hi - b)
        if by:
            _spread(d, axis, 0, 0, by)


def _spread(d, axis, extra, most, by=0.0):
    """Grow the empty bands along `axis` (0 for x, 1 for y) by `extra` units in all (shrink them when it is
    negative), each by at most `most` times its size, and move everything by `by`."""

    def span(n):
        return (n.x, n.x + n.w) if axis == 0 else (n.y, n.y + n.h)

    containers = d.containers
    busy = []
    for key, n in d.nodes.items():
        if key not in containers:
            busy.append(span(n))
            continue
        # A container's edges keep their distance to its children, heading included: a redraw with
        # keep_positions puts them back that far.
        kids = [span(c) for c in d.nodes.values() if parent(c.key) == key]
        if kids:
            start, end = span(n)
            busy += [(start, min(a for a, _ in kids)), (max(b for _, b in kids), end)]
    # Labels hold their place only when gaps shrink: a growing gap carries its labels along and never brings
    # one closer to a box, while a busy label splits its gap and leaves less of it to grow.
    for e in d.edges if extra < 0 else ():
        if e.label_at:
            box = label_box(e.label, *e.label_at, e.size, d.font)
            busy.append((box[axis], box[axis] + box[axis + 2]))
    merged = []
    for a, b in sorted(busy):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    gaps = sum(b[0] - a[1] for a, b in itertools.pairwise(merged))
    if not merged or (gaps <= 0 and not by):
        return
    rate = math.copysign(min(abs(extra) / gaps, most), extra) if gaps > 0 else 0.0
    knots, shift = [], by  # (v in, v out), linear in between
    for i, (a, b) in enumerate(merged):
        if i:
            shift += (a - merged[i - 1][1]) * rate
        knots += [(a, a + shift), (b, b + shift)]

    def f(v):
        if v <= knots[0][0]:
            return v + by
        for (x0, y0), (x1, y1) in itertools.pairwise(knots):
            if v <= x1:
                return y0 + (v - x0) * (y1 - y0) / ((x1 - x0) or 1)
        return v + shift

    def moved(p):
        return (f(p[0]), p[1]) if axis == 0 else (p[0], f(p[1]))

    for n in d.nodes.values():
        if axis == 0:
            n.x, n.w = f(n.x), f(n.x + n.w) - f(n.x)
        else:
            n.y, n.h = f(n.y), f(n.y + n.h) - f(n.y)
            n.label_y = f(n.label_y) if n.label_y is not None else None
    for e in d.edges:
        e.points = [moved(p) for p in e.points]
        e.label_at = moved(e.label_at) if e.label_at else None
    x0, y0, x1, y1 = d.bbox
    d.bbox = (*moved((x0, y0)), *moved((x1, y1)))


# ---------- seed pick ----------


def fit(d, width, height):
    """EMU per layout unit when the diagram is fitted into width x height, capped so text stays <= MAX_PT."""
    x0, y0, x1, y1 = d.bbox
    return min(
        width / max(x1 - x0, 1), height / max(y1 - y0, 1), MAX_PT / BASE_FONT * 12700
    )


def _segments(pts):
    return list(itertools.pairwise(pts))


def _cross(p, q, r, s):
    def orient(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    return (
        orient(p, q, r) * orient(p, q, s) < 0 and orient(r, s, p) * orient(r, s, q) < 0
    )


def _owns(node_key, end):
    """True when an arrow end is the node, inside it, or a table row of it."""
    return (
        end == node_key
        or end.startswith(node_key + ".")
        or node_key.startswith(end + ".")
    )


def label_box(text, cx, cy, size, font=None):
    """(x, y, w, h) of an arrow label's text box centred on (cx, cy), as it is drawn."""
    lines = text.split("\n")
    w, h = (
        measure.widest(lines, size, font, bold=False) + size * 0.4,
        size * measure.LINE * len(lines),
    )
    return cx - w / 2, cy - h / 2, w, h


def through_boxes(d):
    """(edge, node) pairs where an arrow passes through a box it does not connect."""
    return [(e, n) for e in d.edges for n in crossed_boxes(d, e.src, e.dst, e.points)]


def crossed_boxes(d, src, dst, points):
    """The boxes a path from `src` to `dst` passes through, other than its own ends."""
    out = []
    for n in d.leaves():
        if _owns(n.key, src) or _owns(n.key, dst) or "gap" in n.classes:
            continue
        x0, y0, x1, y1 = n.x + 2, n.y + 2, n.x + n.w - 2, n.y + n.h - 2
        hit = any(
            x0 < a[0] + (b[0] - a[0]) * t < x1 and y0 < a[1] + (b[1] - a[1]) * t < y1
            for a, b in _segments(points)
            for t in [i / 50 for i in range(51)]
        )
        if hit:
            out.append(n)
    return out


def covered_boxes(d, share=0.15):
    """(edge, node) pairs where an arrow's label hides more than `share` of its own area on a box, the
    arrow's own ends included."""
    out = []
    boxes = [n for n in d.leaves() if n.kind != "lane" and "gap" not in n.classes]
    for e in d.edges:
        if not e.label or not e.label_at:
            continue
        x, y, w, h = label_box(e.label, *e.label_at, e.size, d.font)
        for n in boxes:
            dx = min(x + w, n.x + n.w - 2) - max(x, n.x + 2)
            dy = min(y + h, n.y + n.h - 2) - max(y, n.y + 2)
            if dx > 0 and dy > 0 and dx * dy > share * w * h:
                out.append((e, n))
    return out


def metrics(d):
    bends = sum(max(len(e.points) - 2, 0) for e in d.edges)
    diagonals = sum(
        1
        for e in d.edges
        for a, b in _segments(e.points)
        if abs(a[0] - b[0]) > 0.5 and abs(a[1] - b[1]) > 0.5
    )
    crossings = 0
    for i, e in enumerate(d.edges):
        for f in d.edges[i + 1 :]:
            if {e.src, e.dst} & {f.src, f.dst}:
                continue
            crossings += sum(
                1
                for p, q in _segments(e.points)
                for r, s in _segments(f.points)
                if _cross(p, q, r, s)
            )
    pts = [p for e in d.edges for p in e.points] + [
        c for n in d.nodes.values() for c in ((n.x, n.y), (n.x + n.w, n.y + n.h))
    ]
    _, _, w, h = _bbox(pts) if pts else (0, 0, 0, 0)
    return {
        "bends": bends,
        "diagonals": diagonals,
        "crossings": crossings,
        "through": len(through_boxes(d)),
        "area": w * h,
        "penalty": 0.5 * bends + 3 * diagonals + crossings,
    }


def pick(candidates, width, height):
    """Slide-aware seed pick: drop layouts with diagonal arrows or arrows through boxes, keep those whose fitted
    text is within 5% of the largest, then take the lowest penalty and the smallest area."""
    scored = [(d, metrics(d), fit(d, width, height)) for d in candidates]
    clean = [
        s for s in scored if not s[1]["diagonals"] and not s[1]["through"]
    ] or scored
    best = max(s[2] for s in clean)
    return min(
        (s for s in clean if s[2] >= best * 0.95),
        key=lambda s: (s[1]["penalty"], s[1]["area"]),
    )[0]


def _seeds(src, width, height, pinned):
    """The best layout among the seeds that succeed; the first seed's error when none does."""
    find_d2()  # unpack d2 here, once, rather than in every seed's thread
    with ThreadPoolExecutor(len(SEEDS)) as pool:
        results = list(pool.map(lambda s: _seed(src, s, pinned), SEEDS))
    done = [r for r in results if not isinstance(r, D2Error)]
    if not done:
        raise results[0]
    return pick(done, width, height)


def _seed(src, seed, pinned):
    """One seed's layout, or its D2Error so the other seeds can still be used."""
    try:
        return parse(render(src, seed, pinned))
    except D2Error as e:
        return e


def box_sizes(d, font, keys=None, even=1.6):
    """{key: (w, h)} for the boxes in `keys` (default every box with a label), measured for their labels in
    the deck font. Siblings of one kind share their widest width, and boxes of one kind their tallest height,
    when that is at most `even` times the smallest."""
    sizes = {}
    for n in d.leaves():
        if n.table or n.kind == "lane" or "gap" in n.classes or not n.label.strip():
            continue
        if keys is None or n.key in keys:
            sizes[n.key] = measure.box_size(n.kind, n.label, n.size, font, n.bold)

    def even_out(groups, i):
        for group in groups.values():
            values = [sizes[k][i] for k in group]
            if max(values) <= even * min(values):
                for k in group:
                    sizes[k] = (
                        (max(values), sizes[k][1])
                        if i == 0
                        else (sizes[k][0], max(values))
                    )

    by_parent, by_kind = {}, {}
    for k in sizes:
        by_parent.setdefault((parent(k), d.nodes[k].kind), []).append(k)
        by_kind.setdefault(d.nodes[k].kind, []).append(k)
    even_out(by_parent, 0)
    even_out(by_kind, 1)
    return sizes


def sized(src, font):
    """`src` with a width and height for every box measured for its label in the deck font; D2 sizes boxes
    for its own, narrower font, so labels overflow. Unchanged when the author set sizes, or when it does not
    lay out."""
    if source.has_sizes(src) or re.search(r"shape\s*:\s*sequence_diagram\b", src):
        return src
    try:
        d = parse(render(src, engine="dagre"))
    except D2Error:
        return src
    lines = []
    for k, (w, h) in box_sizes(d, font).items():
        n = d.nodes[k]
        if n.kind in ("oval", "rect") and abs(n.w - n.h) < 0.5:
            w = h = max(w, h)  # a circle or square, which D2 keeps equal-sided
        lines.append(
            f"{source.quoted(k)}.width: {round(w)}\n{source.quoted(k)}.height: {round(h)}"
        )
    return src + "\n" + "\n".join(lines) if lines else src


def layout(src, width, height, pinned=False, font=None):
    """Lay out author D2 for a width x height area (EMU), measuring text in the deck `font`. Grids are laid
    out once, then every box is pinned where the grid put it so TALA can route arrows around boxes; grid
    arrows are otherwise straight lines."""
    d = _layout(source.repair_classes(src), width, height, pinned, font)
    d.font = font
    if not d.actors:
        beside_lines(d)
        if not pinned and d.sequence is None:
            make_room(d)
    return d


def _layout(src, width, height, pinned, font):
    pinned = pinned or source.has_pins(src)
    if not pinned:
        src = sized(src, font)
    if source.skips_pinning(src):
        if re.search(r"shape\s*:\s*sequence_diagram\b", src):
            return parse(render(src, pinned=pinned))
        return _seeds(src, width, height, pinned)
    if pinned or not source.has_grid(src):
        return _seeds(src, width, height, pinned)
    first = parse(render(src))
    try:
        return _seeds(source.to_d2(first), width, height, True)
    except D2Error as e:  # keep the grid result rather than fail the slide
        print(
            f"pptx_diagrams: pin pass failed, keeping the grid layout: {str(e)[:200]}"
        )
        return first
