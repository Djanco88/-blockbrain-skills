# Edit

Use this workflow for bounded modifications to an existing PPTX.

## Resolve targets first

Inspect the original deck before writing mutations, as described in [python-pptx authoring](../python-pptx.md#edit-an-uploaded-deck). Resolve every requested target against that original state and retain its slide index and `shape_id`.

- A singular description must resolve to exactly one plausible element.
- An exhaustive request must resolve every match in the requested scope.
- A fixed quantity must resolve exactly that many matches.
- An ordered subset is valid only when the relevant order is explicit.

If a condition is not satisfied, use the top-level `ask_user_question` tool with two or three concrete choices from the inspected targets. Do not use incidental traversal order to guess.

Editable text may live in a text box, a placeholder, an autoshape, a table cell, or a shape inside a group. Select by inspected evidence rather than assuming the shape type.

## Apply the narrowest mutation

- Replace text at the run level so each run keeps its formatting. Setting `paragraph.text` or `text_frame.text` discards run formatting; use it only when the result should take the inherited style.
- For a scoped substring change, find the runs that hold the substring and rewrite only those. A term can appear in several case or plural forms, such as `Term`, `terms`, and `TERMS`: search case-insensitively, then replace each form with a replacement in the same form. Replace longer forms such as plurals before their shorter stems.
- To add bullets or lines to existing text, copy the paragraph above the insertion point (`copy.deepcopy(paragraph._p)` inserted after it) and change only the copy's run text, so the new line keeps its bullet, level, and style. Unchanged lines keep theirs.
- New text boxes and paragraphs can inherit right-aligned or right-to-left defaults from the deck; set their alignment and direction explicitly as described in [python-pptx authoring](../python-pptx.md#edit-an-uploaded-deck).
- For a recolour request, inventory every fill and text colour in scope and map each one, then, for each text colour on a solid fill, compute the contrast ratio from their hex values and keep it at least 3.5:1 (2:1 for bold text or text 18 pt or larger), the bar the render warnings use. Resolve theme slots from the inspected theme; judge mixed, unset, inherited, translucent, or image-backed colours in the render. If the user named a colour that fails the ratio, apply it and state the ratio in the reply; do not treat that contrast as a defect to correct.
- Shapes named `dg:<id>:…` belong to a `pptx_diagrams` diagram: change it as [Diagrams](../python-pptx.md#diagrams) describes, in the area around its current shapes, and verify the redrawn shapes by their `dg:<id>:` names, not by `shape_id`. A name ending in `@<n>` records a text size other than the default.
- A diagram whose `dg:<id>:` shapes sit inside a group must be ungrouped first: `read_diagram` and `add_diagram` raise `D2Error` saying how.
- Derive geometry changes from the current position and size, and preserve untouched coordinates. Keep moved or added shapes inside the slide.
- A vague request to align, tidy, or format slides, including "align the words" or "align the text", asks for a cleaner layout, not a restyle: line up boxes that share a row or column, even out gaps, size each box to its text, and keep text inside the shape it sits on and clear of lines and other text. Text that does not wrap keeps its line length in a narrower box; turn wrapping on where text must stay inside its box. Do not change paragraph alignment to make text look aligned: each box keeps its own left, centred, or right alignment, wording, fonts, font sizes, and colours, unless the user names a change such as "centre the text". Spaces or empty paragraphs that pad text into place are part of its position: if you remove them, move the box so the text stays where it belongs.
- A placeholder that has no position of its own inherits it from the layout. Setting its `left`, `top`, `width`, or `height` gives that slide its own position; make sure that is what the request wants.
- After saving, call `check_deck`, find each target again in the deck it returns by slide index and `shape_id`, and verify its current values.
- Check the requested result and any explicitly inspected preservation properties.
- Run `--check` and render with `--original` pointing to the upload, so the layout warnings list only problems your changes introduced.
- Check and render only affected slides; there is no separate final render. Render the complete deck only when a change affects shared layout, theme, or master styling. Only changed or created slides must be visually accepted; report pre-existing issues on untouched slides instead of fixing them. See [Visual review](../quality/visual-review.md).

## Add, duplicate, move, delete, or hide slides

Use the bundled `slide_ops` module, never the slide-ID list or section XML: it keeps slide links, custom shows, and sections valid. Take slide objects from the original order first, then place slides relative to each other:

```python
import slide_ops

slides = list(prs.slides)  # slides[n - 1] is the user's slide n
slide_ops.move_slide(prs, slides[15], after=slides[1])  # slide 16 right after slide 2, in slide 2's section
duplicate = slide_ops.duplicate_slide(prs, slides[3], before=slides[7])
new = slide_ops.add_slide(prs, slides[4].slide_layout, after=slides[4])  # a new slide with slide 5's layout, right after it
slide_ops.delete_slide(prs, slides[9])
slides[6]._element.set("show", "0")  # hide slide 7
```

Add slides with `slide_ops.add_slide`, not `prs.slides.add_slide`: it keeps part names valid and gives the slide the footer and slide number that the deck's slides on its layout carry. See [Slide operations](../python-pptx.md#slide-operations) for indexes.

To switch a slide whose text is already in placeholders to another layout of the same deck, keep the slide and call `slide_ops.set_layout(prs, slide, layout)`, so its id, notes, comments and animations stay. It returns the placeholders the new layout has no match for; they keep their old position, so check them in the render. The new layout's other placeholders are added empty; fill or delete them. To bring slides onto a template or brand, follow [Bring existing slides onto a template](template-following.md#bring-existing-slides-onto-a-template).

Start from [edit-example.md](../examples/edit-example.md). Each execution must reopen the original upload so visual iterations do not accumulate earlier attempts.

Check every requested operation against what python-pptx can do before writing mutations. If any portion is unsupported, do not mutate or save the deck; report the unsupported portion to the user and continue only if they explicitly accept partial completion. This is a preflight decision, not an error to catch inside the authoring script.

Narrowing a request is partial completion, for example restyling one column for "the numbers" or recolouring one element for "all colours". When python-pptx forces the narrowing, apply the rule above; otherwise cover the full scope; if you cannot, ask with `ask_user_question` before mutating.
