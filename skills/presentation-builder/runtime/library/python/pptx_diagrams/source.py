"""D2 text in and out: the role classes, class-shape repairs, key quoting, and D2 rebuilt from a diagram model."""

import re

ROLES = ("primary", "secondary", "emphasis", "muted", "gap", "lane", "link")
CLASSES = """classes: {
  primary: {}
  secondary: {}
  emphasis: {}
  muted: {}
  gap: { label: "⋮"; style: { fill: transparent; stroke: transparent } }
  lane: { grid-columns: 1; grid-gap: 40; style: { fill: transparent; stroke: transparent } }
  link: { style: { stroke-dash: 4 } }
}
"""
# Pinned boxes cannot sit in a grid, so the lane class drops its grid when positions are pinned.
PINNED_CLASSES = CLASSES.replace("grid-columns: 1; grid-gap: 40; ", "")
# One text size for every box and one for every arrow label, larger than D2's 16 so TALA spaces boxes for
# slide-sized text.
BASE_FONT = 32
EDGE_FONT = 26
# A table's rows are drawn at this share of their D2 font-size.
TABLE_TEXT = 0.8
ARROWS = (
    "(** -> **)[*]",
    "(** <-> **)[*]",
    "(** -- **)[*]",
)  # `a <- b` is an `->` to D2
PAD = 60  # TALA insets pinned children by this much inside their container
# D2 keywords that cannot name a shape.
RESERVED = {
    "label",
    "shape",
    "icon",
    "tooltip",
    "link",
    "near",
    "width",
    "height",
    "top",
    "left",
    "style",
    "class",
    "classes",
    "constraint",
    "direction",
    "vars",
    # Boards: D2 draws each as its own diagram.
    "layers",
    "scenarios",
    "steps",
}


