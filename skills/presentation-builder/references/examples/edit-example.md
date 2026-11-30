```python
# Reopen the original upload on every run and save to the run directory.
from pathlib import Path

from pptx import Presentation
from pptx.oxml.ns import qn

from deck_checks import check_deck

SOURCE = "/home/user/uploads/source.pptx"
OUT = Path(__file__).with_name("edited.pptx")
SLIDE_INDEX = 0
OLD, NEW = "Original heading", "Updated assertion"


def set_paragraph_text(paragraph, text):
    """Replace a paragraph's text, keeping its first run's formatting."""
    if not paragraph.runs:
        paragraph.add_run()
    first = paragraph.runs[0]._r
    for child in list(paragraph._p):
        if child.tag in (qn("a:r"), qn("a:br"), qn("a:fld")) and child is not first:
            paragraph._p.remove(child)
    paragraph.runs[0].text = text


def text_snapshot(prs):
    return [
        [(shape.shape_id, shape.text_frame.text if shape.has_text_frame else None) for shape in slide.shapes]
        for slide in prs.slides
    ]


prs = Presentation(SOURCE)
before = text_snapshot(prs)
slide = prs.slides[SLIDE_INDEX]
matches = [shape for shape in slide.shapes if shape.has_text_frame and shape.text_frame.text == OLD]
if len(matches) != 1:
    raise SystemExit(f"Expected one heading match, found {len(matches)}.")
target = matches[0]
target_id = target.shape_id
frame = (target.left, target.top, target.width, target.height)

# Keep the heading's first run, and its formatting, for the new text.
paragraph = target.text_frame.paragraphs[0]
assert len(target.text_frame.paragraphs) == 1 and paragraph.runs, "Unexpected heading structure."
set_paragraph_text(paragraph, NEW)

prs.save(OUT)
reopened = check_deck(OUT, slides=len(before), texts={SLIDE_INDEX + 1: NEW})
after = text_snapshot(reopened)
refreshed = next(shape for shape in reopened.slides[SLIDE_INDEX].shapes if shape.shape_id == target_id)
assert refreshed.text_frame.text == NEW, refreshed.text_frame.text
assert (refreshed.left, refreshed.top, refreshed.width, refreshed.height) == frame, "The heading moved."
expected = [list(shapes) for shapes in before]
expected[SLIDE_INDEX] = [(shape_id, NEW if shape_id == target_id else text) for shape_id, text in expected[SLIDE_INDEX]]
assert after == expected, "Text outside the heading changed."
```
