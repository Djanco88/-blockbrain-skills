"""Native top-level pptx shapes for a diagram model, and the model read back from them.

Every shape is named `dg:<id>:<part>`: `node:<key>`, `edge:<n>:<from>-><to>`, `label:<n>`, `actor:<key>`,
`life:<key>`, `span:<n>` and `frag:<n>`. A key is written as its names joined with dots, unquoted, with `%`,
`.`, `:`, `<`, `>`, `@` and line breaks percent-encoded in each name: `cloud."a.b"` is `cloud.a%2Eb`. Text the
author sized away from the default ends its name with `@<font-size>`, so the size and the scale read back exactly.
The shapes are the source of truth: nothing else is stored."""

import re
import statistics
from collections import Counter
from urllib.parse import unquote as unpercent

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

from .layout import MAX_PT, D2Error, Diagram, Edge, Node, label_box
from .measure import SUBTITLE
from .source import (
    BASE_FONT,
    EDGE_FONT,
    ROLES,
    TABLE_TEXT,
    parent,
    split_key,
    unquote,
    word,
)
from .theme import blend, color, contrast

KINDS = {
    "rect": MSO_SHAPE.RECTANGLE,
    "rounded": MSO_SHAPE.ROUNDED_RECTANGLE,
    "diamond": MSO_SHAPE.DIAMOND,
    "cylinder": MSO_SHAPE.CAN,
    "oval": MSO_SHAPE.OVAL,
    "hexagon": MSO_SHAPE.HEXAGON,
    "parallelogram": MSO_SHAPE.PARALLELOGRAM,
    "page": MSO_SHAPE.FOLDED_CORNER,
}
PRESETS = {
    "rect": "rect",
    "roundRect": "rect",
    "diamond": "diamond",
    "can": "cylinder",
    "ellipse": "oval",
    "hexagon": "hexagon",
    "parallelogram": "parallelogram",
    "foldedCorner": "page",
}
BOXY = ("rect",)
# D2 arrowhead shapes and the line ends that draw them; None is D2's triangle.
ENDS = {None: "triangle", "arrow": "stealth", "diamond": "diamond", "circle": "oval"}
# Points per unit of D2 stroke-width, so D2's default 2 draws a box's 1pt border and an arrow's 1.25pt line.
BORDER_PT, LINE_PT = 0.5, 0.625
CONTAINER_RADIUS = 8
NO_STYLE = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # "No Style, No Grid": cells carry their own fill and borders
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
CLEAR = "transparent"  # an author's No Fill or No Line, as D2 writes it
NAME = re.compile(
    r"^dg:([\w-]+):(node|bar|edge|label|actor|life|span|frag):(.*?)(?:@(\d+(?:\.\d+)?))?$"
)


def encode(key):
    return ".".join(
        re.sub(r"[%.:<>@\r\n\t]", lambda m: f"%{ord(m.group()):02X}", unquote(s))
        for s in split_key(key)
    )


def decode(text):
    """The canonical key (source.quoted) of an encoded key."""
    return ".".join(word(unpercent(s)) for s in text.split("."))


def rgb(value):
    return RGBColor.from_string(value.lstrip("#").upper())


# ---------- colours per role ----------


def style(theme, classes, kind="node"):
    s = dict(theme[kind])
    for c in classes:
        s.update(theme["roles"].get(c, {}))
    return s


def paint(theme, classes, boxy, fill=None, stroke=None, color=None):
    """Fill, line, text and accent-bar colours of a box. Accented boxes get a bar across the top; other shapes
    get a tinted fill and an accent outline. Author colours override the role."""
    s = style(theme, classes)
    if s.get("plain"):
        return {"fill": None, "line": None, "text": color or s["text"], "accent": None}
    out = {
        "fill": s["fill"],
        "line": s["line"],
        "text": s["text"],
        "accent": s.get("accent"),
    }
    if out["accent"] and not boxy:
        if out["fill"] == theme["node"]["fill"]:
            out["fill"], out["line"] = (
                blend(out["accent"], out["fill"], 0.14),
                out["accent"],
            )
        out["accent"] = None
    if fill:
        out["fill"], out["accent"] = fill, None
    if stroke:
        out["line"] = stroke
    if color:
        out["text"] = color
    return out


def container_paint(theme, node):
    text, bg = theme["node"]["text"], theme["node"]["fill"]
    return {
        "fill": node.fill or blend(text, bg, 0.04),
        "line": node.stroke or blend(text, bg, 0.3),
        "text": node.color or text,
    }


def header_colour(theme, classes):
    s, text, bg = style(theme, classes), theme["node"]["text"], theme["node"]["fill"]
    if "muted" in classes:
        return s["line"]
    if "emphasis" in classes:
        return text
    return s.get("accent") or blend(text, bg, 0.12)


def edge_paint(theme, classes, dashed=False, stroke=None, color=None):
    s = style(theme, classes, "edge")
    return {
        "line": stroke or s.get("edge", s["line"]),
        "text": color or s["label"],
        "dashed": dashed,
    }


# ---------- drawing ----------


