# python-pptx authoring

Decks are written with python-pptx 1.0 in ordinary Python 3.12 scripts. lxml, Pillow, and XlsxWriter are also available; XlsxWriter is what python-pptx uses to embed chart data.

## Run a script

Save the script under `/home/user/tool-results/presentation-builder/<run>/`, then compile it, run it, and check the saved deck's layout in one bash command:

```bash
. /home/user/skills/presentation-builder/activate.sh && python -m py_compile /home/user/tool-results/presentation-builder/<run>/deck.py && python /home/user/tool-results/presentation-builder/<run>/deck.py && node /home/user/skills/presentation-builder/render-pptx.mjs /home/user/tool-results/presentation-builder/<run>/deck.pptx --check
```

Write the working deck next to the script, for example with `Path(__file__).with_name("deck.pptx")`. Let failures raise: an uncaught exception or a failed `assert` makes the command exit nonzero, which is how you know the run failed. Do not wrap the whole script in `try`/`except`.

Python state does not survive between commands. Change `deck.py` with the file edit tool, not with a heredoc or a patch script, and rerun the same command after every change rather than patching a deck produced by an earlier run.

## Pitfalls

- `RGBColor.from_string("1B2633")` takes six hex digits without `#`; `RGBColor(0x1B, 0x26, 0x33)` takes three integers.
- `left`, `top`, `width`, and `height` accept only integers: `Inches(1) / 2` is a float and raises `TypeError`. Use `//`, `int(...)`, or `Emu(round(...))`.
- `MSO_SHAPE` has no `TRIANGLE`, `CIRCLE`, `ARROW`, or `LINE`. Use `ISOSCELES_TRIANGLE`, `OVAL`, `RIGHT_ARROW` (or `LEFT_ARROW`, `UP_ARROW`, `DOWN_ARROW`), and a connector.
- Check `shape.has_text_frame` before reading `shape.text_frame`: pictures, connectors, tables, charts, and groups have none.
- Never touch `prs.slides._sldIdLst` to drop, reorder, or reset slides. Use `slide_ops`, and to start over, open the original file again with `Presentation(path)`.

## Geometry and units

- Positions and sizes are integer EMUs: 914,400 per inch and 12,700 per point. Build them with `Inches(1.25)`, `Pt(18)`, or `Emu(n)` from `pptx.util`, and read them back with `.inches` or `.pt`.
- `left` and `top` are the shape's top-left corner measured from the slide's top-left corner.
- `Presentation()` starts from a built-in 10 × 7.5 inch (4:3) template. For a new widescreen deck, set `prs.slide_width = Inches(13.333)` and `prs.slide_height = Inches(7.5)` before adding slides.
- The built-in template's layout placeholders keep their 4:3 positions after the size change. For a new deck, use the `Blank` layout (`prs.slide_layouts[6]`) and place your own text boxes, or move every placeholder you use.
- For an uploaded deck, read `prs.slide_width` and `prs.slide_height` and keep them.

## Text

```python
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN

box = slide.shapes.add_textbox(Inches(0.8), Inches(0.6), Inches(11.7), Inches(1.0))
frame = box.text_frame
frame.word_wrap = True
frame.auto_size = MSO_AUTO_SIZE.NONE
frame.vertical_anchor = MSO_ANCHOR.TOP
paragraph = frame.paragraphs[0]
paragraph.alignment = PP_ALIGN.LEFT
run = paragraph.add_run()
run.text = "Costs fell in every quarter"
run.font.size = Pt(36)
run.font.bold = True
run.font.color.rgb = RGBColor.from_string("1B2633")
```

- A new text box does not wrap and is flagged to grow to fit its text. Set `word_wrap = True` and `auto_size = MSO_AUTO_SIZE.NONE` so it keeps the frame you gave it; otherwise PowerPoint and the preview can lay it out differently.
- Text boxes have default insets of 0.1 inch left and right and 0.05 inch top and bottom (`frame.margin_left`, and so on).
- Add more paragraphs with `frame.add_paragraph()`. Paragraph spacing: `space_before`, `space_after`, and `line_spacing` (a multiple such as `1.1`, or a length such as `Pt(24)`).
- `frame.text = "a\nb"` creates one paragraph per `\n`; a `\v` becomes a line break inside a paragraph.
- python-pptx cannot measure text. Size frames generously: one line takes about 1.2 × the font size (a 20 pt line is about 0.33 inch). `render-pptx.mjs --check` reports text that leaves its frame; the render shows the rest.
- Text boxes have no bullets. For a bulleted list in a text box, add a bullet character and a hanging indent to each paragraph:

```python
from pptx.oxml.ns import qn

properties = paragraph._p.get_or_add_pPr()
properties.set("marL", str(Inches(0.3)))
properties.set("indent", str(-Inches(0.3)))
bullet = properties.makeelement(qn("a:buChar"), {"char": "•"})
properties.insert_element_before(bullet, "a:tabLst", "a:defRPr", "a:extLst")
```

Body placeholders on content layouts already bullet their paragraphs; set `paragraph.level` for nesting.

## Theme, fonts, and colors

