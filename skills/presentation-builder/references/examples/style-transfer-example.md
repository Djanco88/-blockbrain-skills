```python
# Translate a reference's palette and type into a theme, then compose natively.
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.util import Inches, Pt

from deck_checks import check_deck

OUT = Path(__file__).with_name("deck.pptx")
THEME = {"dk1": "221B30", "lt1": "F4F2F8", "accent1": "C2185B"}

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
theme_part = prs.slide_master.part.part_related_by(RT.THEME)
theme = etree.fromstring(theme_part.blob)
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
for slot in ("majorFont", "minorFont"):
    theme.find(f".//{A}{slot}/{A}latin").set("typeface", "Calibri")
for slot, value in THEME.items():
    color = theme.find(f".//{A}clrScheme/{A}{slot}")
    for child in list(color):
        color.remove(child)
    etree.SubElement(color, f"{A}srgbClr").set("val", value)
theme_part._blob = etree.tostring(theme, xml_declaration=True, encoding="UTF-8", standalone=True)

slide = prs.slides.add_slide(prs.slide_layouts[6])
slide.background.fill.solid()
slide.background.fill.fore_color.theme_color = MSO_THEME_COLOR.LIGHT_1


def add_text(left, top, width, height, text, size, bold=False, rgb=None):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    body = box.text_frame
    body.word_wrap = True
    body.auto_size = MSO_AUTO_SIZE.NONE
    run = body.paragraphs[0].add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = "+mj-lt" if bold else "+mn-lt"
    if rgb:
        run.font.color.rgb = RGBColor.from_string(rgb)
    else:
        run.font.color.theme_color = MSO_THEME_COLOR.DARK_1


def add_node(left, text, filled):
    node = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(left), Inches(2.38), Inches(1.95), Inches(1.95))
    node.shadow.inherit = False
    node.fill.solid()
    node.fill.fore_color.theme_color = MSO_THEME_COLOR.ACCENT_1 if filled else MSO_THEME_COLOR.LIGHT_1
    node.line.width = Pt(1.5)
    node.line.color.theme_color = MSO_THEME_COLOR.ACCENT_1
    body = node.text_frame
    body.vertical_anchor = MSO_ANCHOR.MIDDLE
    paragraph = body.paragraphs[0]
    paragraph.alignment = PP_ALIGN.CENTER
    run = paragraph.add_run()
    run.text = text
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.color.theme_color = MSO_THEME_COLOR.LIGHT_1 if filled else MSO_THEME_COLOR.DARK_1


add_text(0.9, 1.15, 6.5, 1.35, "Translate the reference into a bounded system", 34, bold=True)
add_text(0.9, 2.8, 5.8, 0.9, "Carry over the visual logic, not the source artifact.", 20, rgb="5E5873")
path = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(9.6), Inches(3.32), Inches(0.55), Inches(0.08))
path.shadow.inherit = False
path.fill.solid()
path.fill.fore_color.theme_color = MSO_THEME_COLOR.ACCENT_1
path.line.fill.background()
add_node(7.65, "REFERENCE", filled=False)
add_node(10.15, "SYSTEM", filled=True)

prs.save(OUT)
check_deck(OUT, slides=1, texts={1: "Translate the reference into a bounded system"})
```