def quote(text):
    return (
        '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    )


def split_key(key):
    """Split a D2 key path on dots outside quotes: `cloud."a.b"` -> [`cloud`, `"a.b"`]."""
    parts, start, quote_char, i = [], 0, None, 0
    while i < len(key):
        c = key[i]
        if quote_char:
            if c == "\\":
                i += 1
            elif c == quote_char:
                quote_char = None
        elif c in "\"'":
            quote_char = c
        elif c == ".":
            parts.append(key[start:i])
            start = i + 1
        i += 1
    return parts + [key[start:]]


def unquote(segment):
    if len(segment) >= 2 and segment[0] == segment[-1] and segment[0] in "\"'":
        return re.sub(
            r"\\(.)", lambda m: "\n" if m.group(1) == "n" else m.group(1), segment[1:-1]
        )
    return segment


def parent(key):
    parts = split_key(key)
    return ".".join(parts[:-1]) if len(parts) > 1 else ""


def name(key):
    return unquote(split_key(key)[-1])


def word(text):
    """A name as written in D2: bare when it is a plain word, quoted otherwise."""
    if re.fullmatch(r"[A-Za-z_]\w*", text) and text not in RESERVED:
        return text
    return quote(text)


def ident(segment):
    """A key segment, quoted or not, as written in D2."""
    return word(unquote(segment))


def quoted(key):
    """The canonical form of a key path, whatever quoting it was written with: plain words bare, every other
    segment double-quoted. Keys in the diagram model are in this form."""
    return ".".join(ident(p) for p in split_key(key))


def has_grid(src):
    return bool(
        re.search(
            r"^\s*grid-(columns|rows)\s*:|class\s*:\s*lane\b", _code(src), re.MULTILINE
        )
    )


def has_pins(src):
    return bool(
        re.search(r"(^|[\s{;.])(top|left)\s*:\s*-?\d", _code(src), re.MULTILINE)
    )


def has_sizes(src):
    return bool(
        re.search(r"(^|[\s{;.])(width|height)\s*:\s*\d", _code(src), re.MULTILINE)
    )


def skips_pinning(src):
    """D2 cannot pin tables or sequence diagrams, so these keep their first layout."""
    return bool(
        re.search(r"shape\s*:\s*(sql_table|class|sequence_diagram)\b", _code(src))
    )


FLIP = {"right": "down", "down": "right", "left": "up", "up": "left"}
DIRECTION = re.compile(r"\s*direction\s*:\s*(\w+)")


def flipped(src):
    """(`src` laid out the other way round, its new direction), or None when that cannot be done safely: grids,
    lanes, pins, sequence diagrams and directions set inside a block. Lines keep their numbers."""
    if (
        has_grid(src)
        or has_pins(src)
        or re.search(r"shape\s*:\s*sequence_diagram\b", src)
    ):
        return None
    lines, depth, found = src.split("\n"), 0, None
    for i, a, b, ch in _walk(lines):
        m = DIRECTION.match(lines[i][a:b])
        if m and (depth or m.group(1) not in FLIP):
            return None
        found = (i, a + m.start(1), a + m.end(1)) if m else found
        depth += {"{": 1, "}": -1}.get(ch, 0)
    if found is None:
        return src + "\ndirection: right", "right"
    i, a, b = found
    new = FLIP[lines[i][a:b]]
    lines[i] = lines[i][:a] + new + lines[i][b:]
    return "\n".join(lines), new


# Where a quote opens a D2 string in a key: at its start, right after a path's `.`, or after an arrow.
KEY_QUOTE = re.compile(r"(?:^\s*|\.|(?:<->|->|<-|--)\s*)$")
BLOCK = re.compile(r"(?:^|[:{;])\s*\|", re.MULTILINE)  # a `|md ... |` block string
MAX_BROKEN_LINES = 4


def join_broken_strings(src):
    """`src` with each double-quoted string that runs past a line break joined into one line, the break written
    as D2's `\\n`: D2 cannot continue a string on the next line, and a `\\n` in a Python string that is not raw
    reaches it as a line break. Blank lines after the joined line keep later line numbers the author's. A
    single-quoted string (D2 decodes no `\\n` there), a string a trailing backslash continues, one still open
    after MAX_BROKEN_LINES lines, and a source with a block string are left as D2 reads them."""
    if BLOCK.search(src):
        return src
    lines = src.split("\n")
    out, i = [], 0
    while i < len(lines):
        line, j = lines[i], i
        while (
            _string_state(line) == "open"
            and j + 1 < len(lines)
            and j - i < MAX_BROKEN_LINES
        ):
            j += 1
            line += "\\n" + lines[j]
        if j == i or _string_state(line) != "closed":
            out.append(lines[i])
            i += 1
            continue
        out += [line] + [""] * (j - i)
        i = j + 1
    return "\n".join(out)


def _string_state(line):
    """ "open" when `line` ends inside a double-quoted string, which D2 rejects; "other" when it ends inside a
    single-quoted string or one a trailing backslash continues; else "closed". As D2 reads it, a quote opens a
    string only where a key starts (KEY_QUOTE) or right after the `:` that starts a value; elsewhere
    (`Note ("draft`, `l'équipe`, `x -> "y` after a colon) it is text. `{`, `;` and `}` start a new key, except
    in a `${…}` substitution, and a `#` outside strings starts a comment."""
    start, value, i = 0, False, 0
    while i < len(line):
        ch = line[i]
        if ch == "#":
            return "closed"
        if (
            line.startswith("${", i) and "}" in line[i:]
        ):  # a substitution, whose braces open no block
            i = line.index("}", i) + 1
            continue
        if ch in "{};":
            start, value = i + 1, False
        elif ch == ":" and not value:
            start, value = i + 1, True
        elif ch in "\"'":
            before = line[start:i]
            if not (before.strip() == "" if value else KEY_QUOTE.search(before)):
                i += 1
                continue
            i += 1
            while i < len(line) and line[i] != ch:
                i += 2 if line[i] == "\\" else 1
            # A trailing backslash continues the string on the next line.
            if i > len(line):
                return "other"
            if i == len(line):
                return "open" if ch == '"' else "other"
        i += 1
    return "closed"


METHOD = re.compile(r'^(\s*"?[+\-#~]?"?\w+)\(([^)\n]*)\)', re.MULTILINE)
FIELD = re.compile(r"^(\s*[+\-#~]\w+)\s+([A-Za-z_][\w\[\]<>,. ]*?)\s*$", re.MULTILINE)
MEMBER = re.compile(r'^(\s*)("?[+\-#~]?\w+(?:\([^)\n]*\))?"?)\s*:(?=\s*\S)')


def repair_classes(src):
    """Class shapes are laid out as sql_tables: D2 gives a class a tall header and wide mono rows, which leaves
    4-5 pt text on a slide. D2 also splits a member at its first colon, so `+charge(amount: Money): Charge` would
    render as `charge(amount`; parameters become `amount Money`. Line count is unchanged so errors keep their
    line numbers."""
    if not re.search(r"shape\s*:\s*class\b", src):
        return src
    src = METHOD.sub(
        lambda m: f"{m.group(1)}({re.sub(r'\s*:\s*', ' ', m.group(2))})", src
    )
    src = FIELD.sub(r"\1: \2", src)  # `+retries int` would lose its type column
    # openers: index of the line that opened each enclosing block, the innermost last.
    out, depth, in_class, openers = [], 0, False, []
    for line in src.split("\n"):
        shape = re.search(r"shape\s*:\s*class\b", line)
        if shape and (depth > 0 or "{" in line):
            in_class = True
            line = re.sub(r"shape\s*:\s*class\b", "shape: sql_table", line)
            # An sql_table name is one line.
            if "{" in line[: shape.start()] or not openers:
                line = line.replace("\\n", " · ")
            else:
                out[openers[-1]] = out[openers[-1]].replace("\\n", " · ")
        elif in_class and (m := MEMBER.match(line)) and m.group(2) not in RESERVED:
            line = f'{m.group(1)}"{m.group(2).strip(chr(34))}":{line[m.end() :]}'
        for ch in re.findall(r"[{}]", line):
            if ch == "{":
                openers.append(len(out))
            elif openers:
                openers.pop()
        depth += line.count("{") - line.count("}")
        in_class = in_class and depth > 0
        out.append(line)
    return "\n".join(out)


ARROW = re.compile(r"<->|->|<-|--")
STRING = re.compile(r'"(?:\\.|[^"\\])*"' + r"|'(?:\\.|[^'\\])*'")


def mark_classes(src):
    """`shape: class` on every block whose children are all UML members (`+name`, `-name`, `#name`, `~name`)
    apart from attributes, so a class written without it is not drawn as a container of member boxes. A block
    with any other child stays a container. Line count is unchanged."""
    lines = src.split("\n")
    # The blocks around the current position, the top level first. `class` is False once a block has a child
    # that a class cannot have.
    stack = [{"class": False}]
    at = []  # (line, column after the `{`) of each block to mark
    for i, a, b, ch in _walk(lines):
        text, bare = lines[i][a:b], _bare(lines[i])[a:b]
        if text.strip() or ch == "{":
            kind = _child(text, bare, ch == "{")
            if kind in ("member", "shape"):
                stack[-1][kind] = True
            elif kind != "attribute":
                stack[-1]["class"] = False
        if ch == "{":
            stack.append({"class": kind == "block", "at": (i, b + 1)})
        elif ch == "}" and len(stack) > 1:
            block = stack.pop()
            if block["class"] and block.get("member") and not block.get("shape"):
                at.append(block["at"])
    for i, j in sorted(at, reverse=True):
        rest = lines[i][j:]
        lines[i] = (
            lines[i][:j] + (" shape: class" + (";" if rest.strip() else "")) + rest
        )
    return "\n".join(lines)


def _child(text, bare, opens):
    """What a statement is to its block: "member", "shape", "attribute", "block" (a box that opens a body) or
    "other" (an arrow or a box). `bare` is the statement with its strings blanked out (_bare)."""
    raw = re.split(r"\s*:", text.strip(), maxsplit=1)[0].strip()
    if ARROW.search(bare):
        return "other"
    # `style.fill` is an attribute
    if unquote(split_key(raw)[0]) in RESERVED:
        return "shape" if unquote(raw) == "shape" else "attribute"
    if opens:
        return "block"
    return "member" if unquote(raw)[:1] in "+-#~" else "other"


def _walk(lines):
    """(line index, start, end, terminator) of every statement in `lines`: the text up to each `{`, `}` or `;`
    outside strings and comments, then the rest of the line."""
    for i, line in enumerate(lines):
        start = 0
        for j, ch in enumerate(_bare(line) + ";"):
            if ch in "{};":
                yield i, start, j, ch
                start = j + 1


def _bare(line):
    """`line` with its strings blanked out and its comment dropped, so syntax can be found by position."""
    return STRING.sub(lambda m: "s" * len(m.group()), line).split("#", 1)[0]


def _code(src):
    """`src` with its strings blanked out and its comments dropped, so `x: "Seats left: 3"` is not a pin."""
    return "\n".join(_bare(line) for line in src.split("\n"))


def sizes(src):
    """The default text sizes as globs, which beat class styles in D2, then the `font-size` of each of the
    author's classes again as a glob on the boxes and arrows of that class, so the class still wins."""
    out = [f"**.style.font-size: {BASE_FONT}"] + [
        f"{a}.style.font-size: {EDGE_FONT}" for a in ARROWS
    ]
    for name, size in _class_sizes(src).items():
        out += [
            f"{g}: {{ &class: {ident(name)}; style.font-size: {size} }}"
            for g in ("**", *ARROWS)
        ]
    return "\n".join(out) + "\n"


def _class_sizes(src):
    """{class: font-size} from every `classes` block of `src`, nested or dotted (`classes.big.style.font-size: 44`)."""
    lines = src.split("\n")
    code = "\n".join(_bare(x).ljust(len(x)) for x in lines)  # same offsets as `src`
    out, stack = {}, []
    for t in re.finditer(r"([\w-]+(?:\.[\w-]+)*)\s*:\s*(\{|[\d.]+\b|s+)?|[{}]", code):
        if t.group() in "{}":
            stack.append([]) if t.group() == "{" else stack and stack.pop()
            continue
        key = [unquote(k) for k in split_key(src[t.start(1) : t.end(1)])]
        path = [k for frame in stack for k in frame] + key
        # A quoted value is blanked in `code`: read it from `src`.
        value = t.group(2) and src[t.start(2) : t.end(2)].strip("\"'")
        if value == "{":
            stack.append(key)
        elif (
            value
            and len(path) == 4
            and (path[0], path[2], path[3]) == ("classes", "style", "font-size")
            and re.fullmatch(r"\d+(\.\d+)?", value)
            and 8 <= float(value) <= 100  # D2 rejects the rest at the author's own line
        ):
            out[path[1]] = value
    return out


def _source_edges(src):
    """(from, to) of every arrow in the source, in order, with keys made absolute by the enclosing blocks."""
    lines, out, scope = src.split("\n"), [], []
    for i, a, b, ch in _walk(lines):
        text, bare = lines[i][a:b], _bare(lines[i])[a:b]
        block = re.match(r"\s*(.+?)\s*:", bare)
        if ARROW.search(bare):
            chain = text[: len(bare.split(":", 1)[0])]
            ends, arrows = [e.strip() for e in ARROW.split(chain)], ARROW.findall(chain)
            prefix = "".join(f"{k}." for k in scope if k)
            for x, arrow, y in zip(ends, arrows, ends[1:]):
                out.append(
                    (prefix + y, prefix + x)
                    if arrow == "<-"
                    else (prefix + x, prefix + y)
                )
            block = None  # an arrow's own block is not a scope
        if ch == "{":
            scope.append(text[block.start(1) : block.end(1)] if block else "")
        elif ch == "}":
            scope = scope[:-1]
    return out


def resolve_rows(d, src):
    """D2 names an arrow between table rows after the tables only; the source says which rows it joins."""
    tables = {k for k, n in d.nodes.items() if n.table}
    if not tables:
        return

    def table(key):
        return key if key in tables else parent(key)

    pending = {}
    for a, b in ((quoted(a), quoted(b)) for a, b in _source_edges(src)):
        pending.setdefault((table(a), table(b)), []).append((a, b))
    for e in d.edges:
        if e.src in tables or e.dst in tables:
            ends = pending.get((e.src, e.dst))
            if ends:
                e.src, e.dst = ends.pop(0)


SHAPES = {"diamond", "cylinder", "oval", "hexagon", "parallelogram", "page", "text"}
CONSTRAINTS = {"PK": "primary_key", "FK": "foreign_key", "UNQ": "unique"}


def _style(item):
    out = [
        f"style.{k}: {v if v == 'transparent' else quote(v)}"
        for k, v in (
            ("fill", item.fill),
            ("stroke", item.stroke),
            ("font-color", item.color),
        )
        if v
    ]
    # Only a dash the role doesn't give: the link role is dashed unless restyled.
    if item.dashed != ("link" in getattr(item, "classes", ())):
        out += [f"style.stroke-dash: {4 if item.dashed else 0}"]
    # Text sizes other than the default.
    size = item.size / TABLE_TEXT if getattr(item, "table", None) else item.size
    size = round(size) if size else None
    default = EDGE_FONT if hasattr(item, "src") else BASE_FONT
    out += [f"style.font-size: {size}"] if size and size != default else []
    looks = (
        # A box's border, an arrow's line.
        ("style.stroke-width", getattr(item, "border", getattr(item, "width", None))),
        ("style.border-radius", getattr(item, "radius", 0) or None),
        ("style.bold", "false" if getattr(item, "bold", None) is False else None),
        ("style.opacity", getattr(item, "opacity", None)),
        ("style.shadow", "true" if getattr(item, "shadow", False) else None),
        ("source-arrowhead.shape", getattr(item, "head_shape", None)),
        ("target-arrowhead.shape", getattr(item, "tail_shape", None)),
    )
    return out + [f"{k}: {_number(v)}" for k, v in looks if v is not None]


def _number(v):
    return f"{v:g}" if isinstance(v, float) else v


def _label(node):
    """The label when it differs from the key, so `api: API gateway` keeps its text and `db` stays `db`."""
    return node.label if node.label != name(node.key) else None


def _decl(node):
    out = [f"shape: {node.kind}"] if node.kind in SHAPES else []
    out += [f"class: {c}" for c in node.classes[:1]]
    return out + _style(node)


def _line(text, label, decl):
    """`key: "Label" { a; b }`, dropping the parts that are not needed."""
    head = f"{text}: {quote(label)}" if label is not None else text
    if not decl:
        return head
    return f"{head}{'' if label is not None else ':'} {{ {'; '.join(decl)} }}"


def _table(node, pad):
    rows = node.table["rows"]
    is_class = bool(rows) and all(re.match(r"[+\-#~]", r[0]) for r in rows)
    lines = [f"{pad}  shape: {'class' if is_class else 'sql_table'}"]
    lines += [f"{pad}  label: {quote(node.label)}"] if _label(node) is not None else []
    lines += [f"{pad}  {d}" for d in _decl(node)]
    for row in rows:
        if is_class:
            lines.append(
                f"{pad}  {quote(row[0].replace(' ', '', 1) if row[0][1:2] == ' ' else row[0])}: {quote(row[1])}"
            )
            continue
        constraint = (
            [CONSTRAINTS.get(c.strip(), c.strip().lower()) for c in row[2].split(",")]
            if len(row) > 2 and row[2]
            else []
        )
        tail = f" {{ constraint: [{'; '.join(constraint)}] }}" if constraint else ""
        lines.append(f"{pad}  {quote(row[0])}: {quote(row[1])}{tail}")
    return lines


def _edge(edge, scope=""):
    arrow = {
        (False, True): "->",
        (True, True): "<->",
        (True, False): "<-",
        (False, False): "--",
    }[(bool(edge.head), bool(edge.tail))]
    attrs = [f"class: {c}" for c in edge.classes[:1]] + _style(edge)
    a, b = (_relative(edge.src, scope), _relative(edge.dst, scope))
    return (
        f"{a} {arrow} {b}"
        + (f": {quote(edge.label)}" if edge.label else "")
        + (f" {{ {'; '.join(attrs)} }}" if attrs else "")
    )


def _relative(key, scope):
    if scope and key.startswith(scope + "."):
        key = key[len(scope) + 1 :]
    return quoted(key)


def to_d2(diagram, positions=True):
    """D2 for a diagram model. With `positions`, every box is pinned where it is: top/left relative to its
    siblings' top-left corner, plus width/height for boxes without children."""
    if diagram.sequence is not None:
        return _sequence(diagram)
    nodes = diagram.nodes
    kids = {}
    for key in nodes:
        kids.setdefault(parent(key), []).append(key)
    lines = []

    def emit(key, depth):
        node, pad = nodes[key], "  " * depth
        if node.table:
            lines.append(f"{pad}{word(name(key))}: {{")
            lines.extend(_table(node, pad))
            lines.append(f"{pad}}}")
            return
        decl = _decl(node) if node.kind != "lane" else ["class: lane"]
        if positions:
            left, top = pins[key]
            decl += [f"top: {round(top)}", f"left: {round(left)}"]
            if key not in kids:
                decl += [f"width: {round(node.w)}", f"height: {round(node.h)}"]
        label = _label(node) if node.kind != "lane" else None
        if key not in kids:
            lines.append(pad + _line(word(name(key)), label, decl))
            return
        lines.append(
            pad
            + _line(word(name(key)), label, [])
            + (" {" if label is not None else ": {")
        )
        lines.extend(f"{pad}  {d}" for d in decl)
        for k in kids[key]:
            emit(k, depth + 1)
        lines.append(f"{pad}}}")

    pins = _pins(nodes, kids) if positions else {}
    flow = _direction(diagram.edges)
    lines += [f"direction: {flow}"] if flow else []
    for key in kids.get("", []):
        emit(key, 0)
    return "\n".join(lines + [_edge(e) for e in diagram.edges]) + "\n"


def _direction(edges):
    """The flow direction, which no shape stores, from where the arrows point overall; None for D2's `down`."""
    dx = sum(e.points[-1][0] - e.points[0][0] for e in edges)
    dy = sum(e.points[-1][1] - e.points[0][1] for e in edges)
    if abs(dx) > abs(dy):
        return "right" if dx > 0 else "left"
    return "up" if dy < 0 else None


def _pins(nodes, kids):
    """top/left for every box, relative to its siblings' top-left corner. TALA insets pinned children by PAD
    inside their container, more than a grid does, so a container can come out larger than it was; the
    siblings right of or below it move by that growth so they do not overlap it."""
    pins, size = {}, {}

    def visit(key):
        children = kids.get(key, [])
        for k in children:
            visit(k)
        if key and not children:
            size[key] = (nodes[key].w, nodes[key].h)
        if not children:
            return
        ox, oy = min(nodes[k].x for k in children), min(nodes[k].y for k in children)
        shift = {}
        for k in sorted(children, key=lambda k: (nodes[k].x, nodes[k].y)):
            n = nodes[k]
            before = [j for j in shift if nodes[j].x + nodes[j].w <= n.x + 1]
            sx = max((shift[j][0] + size[j][0] - nodes[j].w for j in before), default=0)
            shift[k] = [sx, 0]
        for k in sorted(children, key=lambda k: (nodes[k].y, nodes[k].x)):
            n = nodes[k]
            above = [
                j
                for j in children
                if j != k and nodes[j].y + nodes[j].h <= n.y + 1 and nodes[j].y < n.y
            ]
            shift[k][1] = max(
                (shift[j][1] + size[j][1] - nodes[j].h for j in above), default=0
            )
        for k in children:
            pins[k] = (nodes[k].x - ox + shift[k][0], nodes[k].y - oy + shift[k][1])
        if key:
            size[key] = (
                max(pins[k][0] + size[k][0] for k in children) + 2 * PAD,
                max(pins[k][1] + size[k][1] for k in children) + 2 * PAD,
            )

    visit("")
    return pins


def _sequence(diagram):
    """Actors in x order, then messages and notes in y order; a fragment wraps the run of items inside it."""
    scope = diagram.sequence
    pad = "  " if scope else ""
    lines = [f"{quoted(scope)}: {{"] if scope else []
    lines.append(f"{pad}shape: sequence_diagram")
    actors = sorted(
        (n for k, n in diagram.nodes.items() if k in diagram.actors), key=lambda n: n.x
    )
    lines += [pad + _line(_relative(a.key, scope), _label(a), _decl(a)) for a in actors]
    items = [(e.points[0][1], _edge(e, scope)) for e in diagram.edges]
    items += [
        (n.y, _line(_relative(n.key, scope), _label(n), _decl(n)))
        for k, n in diagram.nodes.items()
        if parent(k) in diagram.actors
    ]
    current = None
    for y, text in sorted(items, key=lambda i: i[0]):
        frag = min(
            (f for f in diagram.frags if f.y <= y <= f.y + f.h),
            key=lambda f: f.h,
            default=None,
        )
        if current is not None and frag is not current:
            lines.append(f"{pad}}}")
        if frag is not None and frag is not current:
            label = f"label: {quote(frag.label)}; " if frag.label else ""
            lines.append(f"{pad}{_relative(frag.key, scope)}: {{ {label}")
        current = frag
        lines.append(f"{pad}{'  ' if frag else ''}{text}")
    if current is not None:
        lines.append(f"{pad}}}")
    return "\n".join(lines + (["}"] if scope else [])) + "\n"