- The built-in template's theme uses Calibri for headings and body text and the classic Office accent colors.
- `run.font.name = "Calibri"` sets a font on one run. To use the theme's heading or body font, set `"+mj-lt"` or `"+mn-lt"`.
- `run.font.color.rgb = RGBColor.from_string("0F766E")` sets an explicit color; `run.font.color.theme_color = MSO_THEME_COLOR.ACCENT_1` (from `pptx.enum.dml`) refers to the theme.
- python-pptx has no theme API. To retheme a new deck, edit the theme part's XML:

```python
from lxml import etree
from pptx.opc.constants import RELATIONSHIP_TYPE as RT

theme_part = prs.slide_master.part.part_related_by(RT.THEME)
theme = etree.fromstring(theme_part.blob)
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
for slot in ("majorFont", "minorFont"):
    theme.find(f".//{A}{slot}/{A}latin").set("typeface", "Calibri")
theme.find(f".//{A}accent1/{A}srgbClr").set("val", "0F766E")
theme_part._blob = etree.tostring(theme, xml_declaration=True, encoding="UTF-8", standalone=True)
```

- Slide background: `slide.background.fill.solid()` then `slide.background.fill.fore_color.rgb = ...`.

## Shapes and lines

```python
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE

card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1), Inches(2), Inches(3.5), Inches(2))
card.adjustments[0] = 0.08  # corner radius as a fraction of the shorter side
card.fill.solid()
card.fill.fore_color.rgb = RGBColor.from_string("F3F5F4")
card.line.fill.background()  # no outline
card.shadow.inherit = False  # no theme shadow
```

- New autoshapes inherit the theme's accent fill, outline, and shadow. Set the fill and line explicitly, and switch off the shadow unless you want it.
- An autoshape can hold text through `shape.text_frame`; its text is centered vertically by default.
- `slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x1, y1, x2, y2)` draws a line; style it through `connector.line.width` and `connector.line.color`. For an arrowhead, append `<a:tailEnd type="triangle"/>` to `connector.line._get_or_add_ln()`.
- For a translucent fill, set a solid color first, then add an alpha element to it. Alpha is opacity in thousandths of a percent: `100000` is fully opaque, `50000` half transparent, and `0` invisible. Choose it from the intended effect; a value below about `10000` is barely visible on most backgrounds, so pick a clearly perceptible opacity when the user asks for a tint or overlay, and check it in the render. Match the requested hue and lightness: a "light blue" tint must look light blue in the render, so start from a light color rather than a dark one at low opacity. Over content, an overlay usually sits around `0.3–0.4` opacity so the content stays legible.

```python
opacity = 0.35  # the fraction of the color that shows
shape.fill.solid()
shape.fill.fore_color.rgb = RGBColor.from_string("0F766E")
color = shape.fill._xPr.find(qn("a:solidFill"))[0]
color.append(color.makeelement(qn("a:alpha"), {"val": str(round(opacity * 100000))}))
```

- `slide.shapes.add_group_shape()` returns a group whose `.shapes` collection accepts the same `add_*` calls.
- Shapes are drawn in the order they were added; add backgrounds first.
- Nothing is cropped at the slide edge: a shape placed partly past it stays partly off-slide in the file. Keep every shape inside the slide; anchor a decorative form to an edge or corner by placing a smaller shape flush against it.

## Images

```python
from PIL import Image

picture = slide.shapes.add_picture(str(path), Inches(7), Inches(1), width=Inches(5))
picture._element.nvPicPr.cNvPr.set("descr", "Plant floor after the retrofit")
```

- Pass only `width` or only `height` to keep the aspect ratio. Passing both stretches the image.
- To fill a frame without distortion, size the picture to the frame and crop the overflow with the fractional `crop_left`, `crop_right`, `crop_top`, and `crop_bottom` properties. Read the pixel size with `Image.open(path).size` to compute them.
- Set alternative text through the `descr` attribute shown above.

## Native charts

```python
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION

data = CategoryChartData()
data.categories = ["Q1", "Q2", "Q3"]
data.add_series("Cost (k EUR)", (120, 104, 96))
frame = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.8), Inches(1.7), Inches(7.5), Inches(5), data)
chart = frame.chart
chart.has_legend = False
chart.font.size = Pt(14)
chart.value_axis.has_major_gridlines = False
plot = chart.plots[0]
plot.has_data_labels = True
plot.data_labels.number_format = "0"
plot.data_labels.number_format_is_linked = False
plot.series[0].format.fill.solid()
plot.series[0].format.fill.fore_color.rgb = RGBColor.from_string("0F766E")
```

- Charts stay editable in PowerPoint: their data is stored in an embedded workbook.
- Common types: `COLUMN_CLUSTERED`, `BAR_CLUSTERED`, `COLUMN_STACKED`, `LINE_MARKERS`, `PIE`, `DOUGHNUT`. Use `XyChartData` with `XY_SCATTER` and `BubbleChartData` with `BUBBLE`.
- Series colors default to the theme accents; set them explicitly when color carries meaning.
- To update an existing chart, build new chart data and call `chart.replace_data(data)`; it keeps the chart's formatting.

## Tables

