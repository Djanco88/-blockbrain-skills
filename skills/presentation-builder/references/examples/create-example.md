```python
# Run with the skill's activate.sh in the same bash command. The script saves a
# working deck next to itself; check its layout and review its render before delivering it.
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.util import Inches, Pt

from deck_checks import check_deck

# Resolve the palette, fonts, and the opening's copy and variant in the plan.
# This skeleton supplies no preset palette, decoration, or hero.
TOKENS = {
    "background": "<hex>",
    "text": "<hex>",
    "muted": "<hex>",
    "accent": "<hex>",
    "font": "<family>",
}
OUT = Path(__file__).with_name("deck.pptx")


def color(name):
    return RGBColor.from_string(TOKENS[name])


def add_text(slide, frame, text, size, color_name, bold=False):
    left, top, width, height = (Inches(value) for value in frame)
    box = slide.shapes.add_textbox(left, top, width, height)
    body = box.text_frame
    body.word_wrap = True
    body.auto_size = MSO_AUTO_SIZE.NONE
    body.vertical_anchor = MSO_ANCHOR.TOP
    lines = text.split("\n")
    for index, line in enumerate(lines):
        paragraph = body.paragraphs[0] if index == 0 else body.add_paragraph()
        run = paragraph.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.name = TOKENS["font"]
        run.font.color.rgb = color(color_name)
    return box


def set_background(slide):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color("background")


prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
theme_part = prs.slide_master.part.part_related_by(RT.THEME)
theme = etree.fromstring(theme_part.blob)
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
for slot in ("majorFont", "minorFont"):
    theme.find(f".//{A}{slot}/{A}latin").set("typeface", TOKENS["font"])
theme.find(f".//{A}accent1/{A}srgbClr").set("val", TOKENS["accent"])
theme_part._blob = etree.tostring(theme, xml_declaration=True, encoding="UTF-8", standalone=True)
blank = prs.slide_layouts[6]

# Opening: author the hero variant selected in the plan here.
opening = prs.slides.add_slide(blank)
set_background(opening)

readiness = prs.slides.add_slide(blank)
set_background(readiness)
add_text(readiness, (0.9, 0.72, 3.2, 0.4), "NEXT STEP", 14, "accent", bold=True)
add_text(readiness, (0.9, 1.18, 11.2, 0.9), "Three checks make the recommendation actionable", 34, "text", bold=True)
checks = [
    (1.0, "Clear ownership", "Name the owner and decision date."),
    (4.9, "Reviewable evidence", "Make the supporting facts easy to inspect."),
    (8.8, "Measurable first step", "Define an outcome for the initial action."),
]
for left, title, body in checks:
    marker = readiness.shapes.add_shape(MSO_SHAPE.OVAL, Inches(left), Inches(2.6), Inches(0.42), Inches(0.42))
    marker.fill.solid()
    marker.fill.fore_color.rgb = color("accent")
    marker.line.fill.background()
    marker.shadow.inherit = False
    add_text(readiness, (left, 3.35, 3.4, 0.55), title, 20, "text", bold=True)
    add_text(readiness, (left, 4.0, 3.2, 1.1), body, 17, "muted")
add_text(readiness, (0.9, 6.75, 11.5, 0.4), "Team · September 2026", 12, "muted")

prs.save(OUT)
reopened = check_deck(OUT, slides=2, texts={2: "Three checks make the recommendation actionable"})
for slide in reopened.slides:
    for shape in slide.shapes:
        assert 0 <= shape.left and 0 <= shape.top, shape.name
        assert shape.left + shape.width <= reopened.slide_width, shape.name
        assert shape.top + shape.height <= reopened.slide_height, shape.name
```