class Canvas:
    """Layout units (y down) to EMU: x -> ox + x * k."""

    def __init__(self, slide, theme, diagram_id, k, ox, oy):
        self.slide, self.theme, self.prefix = slide, theme, f"dg:{diagram_id}:"
        self.k, self.ox, self.oy = k, ox, oy
        self.shapes = []

    def X(self, x):
        return Emu(round(self.ox + x * self.k))

    def Y(self, y):
        return Emu(round(self.oy + y * self.k))

    def L(self, v):
        return Emu(max(round(v * self.k), 0))

    def pt(self, v):
        return Pt(max(round(v * self.k / 12700 * 2) / 2, 1))

    def drawn(self, size):
        """Text size `size` as drawn: rounded to the half point, in layout units. Shapes sized from it match on
        a redraw, whose scale is read back from the rounded text."""
        return self.pt(size) / self.k

    def _named(self, shape, name):
        shape.name = self.prefix + name
        self.shapes.append(shape)
        return shape

    @staticmethod
    def sized(shape, size, default):
        """Mark text the author sized away from the default with its D2 font-size."""
        if size != default:
            shape.name += f"@{size:g}"

    def text(
        self,
        shape,
        value,
        size,
        color,
        *,
        bold=False,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
        subtitle=False,
    ):
        """With `subtitle`, the lines after the first are smaller and regular unless `bold` is False."""
        tf = shape.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.word_wrap = False
        tf.vertical_anchor = anchor
        for i, line in enumerate(value.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            r = p.add_run()
            r.text = line
            sub = subtitle and i > 0
            r.font.size, r.font.name, r.font.bold = (
                self.pt(size * SUBTITLE if sub else size),
                self.theme["font"],
                bold and not sub,
            )
            r.font.color.rgb = rgb(color)

    def box(self, name, kind, xywh, *, fill, line, dashed=False, border=None, radius=0):
        """A `kind` box; `border` is a D2 stroke-width, `radius` a corner radius in layout units."""
        x, y, w, h = xywh
        if kind == "rect" and radius:
            kind = "rounded"
        shape = self.slide.shapes.add_shape(
            KINDS[kind], self.X(x), self.Y(y), self.L(w), self.L(h)
        )
        shape.shadow.inherit = False
        if kind == "rounded":
            shape.adjustments[0] = min(0.5, radius / max(min(w, h), 1))
        if fill and fill != CLEAR:
            shape.fill.solid()
            shape.fill.fore_color.rgb = rgb(fill)
        else:
            shape.fill.background()
        if line and line != CLEAR:
            shape.line.color.rgb = rgb(line)
            shape.line.width = Pt(BORDER_PT * (border or 2))
            if border == 0:
                # Hidden rather than removed, so the role still reads back from the line colour; the zero width
                # tells it from a border made clear by `opacity: 0`.
                ln = shape._element.spPr.find(qn("a:ln"))
                ln.set("w", "0")
                clr = ln.find(f"{qn('a:solidFill')}/{qn('a:srgbClr')}")
                etree.SubElement(clr, qn("a:alpha"), val="0")
        else:
            shape.line.fill.background()
        if dashed:
            shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        return self._named(shape, name)

    def label(self, name, value, cx, cy, size, color, fill=None):
        x, y, w, h = label_box(value, cx, cy, self.drawn(size), self.theme["font"])
        shape = self.slide.shapes.add_textbox(
            self.X(x), self.Y(y), self.L(w), self.L(h)
        )
        if fill:
            shape.fill.solid()
            shape.fill.fore_color.rgb = rgb(fill)
        self.text(shape, value, size, color)
        return self._named(shape, name)

    def polyline(
        self,
        name,
        pts,
        color,
        *,
        dashed=False,
        head=False,
        tail=False,
        width=1.25,
        head_shape=None,
        tail_shape=None,
    ):
        ff = self.slide.shapes.build_freeform(
            self.X(pts[0][0]), self.Y(pts[0][1]), scale=1.0
        )
        ff.add_line_segments([(self.X(x), self.Y(y)) for x, y in pts[1:]], close=False)
        shape = ff.convert_to_shape()
        shape.fill.background()
        shape.shadow.inherit = False
        if color == CLEAR or not width:
            shape.line.fill.background()
        else:
            shape.line.color.rgb = rgb(color)
        shape.line.width = Pt(width)
        if dashed:
            shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        ln = shape.line._get_or_add_ln()
        if head:
            etree.SubElement(
                ln, qn("a:headEnd"), type=ENDS[head_shape], w="med", len="med"
            )
        if tail:
            etree.SubElement(
                ln, qn("a:tailEnd"), type=ENDS[tail_shape], w="med", len="med"
            )
        return self._named(shape, name)

    # ---------- diagram parts ----------

    def node(self, n, name):
        boxy = n.kind in BOXY
        p = paint(self.theme, n.classes, boxy, n.fill, n.stroke, n.color)
        shape = self.box(
            name,
            n.kind,
            (n.x, n.y, n.w, n.h),
            fill=p["fill"],
            line=p["line"],
            dashed=n.dashed,
            border=n.border,
            radius=n.radius,
        )
        shape.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        if n.label:
            self.text(
                shape,
                n.label,
                n.size,
                p["text"],
                bold=n.bold is not False,
                align=PP_ALIGN.LEFT if boxy else PP_ALIGN.CENTER,
                subtitle=True,
            )
            self.sized(shape, n.size, BASE_FONT)
        if boxy:
            # No right inset: the label is left-aligned and unwrapped, so PowerPoint draws it the same, while
            # viewers that wrap anyway (Google Slides) or set it in a wider font get room for the last letters.
            shape.text_frame.margin_left = self.L(n.size * 0.6)
            shape.text_frame.margin_right = 0
        bar = self.accent_bar(n, name, p["accent"])
        for el in (shape, bar):
            if el is not None:
                looks(el, n.opacity, n.shadow and el is shape)
        return shape

    def accent_bar(self, n, name, accent):
        """A bar of `accent` across the top of node `n`, drawn right above it. A shape of its own rather than a
        hard-stop gradient on the node, which Google Slides and Keynote draw as a fade over the whole box."""
        if not accent:
            return None
        h = min(self.drawn(n.size) * 0.25, n.h * 0.3)
        return self.box(
            "bar:" + name.split(":", 1)[1],
            "rect",
            (n.x, n.y, n.w, h),
            fill=accent,
            line=None,
        )

    def container(self, n):
        p = container_paint(self.theme, n)
        shape = self.box(
            f"node:{encode(n.key)}",
            "rect",
            (n.x, n.y, n.w, n.h),
            fill=p["fill"],
            line=p["line"],
            dashed=n.dashed,
            border=n.border,
            radius=n.radius or CONTAINER_RADIUS,
        )
        if n.label:
            self.text(
                shape,
                n.label,
                n.size,
                p["text"],
                bold=n.bold is not False,
                anchor=MSO_ANCHOR.TOP,
                subtitle=True,
            )
            self.sized(shape, n.size, BASE_FONT)
            shape.text_frame.margin_top = self.L(max((n.label_y or n.y) - n.y, 0))
        looks(shape, n.opacity, n.shadow)
        return shape

    def text_node(self, n):
        text, bg = self.theme["node"]["text"], self.theme["node"]["fill"]
        shape = self.slide.shapes.add_textbox(
            self.X(n.x), self.Y(n.y), self.L(n.w), self.L(n.h)
        )
        self.text(shape, n.label, n.size, n.color or blend(text, bg, 0.75))
        self._named(shape, f"node:{encode(n.key)}")
        self.sized(shape, n.size, BASE_FONT)
        return shape

    def table(self, n):
        rows, cols, header_h = n.table["rows"], n.table["cols"], n.table["header_h"]
        frame = self.slide.shapes.add_table(
            len(rows) + 1, len(cols), self.X(n.x), self.Y(n.y), self.L(n.w), self.L(n.h)
        )
        self._named(frame, f"node:{encode(n.key)}")
        self.sized(frame, round(n.size / TABLE_TEXT, 2), BASE_FONT)
        tbl = frame.table
        tbl_pr = tbl._tbl.tblPr
        tbl_pr.set("firstRow", "0")
        tbl_pr.set("bandRow", "0")
        style_id = tbl_pr.find(qn("a:tableStyleId"))
        if style_id is None:
            style_id = etree.SubElement(tbl_pr, qn("a:tableStyleId"))
        style_id.text = NO_STYLE
        for i, width in enumerate(cols):
            tbl.columns[i].width = self.L(width)
        tbl.rows[0].height = self.L(header_h)
        for r in range(1, len(rows) + 1):
            tbl.rows[r].height = self.L((n.h - header_h) / max(len(rows), 1))
        if len(cols) > 1:
            tbl.cell(0, 0).merge(tbl.cell(0, len(cols) - 1))
        text, bg = self.theme["node"]["text"], self.theme["node"]["fill"]
        s = style(self.theme, n.classes)
        header = header_colour(self.theme, n.classes)
        strong = contrast(header, bg) >= 3
        for r in range(len(rows) + 1):
            for c in range(len(cols)):
                cell = tbl.cell(r, c)
                cell.margin_left = cell.margin_right = self.L(8)
                cell.margin_top = cell.margin_bottom = 0
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                style_cell(
                    cell,
                    header if r == 0 else s["fill"],
                    header if r == 0 and strong else s["line"],
                )
        self.cell(
            tbl.cell(0, 0), n.label, n.size * 1.1, bg if strong else text, bold=True
        )
        for r, row in enumerate(rows, 1):
            for c, value in enumerate(row):
                if c == 0:
                    color, bold = s["text"], False
                elif c == 2:  # sql_table constraint: PK, FK, UNQ
                    color, bold = header if strong else text, True
                else:
                    color, bold = blend(s["text"], s["fill"], 0.4), False
                last = c == len(row) - 1 and c > 0 and (c == 2 or row[0][:1] in "+-#~")
                self.cell(
                    tbl.cell(r, c),
                    value,
                    n.size,
                    color,
                    bold=bold,
                    align=PP_ALIGN.RIGHT if last else PP_ALIGN.LEFT,
                )
        return frame

    def cell(self, cell, value, size, color, bold=False, align=PP_ALIGN.LEFT):
        tf = cell.text_frame
        tf.word_wrap = False
        # Diapo reads a cell's anchor from bodyPr, PowerPoint from tcPr.
        tf._txBody.bodyPr.set("anchor", "ctr")
        tf.text = ""
        for i, line in enumerate(value.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            r = p.add_run()
            r.text = line
            r.font.size, r.font.name, r.font.bold = (
                self.pt(size),
                self.theme["font"],
                bold,
            )
            r.font.color.rgb = rgb(color)

    def edge(self, n, e):
        p = edge_paint(self.theme, e.classes, e.dashed, e.stroke, e.color)
        self.polyline(
            f"edge:{n}:{encode(e.src)}->{encode(e.dst)}",
            e.points,
            p["line"],
            dashed=p["dashed"],
            head=e.head,
            tail=e.tail,
            width=LINE_PT * (2 if e.width is None else e.width),
            head_shape=e.head_shape if e.head_shape in ENDS else None,
            tail_shape=e.tail_shape if e.tail_shape in ENDS else None,
        )

    def edge_label(self, n, e):
        """An arrow label has no background: layout puts it beside its arrow."""
        p = edge_paint(self.theme, e.classes, e.dashed, e.stroke, e.color)
        shape = self.label(
            f"label:{n}",
            e.label,
            e.label_at[0],
            e.label_at[1],
            e.size,
            p["text"],
        )
        self.sized(shape, e.size, EDGE_FONT)


def looks(shape, opacity, shadow):
    """`opacity` on every colour of the shape and its text, and a soft drop shadow."""
    if opacity is not None:
        for clr in shape._element.iter(qn("a:srgbClr")):
            if clr.find(qn("a:alpha")) is None:  # a hidden border stays hidden
                etree.SubElement(clr, qn("a:alpha"), val=str(round(opacity * 100000)))
    if shadow:
        effects = shape._element.spPr.find(qn("a:effectLst"))
        if effects is None:
            effects = etree.SubElement(shape._element.spPr, qn("a:effectLst"))
        shdw = etree.SubElement(
            effects,
            qn("a:outerShdw"),
            blurRad="76200",
            dist="25400",
            dir="5400000",
            algn="t",
            rotWithShape="0",
        )
        clr = etree.SubElement(shdw, qn("a:srgbClr"), val="000000")
        etree.SubElement(clr, qn("a:alpha"), val="25000")


def style_cell(cell, fill, line):
    """Cell fill and borders. tcPr children must come in schema order: lnL lnR lnT lnB, then the fill."""
    tc_pr = cell._tc.get_or_add_tcPr()
    for el in list(tc_pr):
        tc_pr.remove(el)
    for side in ("lnL", "lnR", "lnT", "lnB"):
        ln = etree.SubElement(tc_pr, f"{{{A}}}{side}", w="12700", cmpd="sng")
        etree.SubElement(
            etree.SubElement(ln, f"{{{A}}}solidFill"),
            f"{{{A}}}srgbClr",
            val=line.lstrip("#").upper(),
        )
    etree.SubElement(
        etree.SubElement(tc_pr, f"{{{A}}}solidFill"),
        f"{{{A}}}srgbClr",
        val=fill.lstrip("#").upper(),
    )


def draw(slide, d, theme, diagram_id, k, ox, oy):
    """Draw the diagram: containers, fragments, lifelines and activation bars under the boxes, arrows and their
    labels on top."""
    cv = Canvas(slide, theme, diagram_id, k, ox, oy)
    containers = d.containers
    for key in sorted(containers & d.nodes.keys(), key=lambda k: k.count(".")):
        if d.nodes[key].kind != "lane":
            cv.container(d.nodes[key])
    text, bg = theme["node"]["text"], theme["node"]["fill"]
    for i, f in enumerate(d.frags):
        shape = cv.box(
            f"frag:{i}",
            "rect",
            (f.x, f.y, f.w, f.h),
            fill=None,
            line=blend(text, bg, 0.45),
        )
        if f.label:
            cv.text(
                shape,
                f.label,
                f.size * 0.85,
                blend(text, bg, 0.7),
                bold=True,
                align=PP_ALIGN.LEFT,
                anchor=MSO_ANCHOR.TOP,
            )
            shape.text_frame.margin_left = cv.L(f.size * 0.4)
            shape.text_frame.margin_top = cv.L(max((f.label_y or f.y) - f.y, 0))
    for key, pts in d.lifelines:
        cv.polyline(
            f"life:{encode(key)}", pts, blend(text, bg, 0.5), dashed=True, width=1
        )
    for i, span in enumerate(d.spans):
        accent = style(
            theme,
            d.nodes[parent(span.key)].classes if parent(span.key) in d.nodes else [],
        ).get("accent")
        cv.box(
            f"span:{i}",
            "rect",
            (span.x, span.y, span.w, span.h),
            fill=blend(accent or text, bg, 0.2 if accent else 0.08),
            line=accent or theme["node"]["line"],
        )
    for key, n in d.nodes.items():
        if key in containers:
            continue
        if n.table:
            cv.table(n)
        elif n.kind == "text":
            cv.text_node(n)
        else:
            cv.node(n, f"{'actor' if key in d.actors else 'node'}:{encode(key)}")
    for i, e in enumerate(d.edges):
        cv.edge(i, e)
    for i, e in enumerate(d.edges):
        if e.label and e.label_at:
            cv.edge_label(i, e)
    return cv.shapes


# ---------- shapes -> model ----------


def check_ungrouped(slide, diagram_id):
    """Raise when a shape of the diagram sits inside a group: only top-level shapes are read and replaced."""
    prefix = f"dg:{diagram_id}:"
    for group in slide.shapes._spTree.iter(qn("p:grpSp")):
        if any(c.get("name", "").startswith(prefix) for c in group.iter(qn("p:cNvPr"))):
            raise D2Error(
                f"diagram {diagram_id!r} is inside a group, and pptx_diagrams only edits top-level shapes: ungroup it "
                f"first by moving each {prefix} shape out of the group onto the slide, mapping its position and size "
                "through the group's chOff/chExt into slide coordinates; then call read_diagram again"
            )


def diagram_shapes(slide, diagram_id):
    """(part, rest of the name, shape) for every shape of the diagram, in z-order."""
    out = []
    for shape in slide.shapes:
        m = NAME.match(shape.name)
        if m and m.group(1) == diagram_id:
            out.append((m.group(2), m.group(3), shape))
    return out


def _fills(shape, scheme):
    """(fill, accent bar, line, text) colours as drawn, theme colours resolved through `scheme`; CLEAR for No Fill
    or No Line, None when not set. The accent is that of a hard-stop gradient, as older decks drew the bar; `bars`
    gives the bar shapes' colours."""
    sp_pr = shape._element.spPr
    fill, accent = color(sp_pr.find(qn("a:solidFill")), scheme), None
    fill = CLEAR if sp_pr.find(qn("a:noFill")) is not None else fill
    grad = sp_pr.find(qn("a:gradFill"))
    if grad is not None:
        stops = [color(gs, scheme) for gs in grad.iter(qn("a:gs"))]
        accent, fill = stops[0], stops[-1]
        accent = None if accent == fill else accent
    ln = sp_pr.find(qn("a:ln"))
    line = color(ln.find(qn("a:solidFill")), scheme) if ln is not None else None
    line = CLEAR if ln is not None and ln.find(qn("a:noFill")) is not None else line
    dashed = (
        ln is not None
        and ln.find(qn("a:prstDash")) is not None
        and ln.find(qn("a:prstDash")).get("val") != "solid"
    )
    runs = (
        [r for p in shape.text_frame.paragraphs for r in p.runs]
        if shape.has_text_frame
        else []
    )
    text = (
        color(runs[0].font._rPr.find(qn("a:solidFill")), scheme)
        if runs and runs[0].font._rPr is not None
        else None
    )
    return {"fill": fill, "accent": accent, "line": line, "text": text}, dashed


def bars(found, scheme):
    """Accent colour of each node's bar shape, by encoded key."""
    return {
        rest: color(shape._element.spPr.find(qn("a:solidFill")), scheme)
        for part, rest, shape in found
        if part == "bar"
    }


def _with_bar(actual, bar):
    return {**actual, "accent": bar} if bar else actual


def drawn_palette(slide, diagram_id, theme, most=3):
    """(background, text, accents, font) the diagram's shapes show, or None when the slide has no such diagram:
    the background under accent bars (or behind arrow labels in older decks), else in boxes; the colour of
    solid arrows, else of box text; up to `most` accents of bars, table headers, tinted shapes and link arrows,
    most used first; the font of box text. `theme` (the deck's) fills in what no shape shows."""
    found = diagram_shapes(slide, diagram_id)
    if not found:
        return None
    scheme = theme["scheme"]
    accent_of = bars(found, scheme)
    behind, boxes, lines, texts, fonts, accents, links = (Counter() for _ in range(7))
    tinted = []
    for part, rest, shape in found:
        if shape.has_table:
            header, (fill, text) = _header(shape, scheme), _body(shape, scheme)
            accents[header] += 1
            fonts.update(
                r.font.name
                for row in shape.table.rows
                for c in row.cells
                for p in c.text_frame.paragraphs
                for r in p.runs
            )
            # Emphasis tables are filled with the text colour and written in the background.
            if fill == header:
                texts[fill] += 1
                behind[text] += 1
            else:
                boxes[fill] += 1
                texts[text] += 1
            continue
        actual, dashed = _fills(shape, scheme)
        actual = _with_bar(actual, accent_of.get(rest))
        if part == "label":
            if actual["fill"] not in (
                None,
                CLEAR,
            ):  # older decks filled arrow labels with the background
                behind[actual["fill"]] += 1
            continue
        if part == "edge":
            (links if dashed else lines)[actual["line"]] += 1
            continue
        if part not in ("node", "actor") or shape.shape_type == MSO_SHAPE_TYPE.TEXT_BOX:
            continue
        geom = shape._element.spPr.find(qn("a:prstGeom"))
        prst = geom.get("prst") if geom is not None else None
        if prst is None or _container(shape):
            continue  # containers draw no role colours
        fonts.update(r.font.name for p in shape.text_frame.paragraphs for r in p.runs)
        if actual["accent"]:
            accents[actual["accent"]] += 1
        # Emphasis boxes are filled with the text colour and written in the background.
        if actual["accent"] and actual["fill"] == actual["line"]:
            texts[actual["fill"]] += 1
            behind[actual["text"]] += 1
            continue
        texts[actual["text"]] += 1
        if actual["accent"]:
            behind[actual["fill"]] += 1
        elif prst in ("rect", "roundRect"):
            boxes[actual["fill"]] += 1
        else:
            tinted.append((actual["fill"], actual["line"]))
    p = theme["palette"]
    bg = _most(behind) or _most(boxes) or p["background"]
    text = _most(lines) or _most(texts) or p["text"]
    for fill, line in tinted:
        if line and line != CLEAR and fill == blend(line, bg, 0.14):
            accents[line] += 1
    # A single dashed arrow may be an author's colour rather than the link role.
    accents.update({c: n for c, n in links.items() if n > 1 or c in accents})
    # Faint colours (plain and muted table headers) are no accents: `roles` would drop them.
    accents = [
        c
        for c, _ in accents.most_common()
        if c and c not in (CLEAR, bg, text) and contrast(c, bg) >= 2.2
    ]
    return bg, text, accents[:most], _most(fonts) or theme["font"]


def explained(slide, diagram_id, theme):
    """How many boxes, tables, arrows and arrow labels of the diagram `theme` draws as they are: no author
    colours, and the accent bars and table headers of their roles."""
    d, _ = read(slide, diagram_id, theme)
    found = diagram_shapes(slide, diagram_id)
    accent_of = bars(found, theme["scheme"])
    drawn = {
        decode(rest): (_header(shape, theme["scheme"]), _body(shape, theme["scheme"]))
        if shape.has_table
        else accent_of.get(rest) or _fills(shape, theme["scheme"])[0]["accent"]
        for part, rest, shape in found
        if part in ("node", "actor")
    }
    score = sum((e.stroke is None) + (e.color is None) for e in d.edges)
    for key, n in d.nodes.items():
        if n.kind == "table":
            s = style(theme, n.classes)
            body = (s["fill"], s["text"]) if n.table["rows"] else (None, None)
            score += drawn.get(key) == (header_colour(theme, n.classes), body)
        elif n.fill is None and n.stroke is None and n.color is None:
            score += drawn.get(key) == paint(theme, n.classes, n.kind in BOXY)["accent"]
    return score


def _most(counts):
    return next((v for v, _ in counts.most_common() if v and v != CLEAR), None)


def _text(shape):
    return (
        "\n".join(p.text for p in shape.text_frame.paragraphs)
        if shape.has_text_frame
        else ""
    )


def _match(theme, actual, boxy, label):
    """The role whose colours match the shape best, and the author colours that differ from it. A clear box is a
    gap only when it shows the gap mark; any other clear box keeps its text."""
    best = None
    for role in (None, *ROLES):
        if role in ("lane", "link") or (role == "gap" and label != "⋮"):
            continue
        expected = paint(theme, [role] if role else [], boxy)
        # A role that draws no fill or line draws them CLEAR.
        expected["fill"], expected["line"] = (
            expected["fill"] or CLEAR,
            expected["line"] or CLEAR,
        )
        score = sum(
            expected[c] == actual[c] for c in ("fill", "accent", "line", "text")
        )
        if best is None or score > best[0]:
            best = (score, role, expected)
    _, role, expected = best
    if role == "gap":
        return ["gap"], {}
    extra = {"fill": actual["fill"] if actual["fill"] != expected["fill"] else None}
    extra["stroke"] = actual["line"] if actual["line"] != expected["line"] else None
    extra["color"] = actual["text"] if actual["text"] != expected["text"] else None
    return ([role] if role else []), extra


def _drawn_pt(shape):
    """The point size of a shape's first line, or None. A table's is the size its title was drawn from."""
    if getattr(shape, "has_table", False):
        runs = [
            r
            for r in shape.table.cell(0, 0).text_frame.paragraphs[0].runs
            if r.font.size
        ]
        return runs[0].font.size.pt / 1.1 / TABLE_TEXT if runs else None
    if not shape.has_text_frame:
        return None
    runs = [r for r in shape.text_frame.paragraphs[0].runs if r.font.size]
    return runs[0].font.size.pt if runs else None


def _authored(shape, part):
    """The D2 font-size the shape was drawn from: its `@<size>` mark, or the default."""
    mark = NAME.match(shape.name).group(4)
    return float(mark) if mark else EDGE_FONT if part == "label" else BASE_FONT


def _scale(shapes):
    """EMU per layout unit, from the text sizes as drawn against the D2 sizes they were drawn from."""
    ks = [
        _drawn_pt(shape) * 12700 / _authored(shape, part)
        for part, _, shape in shapes
        if part in ("node", "actor", "label") and _drawn_pt(shape)
    ]
    return statistics.median(ks) if ks else MAX_PT * 12700 / BASE_FONT


def _size(shape, k, part):
    """The D2 font-size of a shape's first line: the size it was drawn from unless the text was resized since,
    then the drawn size in whole units as authors write them."""
    authored, pt = _authored(shape, part), _drawn_pt(shape)
    drawn = authored * k / 12700
    # Half-point rounding, and a scale read from rounded text, put large text up to ~3% off.
    if pt is None or abs(pt - drawn) <= max(0.5, 0.03 * drawn):
        return int(authored) if authored == int(authored) else authored
    return min(max(round(pt * 12700 / k), 8), 100)  # D2's font-size range


def _points(shape):
    """Absolute EMU points of a freeform polyline."""
    path = shape._element.find(".//" + qn("a:path"))
    w, h = int(path.get("w") or 0), int(path.get("h") or 0)
    sx = shape.width / w if w else 1
    sy = shape.height / h if h else 1
    return [
        (shape.left + int(pt.get("x")) * sx, shape.top + int(pt.get("y")) * sy)
        for pt in path.iter(qn("a:pt"))
    ]


def read(slide, diagram_id, theme, left=0, top=0):
    """The diagram model of the `dg:<id>:` shapes, in layout units relative to (left, top), and the scale."""
    shapes = diagram_shapes(slide, diagram_id)
    if not shapes:
        return None, None
    k = _scale(shapes)

    def box(shape):
        return (
            (shape.left - left) / k,
            (shape.top - top) / k,
            shape.width / k,
            shape.height / k,
        )

    def pts(shape):
        return [((x - left) / k, (y - top) / k) for x, y in _points(shape)]

    d = Diagram(nodes={}, edges=[], bbox=(0, 0, 0, 0))
    edges, labels = {}, {}
    accent_of = bars(shapes, theme["scheme"])
    for part, rest, shape in shapes:
        if part == "bar":
            continue
        if part == "edge":
            n, ends = rest.split(":", 1)
            edges[int(n)] = _read_edge(ends, shape, pts(shape), theme)
        elif part == "label":
            x, y, w, h = box(shape)
            labels[int(rest)] = (
                _text(shape),
                (x + w / 2, y + h / 2),
                _fills(shape, theme["scheme"])[0]["text"],
                _size(shape, k, "label"),
            )
        elif part == "life":
            d.lifelines.append((decode(rest), pts(shape)))
        elif part == "span":
            d.spans.append(Node.at(f"span{rest}", "rect", box(shape)))
        elif part == "frag":
            key = f"group{int(rest) + 1}"
            d.frags.append(Node.at(key, "rect", box(shape), label=_text(shape)))
        elif shape.has_table:
            key = decode(rest)
            d.nodes[key] = _read_table(key, shape, box(shape), k, theme)
            d.nodes[key].size = _size(shape, k, part) * TABLE_TEXT
        else:
            key = decode(rest)
            d.nodes[key] = _read_node(
                key, shape, box(shape), theme, accent_of.get(rest)
            )
            d.nodes[key].size = _size(shape, k, part)
            if part == "actor":
                d.actors.add(key)
    for n in sorted(edges):
        e = edges[n]
        if n in labels:
            e.label, e.label_at, color, e.size = labels[n]
            e.color = color if color != edge_paint(theme, e.classes)["text"] else None
        d.edges.append(e)
    if d.actors:
        d.sequence = parent(next(iter(d.actors)))
    _add_lanes(d)
    if d.nodes:
        d.bbox = (
            min(n.x for n in d.nodes.values()),
            min(n.y for n in d.nodes.values()),
            max(n.x + n.w for n in d.nodes.values()),
            max(n.y + n.h for n in d.nodes.values()),
        )
    return d, k


def _arrowhead(end):
    return end is not None and end.get("type", "none") != "none"


def _end_shape(end):
    """The D2 arrowhead shape a line end draws; None for the default triangle."""
    drawn = end.get("type") if end is not None else None
    return next((k for k, v in ENDS.items() if v == drawn), None)


def _line_width(shape, per_unit):
    """The D2 stroke-width of a drawn line, 0 for a hidden one; None for D2's default 2. A transparent line keeps
    its width."""
    ln = shape._element.spPr.find(qn("a:ln"))
    if ln is None or ln.get("w") is None:
        return None
    width = round(int(ln.get("w")) / 12700 / per_unit, 2)
    return None if width == 2 else width


def _container(shape):
    """Containers are rounded boxes with their label at the top; leaves anchor their text in the middle."""
    geom = shape._element.spPr.find(qn("a:prstGeom"))
    body = shape._element.find(qn("p:txBody"))
    anchor = body.find(qn("a:bodyPr")).get("anchor") if body is not None else None
    return geom is not None and geom.get("prst") == "roundRect" and anchor != "ctr"


def _read_looks(node, shape):
    """The node's border, radius, weight, opacity and shadow, as `Canvas.node` and `Canvas.container` draw them."""
    el = shape._element
    node.border = _line_width(shape, BORDER_PT)
    if node.kind == "rect" or _container(shape):
        geom = el.spPr.find(qn("a:prstGeom"))
        if geom is not None and geom.get("prst") == "roundRect":
            # Whole units, as authors write them: the read-back scale is off by a hair.
            radius = round(shape.adjustments[0] * min(node.w, node.h))
            node.radius = (
                0 if _container(shape) and radius == CONTAINER_RADIUS else radius
            )
    runs = [r for p in shape.text_frame.paragraphs for r in p.runs]
    node.bold = False if runs and runs[0].font.bold is False else None
    # The fill's, else the text's: a hidden border's alpha is no opacity.
    alpha = next(
        (
            a
            for a in el.iterfind(f".//{qn('a:solidFill')}/*/{qn('a:alpha')}")
            if a.getparent().getparent().getparent().tag != qn("a:ln")
        ),
        None,
    )
    node.opacity = int(alpha.get("val")) / 100000 if alpha is not None else None
    node.shadow = (
        el.find(f"{qn('p:spPr')}/{qn('a:effectLst')}/{qn('a:outerShdw')}") is not None
    )


def _read_edge(ends, shape, points, theme):
    src, dst = (decode(e) for e in ends.split("->", 1))
    actual, dashed = _fills(shape, theme["scheme"])
    ln = shape._element.spPr.find(qn("a:ln"))
    link = edge_paint(theme, ["link"])
    classes = ["link"] if dashed and actual["line"] == link["line"] else []
    expected = edge_paint(theme, classes)
    # `style.stroke-width: 0` is No Line without a width; `style.stroke: transparent` keeps its width.
    hidden = actual["line"] == CLEAR and ln is not None and ln.get("w") is None
    return Edge(
        src=src,
        dst=dst,
        points=points,
        head=ln is not None and _arrowhead(ln.find(qn("a:headEnd"))),
        tail=ln is not None and _arrowhead(ln.find(qn("a:tailEnd"))),
        dashed=dashed,
        classes=classes,
        stroke=actual["line"]
        if actual["line"] != expected["line"] and not hidden
        else None,
        width=0 if hidden else _line_width(shape, LINE_PT),
        head_shape=_end_shape(ln.find(qn("a:headEnd")) if ln is not None else None),
        tail_shape=_end_shape(ln.find(qn("a:tailEnd")) if ln is not None else None),
    )


def _read_node(key, shape, box, theme, bar=None):
    actual, dashed = _fills(shape, theme["scheme"])
    actual = _with_bar(actual, bar)
    if shape.shape_type == MSO_SHAPE_TYPE.TEXT_BOX:  # `shape: text`
        text, bg = theme["node"]["text"], theme["node"]["fill"]
        color = actual["text"] if actual["text"] != blend(text, bg, 0.75) else None
        return Node.at(key, "text", box, label=_text(shape), color=color)
    geom = shape._element.spPr.find(qn("a:prstGeom"))
    prst = geom.get("prst") if geom is not None else "rect"
    kind = PRESETS.get(prst, "rect")
    node = Node.at(key, kind, box, label=_text(shape), dashed=dashed)
    _read_looks(node, shape)
    if _container(shape):
        # Containers: their role colours are not drawn.
        expected = container_paint(theme, node)
        node.fill = actual["fill"] if actual["fill"] != expected["fill"] else None
        node.stroke = actual["line"] if actual["line"] != expected["line"] else None
        node.color = (
            actual["text"]
            if actual["text"] and actual["text"] != expected["text"]
            else None
        )
        return node
    node.classes, extra = _match(theme, actual, node.kind in BOXY, node.label)
    node.fill, node.stroke, node.color = (
        extra.get("fill"),
        extra.get("stroke"),
        extra.get("color"),
    )
    return node


def _header(frame, scheme):
    return color(
        frame.table.cell(0, 0)._tc.get_or_add_tcPr().find(qn("a:solidFill")), scheme
    )


def _body(frame, scheme):
    """Fill and text colours of the first body cell; (None, None) for a table without rows."""
    tbl = frame.table
    if len(tbl.rows) < 2:
        return None, None
    cell = tbl.cell(1, 0)
    runs = [r for p in cell.text_frame.paragraphs for r in p.runs]
    text = (
        color(runs[0].font._rPr.find(qn("a:solidFill")), scheme)
        if runs and runs[0].font._rPr is not None
        else None
    )
    return color(cell._tc.get_or_add_tcPr().find(qn("a:solidFill")), scheme), text


def _read_table(key, frame, box, k, theme):
    tbl = frame.table
    header = _header(frame, theme["scheme"])
    role = next(
        (
            r
            for r in ("emphasis", "muted", "primary", "secondary")
            if header_colour(theme, [r]) == header
        ),
        None,
    )
    rows = [
        [tbl.cell(r, c).text for c in range(len(tbl.columns))]
        for r in range(1, len(tbl.rows))
    ]
    table = {
        "rows": rows,
        "cols": [c.width / k for c in tbl.columns],
        "header_h": tbl.rows[0].height / k,
    }
    return Node.at(
        key,
        "table",
        box,
        label=tbl.cell(0, 0).text,
        classes=[role] if role else [],
        table=table,
    )


def _add_lanes(d):
    """Lanes are not drawn: a container without a shape is a lane, and its box is the box around its
    children."""
    for key in list(d.nodes):
        while parent(key) and parent(key) not in d.nodes and parent(key) != d.sequence:
            key = parent(key)
            d.nodes[key] = Node(key=key, kind="lane", classes=["lane"])
    for key in sorted(
        (k for k, n in d.nodes.items() if n.kind == "lane"), key=lambda k: -k.count(".")
    ):
        kids = [n for k, n in d.nodes.items() if parent(k) == key]
        if not kids:
            continue
        x0, y0 = min(n.x for n in kids), min(n.y for n in kids)
        lane = d.nodes[key]
        lane.x, lane.y = x0, y0
        lane.w, lane.h = (
            max(n.x + n.w for n in kids) - x0,
            max(n.y + n.h for n in kids) - y0,
        )