```python
rows = [("Site", "Before", "After"), ("Lyon", "48", "39")]
table = slide.shapes.add_table(len(rows), 3, Inches(0.8), Inches(1.8), Inches(8), Inches(1.2)).table
table.columns[0].width = Inches(3)
for r, values in enumerate(rows):
    for c, value in enumerate(values):
        cell = table.cell(r, c)
        cell.text = value
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor.from_string("0F766E" if r == 0 else "F3F5F4")
        paragraph = cell.text_frame.paragraphs[0]
        font = (paragraph.runs[0] if paragraph.runs else paragraph.add_run()).font
        font.size = Pt(16)
        font.bold = r == 0
        font.color.rgb = RGBColor.from_string("FFFFFF" if r == 0 else "1B2633")
```

- New tables use PowerPoint's default table style. The preview renderer does not draw table styles, so set cell fills and text colors explicitly when the table's look matters.
- `cell.merge(other_cell)` merges a range; `cell.margin_left` and the other margins control padding; `cell.vertical_anchor` aligns text vertically.
- Row heights grow in PowerPoint to fit text; leave room below the table.

## Diagrams

Use this for graphs, where the arrows between boxes are the content. Draw layouts whose arrangement carries the meaning (cycles, timelines, matrices, funnels) from native [shapes](#shapes-and-lines) instead.

Write the diagram in [D2](https://d2lang.com) and let the bundled `pptx_diagrams` helper lay it out and draw it as native, editable shapes named `dg:<id>:…`:

```python
from pptx_diagrams import add_diagram, read_diagram

add_diagram(slide, r"""
direction: right
web: Web app { class: muted }
cloud: Cloud {
  api: API gateway { class: primary }
  orders: Orders service { class: emphasis }
  db: Orders DB { shape: cylinder; class: secondary }
}
web -> cloud.api: HTTPS
cloud.api -> cloud.orders
cloud.orders -> cloud.db: writes
cloud.api -> cloud.db: cache { class: link }
""", Inches(0.8), Inches(1.6), Inches(11.7), Inches(5.2))
```

- `add_diagram(slide, d2, left, top, width, height, *, id="d1", palette=None, keep_positions=False)` fits the diagram in the area, replaces any earlier `dg:<id>:` shapes, and returns the new ones. Give each diagram on a slide its own `id`. Invalid D2 or a broken rule raises `D2Error` with the fix; correct the D2 and run again. Fix every printed `pptx_diagrams warning:` line the same way, such as a box whose text overflows or an arrow label that covers a box. A small-text warning gives the factor to enlarge by; enlarge only within the slide's content margins, else simplify the diagram as the warning says.
- `read_diagram(slide, "<id>")` returns the diagram's D2 with the user's text, roles, colours, and direction; keep its `style` lines, which hold the user's colours. Redraw the edited D2 in the same area with `id="<id>", keep_positions=True`: boxes already drawn stay where they are and arrows between them keep their path, unless it prints otherwise. A diagram with a table, class, or sequence is laid out again. Whenever it prints that it laid the diagram out again or scaled it to fit again, tell the user the layout changed.
- Never call the helper's underscore functions or its `layout` and `shapes` modules, and never pin a box with `top` or `left` in the D2.
- Write a key and its text, `key: Text`, with `direction: right` for a wide, short area and `direction: down` for a tall one or a hierarchy. Group related boxes in a container, never a container holding a single box, and reference nested boxes by full path, as in `cloud.api`. Draw an org chart as one box per person or team with `parent -> child` arrows and `direction: down`; containers group boxes, they do not show who reports to whom. Edges are `a -> b: label` or `a <-> b`. Use a raw string so `\n` stays a D2 line break.
- Keep a box's title to four words or fewer, and edge labels to 14 characters. A box's first line is its bold title; a line after `\n` is a smaller, regular subtitle (`steer: "Steering committee\nSets direction"`), at most one short line. Put longer details in the slide text. Use `shape: diamond` only for decisions, `cylinder` for storage, and `oval` for start and end.
- Tag meaning with role classes; the helper picks colours and fonts. `primary` is the main path, `secondary` a supporting box, `emphasis` the single box to notice (at most one), `muted` an external or past box, `gap` an elided run (`more: { class: gap }`, drawn ⋮ without its text), and `link` a dashed edge for an optional or async flow. Never set `vars`, `style.font`, or icons.
- Choose the look to suit the deck; it applies to one box or arrow, or to all of them with globs such as `*.style.shadow: true`, `**.style.border-radius: 6`, and `(** -> **)[*].style.stroke-width: 1`. Boxes: `style.fill`, `style.stroke` (border colour), `style.font-color`, `style.stroke-width` (border, 0 for none, 2 by default), `style.border-radius`, `style.shadow: true`, `style.opacity` (0 to 1), `style.font-size` (32 by default), and `style.bold: false` for a regular title (not on groups or sequence actors). Arrows: `style.stroke`, `style.font-color` (label), `style.stroke-width` (2 by default), `style.stroke-dash` (0 for solid), `style.font-size` (label, 26 by default), and `target-arrowhead.shape` or `source-arrowhead.shape` set to `arrow`, `diamond`, or `circle` (drawn filled); a source arrowhead needs `<->`. Colours are a CSS colour name or a `#hex` code; prefer the palette's. Define a reusable look in a top-level `classes: { card: { style: { fill: "#FDE68A"; shadow: true } } }` block and apply it with `class: card`; redefining a role there restyles it. `read_diagram` returns these keys per box and arrow, with class looks written out on each.
- Stacks: one `class: lane` container stacks its boxes top to bottom in declaration order (for an upward flow, declare the last step first). A lane is layout only and its title is not drawn; if a stack needs a heading, make it the lane's first box. For side-by-side stacks, put `grid-columns: 2` and `grid-gap: 160` at the top level and one lane per column, with nothing else at the top level except a legend. Add a key with `legend: "A: meaning\nB: meaning" { shape: text; near: bottom-center }`.
- Aim for about 9 boxes, 12 edges, and 3 containers; more than 16 boxes raises `D2Error`. Delete any box, edge, or label that adds nothing. Do not draw timelines, Gantt charts, or data tables as diagrams.
- These words cannot be keys: `label`, `shape`, `icon`, `tooltip`, `link`, `near`, `width`, `height`, `top`, `left`, `style`, `class`, `classes`, `constraint`, `direction`, `vars`, `layers`, `scenarios`, `steps`. Use `left_side: Left` instead.
- Leave `palette` out: the helper uses the deck theme, or the colours the slides use when they are hard-coded, and prints the palette it chose; reading or redrawing a diagram already on the slide reuses its colours. Pass `palette={"accents": ["0B5CAD", "E4572E"], "text": "1B2633", "background": "FFFFFF", "font": "Inter"}` (every key optional) only when you styled the deck yourself or the user asked for colours, including to change an existing diagram's colours.

Schema, class, and sequence diagrams:

```text
users: Users { shape: sql_table; class: primary
  id: int {constraint: primary_key}
  email: text {constraint: unique}
}
orders: Orders { shape: sql_table
  id: int {constraint: primary_key}
  user_id: int {constraint: foreign_key}
}
orders.user_id -> users.id
```

- `shape: sql_table` lists one column per line as `name: type` with an optional `{constraint: primary_key|foreign_key|unique}`; draw a foreign key as an edge between columns (`orders.user_id -> users.id`) and keep each table to 8 key columns or fewer.
- `shape: class` boxes list members as `+name: type` and methods as `+name(arg type): return`, with no colon inside the parentheses. Edges connect classes, never members; inheritance points from child to parent. Keep to four members per class and six classes.
- A sequence diagram starts with `shape: sequence_diagram` at the top level, declares actors in order, then messages such as `web -> api: login`. `api.work -> db: query` draws an activation on `api`, `api.note: "text"` a note, and a container holding messages a group. Keep to six actors and twelve messages.

## Edit an uploaded deck

Open the upload, never write back to it, and save to the run directory:

```python
prs = Presentation("/home/user/uploads/source.pptx")
```

Start with a short inspection script that prints only what the next decision needs: slide count and size, each slide's layout name, and per shape its `shape_id`, `name`, `shape_type` (it raises `NotImplementedError` on a shape without geometry), placeholder index (`shape.placeholder_format.idx` when `shape.is_placeholder`), position in inches, and the first characters of its text. Read table cells through `shape.table` and chart data through `shape.chart`. Check `shape.has_text_frame`, `shape.has_table`, and `shape.has_chart` before reading those properties.

`slide.shapes` lists only top-level shapes. Groups can nest to any depth, so walk them recursively:

```python
from pptx.shapes.group import GroupShape


def walk(shapes):
    for shape in shapes:
        yield shape
        if isinstance(shape, GroupShape):
            yield from walk(shape.shapes)


matches = [
    (index, shape.shape_id, shape.text_frame.text)
    for index, slide in enumerate(prs.slides)
    for shape in walk(slide.shapes)
    if shape.has_text_frame and "revenue" in shape.text_frame.text.lower()
]
```

Collect every text match this way, including shapes inside nested groups and table cells, before choosing targets.

- Identify a target by slide index plus `shape_id` or exact text, not by its position in the shape list. Shape names may repeat.
- To change words but keep formatting, edit runs: `run.text` keeps that run's font. Setting `paragraph.text` or `text_frame.text` replaces all runs with one unformatted run, so the text falls back to inherited styling. To replace a whole paragraph and keep its look, keep its first run and remove the rest, including line breaks:

```python
def set_paragraph_text(paragraph, text):
    if not paragraph.runs:
        paragraph.add_run()
    first = paragraph.runs[0]._r
    for child in list(paragraph._p):
        if child.tag in (qn("a:r"), qn("a:br"), qn("a:fld")) and child is not first:
            paragraph._p.remove(child)
    paragraph.runs[0].text = text
```

- Text can be split across several runs, and paragraphs can contain line breaks (`\v` in `paragraph.text`) between runs. Join `run.text` values to search a paragraph, then rewrite the runs.
- `slide.shapes.title` finds only a title placeholder with index 0 and can return `None` on imported decks. Find titles by `shape.placeholder_format.type` (`PP_PLACEHOLDER.TITLE` or `CENTER_TITLE`) instead.
- When you add text boxes or table cells to an existing deck, set each paragraph's alignment and direction explicitly, or copy the `a:pPr` of an existing body paragraph. A deck's master, default, or table styles can be right-aligned or right-to-left, and new text inherits them. Text in a layout placeholder should keep the layout's alignment:

```python
from pptx.enum.text import PP_ALIGN

paragraph.alignment = PP_ALIGN.LEFT
paragraph._p.get_or_add_pPr().set("rtl", "0")
```

For a table, apply the same two lines to every paragraph in `cell.text_frame.paragraphs`.

- When a word is substituted, keep the original's capitalisation and number: `REVENUE` becomes `INCOME`, `Revenue` becomes `Income`, `revenue` becomes `income`. Match case-insensitively and adapt each replacement:

```python
import re


def same_case(old, new):
    if old.isupper():
        return new.upper()
    return new[:1].upper() + new[1:] if old[:1].isupper() else new

pattern = re.compile(re.escape("revenue"), re.IGNORECASE)
run.text = pattern.sub(lambda match: same_case(match.group(), "income"), run.text)
```

- Formatting (bold, italic, color, size, font) applies per run, and a paragraph is often split into several runs. Apply it to every run of the targeted text and to each paragraph's end-of-paragraph properties, then reopen the saved deck and check every targeted run:

```python
from pptx.text.text import Font

for paragraph in shape.text_frame.paragraphs:
    for run in paragraph.runs:
        run.font.bold = True
    Font(paragraph._p.get_or_add_endParaRPr()).bold = True
```

- To format only part of a run, split it: deep-copy the run element for the text before and after the target (`copy.deepcopy(run._r)`, set its `.text`, insert it with `run._r.addprevious` or `run._r.addnext`), set `run.text` to the target, and format that run.

- Put new text, such as a subtitle, in an empty placeholder meant for it or in its own new text box, never as a replacement for or an extra paragraph in a neighbouring shape (an existing name, date, or caption). Place the new box in free space and keep it inside the slide; if there is no room, move it, not the existing content.
- In a numbered or bulleted list, new or rewritten paragraphs keep the original paragraph's `marL` and `indent` (copy its `a:pPr`), so the number or bullet stays separated from the text.

- To move or resize, set `left`, `top`, `width`, or `height` and leave the others unchanged.
- A placeholder takes its geometry and position from the layout. If you turn one into an ordinary shape (for example by removing its `p:ph` element, or by cloning it onto a slide without that placeholder), it is left with no geometry, which breaks PowerPoint and python-pptx readers. Prefer adding a new text box with `slide.shapes.add_textbox()` and copying the text into it. If you do convert one, give it a shape geometry and an explicit position and size:

```python
properties = shape._element.spPr
geometry = properties.makeelement(qn("a:prstGeom"), {"prst": "rect"})
geometry.append(geometry.makeelement(qn("a:avLst"), {}))
properties.insert_element_before(geometry, "a:noFill", "a:solidFill", "a:gradFill", "a:blipFill", "a:pattFill", "a:ln", "a:effectLst", "a:extLst")
shape.left, shape.top, shape.width, shape.height = Inches(1), Inches(1.5), Inches(6), Inches(1)
```

- To delete a shape: `element = shape._element; element.getparent().remove(element)`.
- Speaker notes: `slide.has_notes_slide` and `slide.notes_slide.notes_text_frame`.
- python-pptx keeps every part it does not edit, including charts, SmartArt, media, and notes.

## Slide operations

Use the bundled `slide_ops` module to add, duplicate, move, or delete slides, or to switch a slide's layout; activation puts it on the import path. Do not edit the slide-ID list or presentation XML yourself: each function also keeps relationships, slide links, custom shows, and sections valid.

```python
import slide_ops

slides = list(prs.slides)                                # slides[n - 1] is the user's slide n; take them before any change
slide_ops.move_slide(prs, slides[15], after=slides[1])   # slide 16 right after slide 2, in slide 2's section
slide_ops.move_slide(prs, slides[4], before=slides[8])   # slide 5 right before slide 9, in slide 9's section
duplicate = slide_ops.duplicate_slide(prs, slides[3])    # right after the source; before=/after= to place it elsewhere
new = slide_ops.add_slide(prs, layout, after=slides[6])  # default: at the end
slide_ops.delete_slide(prs, slides[9])                   # also removes links, custom-show and section entries to it
slide_ops.set_layout(prs, slides[2], layout)             # same deck's layout, in place; returns unmatched placeholders
```

- Every slide argument is a slide object or a 0-based index into the current order. Indexes shift after every add, move, or delete; slide objects do not, so take them first and pass those.
- `before=`/`after=` place the slide next to another one and in that slide's section. To put a slide first in a section, use `before=` its current first slide; to put it last, `after=` its last slide.
- `move_slide(prs, slide, index)` (also on `add_slide` and `duplicate_slide`) places it at a final index; it then joins the section of the slide before it.
- Use `slide_ops.add_slide`, not `prs.slides.add_slide`: in uploaded decks the latter can reuse an existing part name and corrupt the file. To choose a layout and fill its placeholders, see [Template layouts and placeholders](#template-layouts-and-placeholders).
- A duplicate gets its own charts and chart data, the source's background, transition, notes text, and hidden state; pictures and other embedded objects stay shared, as in PowerPoint.
- To hide a slide from the slide show, set `slide._element.set("show", "0")` on the slide itself; remove that attribute to show it again. A `show` attribute on the slide's entry in the slide-ID list does nothing.

## Template layouts and placeholders

Use the bundled `template_ops` module to build slides from an uploaded template's layouts. Text written into a placeholder keeps the layout's font, colour, bullets, alignment, and position, so do not set those on it unless the plan requires a change. Its inherited size is not one suited to your content: after `fill_text`, set `font.size` on every run of the shape, as you would for any text box, with one size per level when the layout styles its levels differently, such as a heading and its description. When the layout fixes the placeholder's line spacing in points, which `inspect_template` prints as `line spacing N pt fixed`, a new size needs matching spacing: set `line_spacing` on every paragraph, to a multiple such as `1.0` or to points scaled to the new size, or the fixed spacing sets the lines too far apart or makes them overlap.

```python
import slide_ops
import template_ops

print(template_ops.inspect_template(prs))  # theme, layouts with their placeholders, direct colours, sample slides

layout = prs.slide_masters[0].slide_layouts[1]  # as inspect_template prints it
slide = slide_ops.add_slide(prs, layout)
template_ops.fill_text(template_ops.placeholder(slide, "title"), "Renewals drive 2027 growth")
template_ops.fill_text(
    template_ops.placeholder(slide, "body"),
    ["Retention reached 94%", (1, "Up from 89% in 2025"), "Expansion revenue doubled"],
)
template_ops.remove_empty_placeholders(slide)
```

- Refer to a layout as `prs.slide_masters[m].slide_layouts[n]`, as `inspect_template` prints it. `prs.slide_layouts` covers only the first master, and layout names can repeat across masters or be localised.
- `placeholder(slide, role, nth=0)` returns the `nth` placeholder with that role in reading order, top to bottom, then left to right. Roles are `title`, `subtitle`, `body` (text and content placeholders), `picture`, `chart`, and `table`. It raises `LookupError` listing the slide's placeholders when the layout has fewer; choose another layout rather than adding text boxes over this one.
- `fill_text(shape, paragraphs)` replaces all text in the shape. Each item is a string or a `(level, string)` pair for nested bullets; a newline in a string becomes a line break. On a duplicated sample slide each level keeps the formatting of the sample's first paragraph at that level.
- `inspect_template` prints, after each text placeholder, the size it inherits (`text N pt`; titles omit it), any line spacing fixed in points (`line spacing N pt fixed`), and its column count when it flows text across columns (`N columns`).
- In a layout whose body pairs a heading with a description, styling its first two levels differently, put each heading at level 0 (a plain string in `fill_text`) and its description at level 1 (a `(1, string)` pair), so each gets the layout's style for it. A body with `N columns` is one text area that fills its columns one after another: text runs to the bottom of the first column before starting the next. For separate items side by side, use a layout with one placeholder per column, or one text box per column.
- Some layouts stack two placeholders on the same box; `inspect_template` prints `same box as idx N`. `placeholder` returns only the first of them, and `remove_empty_placeholders` deletes the other.
- `placeholder(slide, "picture").insert_picture(str(path))` crops the image to fill the placeholder around its centre. To keep a different part, adjust the returned picture's `crop_left`, `crop_right`, `crop_top`, and `crop_bottom`.
- Chart and table placeholders have `insert_chart(chart_type, chart_data)` and `insert_table(rows, cols)`. Content placeholders (`OBJECT`) have neither: `take_box` deletes the placeholder and returns its box, where you add the chart, table, or picture (for a picture, fit it inside the box as described in [Images](#images)):

```python
box = template_ops.take_box(template_ops.placeholder(slide, "body"))
chart = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, *box, data).chart
```

- Call `placeholder` for every placeholder the slide needs before the first `take_box`: `take_box` deletes its placeholder, which changes the `nth` of those left.
- A placeholder inherits its position and size from the layout. To move or resize one, set all four of `left`, `top`, `width`, and `height`: setting only some can leave the others at 0.
- `slide_ops.add_slide` gives the new slide the date, footer, and slide number that most of the deck's slides on its layout carry, with their text, so it matches them. When the user asks for a footer or slide numbers the deck lacks, call `template_ops.add_footers(slide, text)` on each slide, before `remove_empty_placeholders`. It copies the layout's footer and slide-number placeholders that the slide lacks, as PowerPoint's Header & Footer does, so the slide number stays live, and returns them. Pass real footer text, such as the deck's title or the company name; without `text` the footer keeps the layout's, and `remove_empty_placeholders` deletes it when that is empty. The date is added only when you pass `date=` with its text; do so only when the deck should show one.
- Call `remove_empty_placeholders(slide)` on every new slide once it is filled. Empty placeholders show prompts such as "Click to add text" in PowerPoint.
- `leftover_template_text(prs, slides, template=path)` checks `slides`, which may come from the deck before it was saved. It lists empty placeholders, prompt text, generic labels such as "Title", and paragraphs copied unchanged from the template's sample slides, table cells included. Pass `keep=["Company name", "[EUR M]"]` for template text or real bracketed content that should stay.

## Fill-in templates

A fill-in template is a deck the user completes themselves. Its slots are empty placeholders that show a prompt, such as "Your key message as a full sentence", until the user types there; the prompt never prints or presents. Draw each slot as an ordinary text box with its prompt as the text, styled as the content that replaces it, then convert the slide's slots:

```python
title = slide.shapes.add_textbox(Inches(0.9), Inches(0.85), Inches(11.5), Inches(0.9))
# ... prompt text, font, size, colour, bullets, as for real content ...
template_ops.prompt_placeholders(slide, "Statement", title=title, body=[argument, points])
```

- `prompt_placeholders(slide, name, title=None, body=())` moves each slot to a new layout named `name` as a placeholder with that prompt, and leaves an empty placeholder in its place. Text the user types takes the slot's font, size, colour, alignment, and bullets. Call it once per slide, after its other shapes, with every slot of that slide.
- Pass a slot's text box only (`add_textbox`): a top-level text box with text, not an `add_shape` card, a placeholder, or a shape in a group. To put a slot on a card, draw the card and lay a text box over it. At most one `title` per slide; every other slot goes in `body`.
- Write each prompt as an instruction for that slot ("Name the decision you need"), without brackets. Keep labels, numbering, hairlines, footers, and decoration as ordinary shapes.
- Do not call `remove_empty_placeholders` on these slides. `leftover_template_text` reports every slot as an empty placeholder; that is the expected result.
- The preview draws no prompts, so review the slots as text boxes: save the deck to `review.pptx` before converting, then convert and save `deck.pptx` in the same run. Render and review `review.pptx`, and deliver the `deck.pptx` saved with it; it differs only by its slots.

## Transitions and builds

Add slide transitions and builds only when the user asks for motion, and keep it restrained: motion should help the audience follow the content, never decorate it or carry information the still slide lacks. When the request does not say which slides or what motion, give the deck one quiet transition and add builds only where content unfolds in steps. python-pptx cannot write either; use the bundled `animation_ops` module, which saves them as PowerPoint does.

- Plan builds slide by slide. Unless the user asks for more, most slides need only the transition. A build earns its click when the audience should take the content in one step at a time, such as a sequence, a point-by-point argument, or a reveal. Each click shows one whole idea the speaker talks to, and the slide's title usually stays on screen from the start.
- A shape without an entrance build is on the slide from the start. One idea is often several shapes, such as a filled shape, the text over it, and an icon or line: build them together, the first on the step's trigger and the rest `with_previous`, so nothing appears before the shape it sits on.

```python
import animation_ops

animation_ops.set_transition(slide, "fade")                                    # 500 ms, advances on a click
animation_ops.set_transition(slide, "push", direction="up", duration_ms=800)   # replaces the fade
animation_ops.add_build(slide, chart_frame, "fade")                            # plays on the next click
animation_ops.add_build(slide, caption, "fade", trigger="with_previous")       # starts with the chart
animation_ops.add_build(slide, body, "wipe", direction="left", by_paragraph=True)
animation_ops.add_build(slide, note, "fade", trigger="after_previous", delay_ms=300, exit=True)
animation_ops.add_build(slide, tagline, "appear", iterate="letter")            # types the text a letter at a time
animation_ops.add_emphasis(slide, total, "pulse", trigger="after_previous")    # draws the eye to the total once
animation_ops.add_motion(slide, marker, dx=Inches(3), dy=0)                    # slides 3 in right on the next click
print(animation_ops.describe_builds(slide))                                    # what shows from the start and at each click
animation_ops.clear_animations(slide)                                          # removes the transition and all builds
```

- `set_transition(slide, kind, *, direction=None, through_black=False, duration_ms=None, advance_on_click=True, advance_after_ms=None)` replaces the slide's transition. Kinds are `cut`, `fade`, `dissolve`, `push`, `wipe`, `cover`, `uncover`, and `split`. push and wipe take a `direction` of `left` (default), `right`, `up`, or `down`; cover and uncover also take `left_up`, `right_up`, `left_down`, and `right_down`; split takes `horizontal_out` (default), `horizontal_in`, `vertical_out`, or `vertical_in`. `through_black` applies to cut and fade only. `duration_ms` defaults to 500. `advance_after_ms` moves to the next slide that long after the transition; with `advance_on_click=False` only that timer advances it.
- `add_build(slide, shape, effect, *, direction=None, trigger="on_click", delay_ms=0, duration_ms=None, by_paragraph=False, exit=False, iterate=None, iterate_delay_ms=None)` makes a shape on `slide` enter, or leave with `exit=True`. Effects are `appear`, `fade`, `fly_in`, `float_in`, `wipe`, `split`, and `zoom`; the function's docstring lists each effect's directions. `duration_ms` defaults to 500, and an appear is instant unless set. A shape with an entrance build stays hidden until it plays.
- `iterate="letter"` or `"word"` (appear and fade only) builds the text a letter or a word at a time, `iterate_delay_ms` apart (default 50 for a letter, 200 for a word). Keep it to a short line meant to look typed, never body text.
- `add_emphasis(slide, shape, effect, *, trigger="on_click", delay_ms=0, duration_ms=None, repeat=1, scale=None, degrees=None, opacity=None)` draws the eye to a shape already on the slide. Effects are `pulse`, `teeter`, `grow_shrink` (by `scale`, default 1.5), `spin` (by `degrees`, default 360, negative turns counterclockwise), and `transparency` (to `opacity`, default 0.5); the last three leave the shape changed until the slide ends. Emphasis marks one moment the speaker points at, such as the number the slide argues for: once, on the step that talks to it. `repeat` plays it that many times; `repeat="until_end_of_slide"` loops until the next slide, which is rarely right and only when the user asks for a loop; nothing can follow it with `after_previous`.
- `add_motion(slide, shape, *, dx, dy, trigger="on_click", delay_ms=0, duration_ms=None)` moves a shape in a straight line, `dx` right and `dy` down in EMU, such as `Inches(3)`, rounded to whole EMU; `duration_ms` defaults to 2000. The move starts where the shape is drawn, or where its last move on the slide ends, and the shape stays where it ends, so draw it at its starting point. That last move must have ended when the new one starts, or `add_motion` raises `ValueError`: chain moves with `after_previous`, `on_click`, or a long enough `delay_ms`.
- A printed or exported slide shows every shape where it is drawn and no motion, so the still slide must read on its own. Draw a shape that exists only for the motion, such as a pointer that slides in, off the slide.
- Builds, emphasis, and motion play in the order they are added. `on_click` waits for the next click, `with_previous` starts with the build before it, and `after_previous` starts once that build and every build started with it have ended; `delay_ms` counts from that start.
- `by_paragraph=True` builds each non-empty paragraph in turn, each on the same trigger, and the shape's fill and outline, when it has them, with its first paragraph: `on_click` takes one click per paragraph, `after_previous` plays them one after another, and `with_previous` builds them all at once. Builds point at paragraph positions: write the text before adding them. After changing it, call `clear_animations` and add the slide's motion again; it removes the transition and every build on the slide, not only the paragraphs'.
- `describe_builds(slide)` returns text: the transition, the shapes shown from the start, and the click steps as saved, each effect with its trigger and delay, how a motion path moves, and how often an effect repeats.
- After deleting a shape that has builds, call `animation_ops.prune_builds(slide)`; PowerPoint asks to repair a deck whose builds point at missing shapes. `slide_ops.duplicate_slide` copies the transition and builds with the shapes they animate.
- `add_build`, `add_emphasis`, `add_motion`, and `prune_builds` raise `ValueError` on a slide whose builds an uploaded deck saved for newer PowerPoint versions; replace them only if the user asked to, with `clear_animations` first.
- To check motion, print `describe_builds` from the deck `check_deck` returns for each slide you changed, and compare it with your plan: each click shows something the speaker talks to, and nothing you meant to build is listed as shown from the start.

## Check the saved deck

After `prs.save(path)`, call `check_deck` from the bundled `deck_checks` module in the same script:

```python
from deck_checks import check_deck

reopened = check_deck(OUT, slides=6, texts={1: "2027 operating plan", 6: "Next steps"})
```

It reopens the file, raises one `AssertionError` listing every slide count or text that does not match, prints the saved path and slide count, and returns the reopened deck. `texts` maps a 1-based slide number to the text, or list of texts, that slide must hold, so titles also check the order; a plain list of texts may appear on any slide. Matching is case-sensitive with whitespace collapsed, across text boxes, placeholders, shapes, groups, and table cells.

Then assert on the returned deck only what the request needs beyond that:

- requested values, images, charts, and tables are on the intended slides;
- in edit and template workflows, slides and shapes you did not intend to change still have the same text and shape count as in the original (collect both before editing);
- every run of formatted text has the requested formatting;
- every shape you added or moved lies inside the slide (`--check` flags only text that crosses the slide edge, not pictures, charts, or shapes);
- in edit workflows, shapes you did not mean to move keep their position and size.

Do not hand-check overflow or overlap; `render-pptx.mjs --check` covers those. Keep other output short.

## Known pitfalls

Each of these fails real builds every week. Write the working form the first time:

- `prs.slides` supports `len()`, iteration, and integer indexes, not slices: count with `len(prs.slides)` and slice `list(prs.slides)[1:]`. Slicing `prs.slides` itself raises `'list' object has no attribute 'rId'`.
- Import `RGBColor` from `pptx.dml.color`. A `.rgb` setter accepts only an `RGBColor`, never a hex string, tuple, or `None`. `RGBColor.from_string` takes a six-digit hex string without `#`; convert each hex once and pass the `RGBColor` on as it is.
- Reading `color.rgb` raises `AttributeError` unless `color.type == MSO_COLOR_TYPE.RGB` (from `pptx.enum.dml`): a theme colour has `theme_color` instead, and an inherited colour has `type` `None`.
- An empty paragraph has no runs, and neither does a new or blank table cell: check `paragraph.runs` before reading `runs[0]`, as the Tables example does.
- Build every position and size with `Inches()`, `Pt()`, or `Emu()`. A bare number is EMU: `add_textbox(0.6, 1, 4, 1)` and `add_shape` or `add_picture` with plain numbers silently draw a shape a few EMU wide at the corner, and `font.size = 14` raises. Pass a value that is already a length as it is: `Pt(Pt(14))` raises `value must be in range`.
- Arithmetic on lengths returns plain numbers, and division returns a float. Setters reject a float; `add_table` and `add_connector` write it into the file, and reading that shape back later raises `invalid literal for int()`. Wrap the result in `Emu()`: `Emu(shape.left + shape.width).inches`, `shape.left = Emu((prs.slide_width - shape.width) / 2)`.
- The triangle is `MSO_SHAPE.ISOSCELES_TRIANGLE`, with two S's.
- Dash styles are `MSO_LINE_DASH_STYLE` from `pptx.enum.dml`; there is no `pptx.enum.line` module.
- numpy, pandas, matplotlib, openpyxl, and python-docx are not installed. Compute with plain Python and draw charts as [native charts](#native-charts). To read an uploaded spreadsheet, use the data-analysis skill's Python route in a separate command when it is available, then write the values into the deck script.
