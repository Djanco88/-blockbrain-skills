```python
# Build a new six-slide deck from an uploaded template's layouts, then delete its sample slides.
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Pt

import slide_ops
import template_ops
from deck_checks import check_deck
from template_ops import fill_text, placeholder

SOURCE = "/home/user/uploads/template.pptx"
OUT = Path(__file__).with_name("deck.pptx")

# Planned from template_ops.inspect_template(prs) output, reusing a layout only where no other fits:
# 1 cover: COVER title + subtitle      2 agenda: CONTENT title + bullets
# 3 divider: SECTION title + body      4 comparison: TWO_CONTENT title + two bullet lists
# 5 chart: CONTENT title + chart       6 next steps: SECTION title + body
# (master, layout) indices as this upload's inspect_template printed them; other templates order layouts differently.
COVER = (0, 0)  # 'Title Slide': CENTER_TITLE, SUBTITLE
CONTENT = (0, 1)  # 'Title and Content': TITLE, OBJECT idx 1
SECTION = (0, 2)  # 'Section Header': TITLE, BODY idx 1
TWO_CONTENT = (0, 3)  # 'Two Content': TITLE, OBJECT idx 1, OBJECT idx 2
ACCENT = RGBColor.from_string("C00000")  # the template's direct accent; its theme is Office's default

prs = Presentation(SOURCE)
samples = list(prs.slides)


def fill(shape, paragraphs, size):
    """Fill a placeholder and size its text for this content, which the inherited size was not chosen for."""
    fill_text(shape, paragraphs)
    for paragraph in shape.text_frame.paragraphs:
        for run in paragraph.runs:
            run.font.size = size


def new_slide(layout_ref, title, size=Pt(28)):
    master, layout = layout_ref
    slide = slide_ops.add_slide(prs, prs.slide_masters[master].slide_layouts[layout])
    fill(placeholder(slide, "title"), title, size)
    return slide


slide = new_slide(COVER, "2027 operating plan", Pt(40))
fill(placeholder(slide, "subtitle"), "Leadership offsite, January 2027", Pt(20))

slide = new_slide(CONTENT, "Agenda")
fill(placeholder(slide, "body"), ["Where we stand", "Build or partner", "Revenue outlook", "Next steps"], Pt(20))

slide = new_slide(SECTION, "Where we stand", Pt(36))
fill(placeholder(slide, "body"), "Three markets, one platform", Pt(20))

slide = new_slide(TWO_CONTENT, "Build or partner")
fill(placeholder(slide, "body", 0), ["Build", (1, "Full control of the roadmap"), (1, "18 months to launch")], Pt(18))
fill(placeholder(slide, "body", 1), ["Partner", (1, "Launch in two quarters"), (1, "Shared margin")], Pt(18))

slide = new_slide(CONTENT, "Renewals drive 2027 growth")
box = template_ops.take_box(placeholder(slide, "body"))  # a content placeholder: reuse its box for the chart
data = CategoryChartData()
data.categories = ["2024", "2025", "2026", "2027"]
data.add_series("Revenue (EUR m)", (42, 51, 63, 78))
chart = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, *box, data).chart
chart.has_legend = False
chart.plots[0].series[0].format.fill.solid()
chart.plots[0].series[0].format.fill.fore_color.rgb = ACCENT

slide = new_slide(SECTION, "Next steps", Pt(36))
fill(placeholder(slide, "body"), "Decide build or partner by 15 February", Pt(20))

new_slides = list(prs.slides)[len(samples):]
for slide in new_slides:
    template_ops.remove_empty_placeholders(slide)
for sample in samples:  # a new deck from the template keeps none of its sample slides
    slide_ops.delete_slide(prs, sample)

prs.save(OUT)
reopened = check_deck(OUT, slides=len(new_slides), texts={1: "2027 operating plan", 6: "Next steps"})
leftovers = template_ops.leftover_template_text(reopened, new_slides, template=SOURCE)
assert not leftovers, "\n".join(leftovers)
```
