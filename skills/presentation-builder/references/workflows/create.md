# Create

Use this workflow when no reusable PPTX template was supplied.

Treat the presentation as a visual communication artifact, not a collection of text boxes. Follow `understand → plan → compose → render → inspect → revise`.

## Understand

Before drawing slides, establish:

- the audience and purpose;
- the single message the deck should leave behind;
- the requested slide count, tone, visual direction, and constraints;
- which ideas need a visual explanation rather than prose.

Do not author slides while their meaning is still unresolved.

For a general explanatory or comparison request, proceed with reasonable,
non-personalized assumptions and research factual claims when tools are
available. Do not interrupt merely to ask for preferences that can be chosen
reversibly from the brief.

Before planning a factual comparison, research every number, ranking, legal or
employment entitlement, and directional claim such as "higher," "lower," or
"safer." Retain its source in the plan's evidence field. If a claim cannot be
supported, remove it or present the dimension neutrally; do not invent values
or pseudo-quantitative scores. The number rule in
[Invariants](../../SKILL.md#invariants) applies to every deck.

For a personal recommendation, ask one concise combined question when the
answer would materially change with the user's career, household, budget,
constraints, or priorities. Never silently turn a general overview into advice
tailored to facts the user did not provide.

## Plan

1. Establish the audience, purpose, delivery context, approximate slide count, and design direction. Ask only when a missing answer would materially change the deck. Without a template, visual reference, or explicit visual direction, the design direction is the [House style](#house-style) below.
2. Classify the input as a topic, a source document, or a page-by-page outline. Preserve a supplied outline; for a source document, distill rather than copy it page by page.
3. Before authoring, write one compact row per slide containing its audience takeaway, evidence and source, composition, optional treatment, and transition. Then read [Narrative and reader tasks](../planning/narrative-and-reader-tasks.md) for the freeze and hierarchy rules.
4. Check the complete plan against every explicit part of the request. For a pros-and-cons comparison, cover meaningful advantages and disadvantages for every alternative, and remove slides that repeat the same reader task or evidence.
5. Read [Semantic slide patterns](../planning/slide-archetypes.md), then choose the pattern that communicates each slide's message. For a hero opening, use the [hero chooser](../design/compositions.md#hero-chooser) and record the variant and its content-based reason in the opening's composition field. Consider image variants when a suitable uploaded or generated image is available. Vary adjacent silhouettes when the content allows it.
6. When using uploaded or generated images, read [Asset selection](../planning/asset-selection.md) and inspect those assets before layout. Skip it for an intentionally non-image deck.
7. Read [Design principles](../design/principles.md) and [Design system contract](../design/design-system-contract.md). Use the user's explicit direction or one suitable starter system, and read only that system's linked reference.
8. Select each slide's composition from [Slide compositions](../design/compositions.md), or record why the slide needs a custom one.

## House style

Apply these defaults to a new deck when the user supplied no template, visual reference, or explicit visual direction. A brand the deck is about replaces the colors below. The starter system decides composition and density; this section decides the look.

- **Base colors:** background `FBFBF8`, surface `F5F4EF`, text `171722`, muted text `6F6F84`, hairlines `DCDCE8`. For the few slides that mark a turn in the story, such as the opening, a section break, or the closing, invert to background `171722`, text `FBFBF8`, muted text `B8B8CC`, hairlines `343446`.
- **Accent:** choose one saturated accent that fits the subject and use it once per slide: the key number, the active stage, the highlighted bar, or one color block. Everything else stays in text and muted colors. Use the accent for fills, marks, and type of 28 pt or more. For ordered stages and sequential data, step from a light to a strong tint of the accent.
- **Type:** Inter for titles and body. Titles in sentence case, regular or bold (only these Inter weights are bundled and embedded), with size carrying the hierarchy. Source Code Pro at 9–12 pt in muted text for small metadata only: slide index (`01`), eyebrow labels, sources, axis and data labels, legends, and the unit beside a large number. Fill eyebrows, subtitles, and metadata from the user's material only: the topic, a section name, or a fact it states, such as a date or count it gives; leave a line out when the material has nothing for it. Set titles and large numbers tight: letter spacing −1% of the font size from 32 pt and −2% from 54 pt (the run's `a:rPr` `spc` attribute, in hundredths of a point; −2% of 60 pt is `spc="-120"`), with `line_spacing` 1.0 from 54 pt.
- **Geometry:** square corners on every block, panel, swatch, and marker (`MSO_SHAPE.RECTANGLE`). Structure slides on a modular grid of 0.75 pt hairlines that separate regions, rows, and columns in place of card outlines and shadows; a small `+` tick may mark a few intersections of that grid; it marks the grid, so it counts as structure, not decoration. Use small squares as the base mark: square bullets and legend swatches, waffle grids for proportions, stepped bars for progress. Use a rectangle anchored to the grid for any background treatment, or none.
- **Charts:** flat marks, hairline axes and gridlines or none, and values labeled directly in Source Code Pro. Draw each bar as a light tint of its color with a thin darker edge of the same hue: a cap at the value end when bars are shapes, a 0.75 pt outline on native chart bars. Square corners. Set labels on a bar in the darkest shade of its hue. The accent marks the series or bar that carries the point; draw the rest in warm neutrals, `EBE9E0` with a `ABAAA1` edge, rather than grey.
- **Tables:** keep tabular data in a native table (`shapes.add_table`), never a grid of shapes or text boxes. Style its cells with the rules above: hairline rules between rows, no fills except one accent row or cell, labels and numbers in Source Code Pro.

## Compose

- Create the presentation at `13.333 × 7.5` inches (16:9) with an explicit theme when the user did not supply a size or theme: set the slide size before adding slides and set the theme fonts and accent colors as shown in [python-pptx authoring](../python-pptx.md#theme-fonts-and-colors).
- `Presentation()` starts with no slides. Add exactly the requested slides, usually on the `Blank` layout, then assert the requested count.
- Build the primary visual structure first, then add the headline, supporting information, and secondary annotations.
- Prefer assertion-style slide titles, a clear evidence hierarchy, and a few purposeful elements.
- Use the theme's colors and fonts when possible so authored content remains coherent.
- Add only uploaded or generated PNG/JPEG images, or local copies and crops derived from them.
- Choose copy for the message; visible text has no character-count cap.
- Size each text frame for its copy at the planned font size, keep regions intended to be separate apart, and keep every shape inside the slide. If `--check` or the render shows text crossing its frame or colliding with other content, move or reframe that content, or split it across slides; do not shrink typography below the planned sizes.
- When the user asks for a template to fill in, with placeholders or blank slots for their own content, make each slot a real placeholder that prompts for its content, as [Fill-in templates](../python-pptx.md#fill-in-templates) describes, instead of text the user must find and replace.

Read [create-example.md](../examples/create-example.md) when an end-to-end creation skeleton is useful. Supply colors and fonts from the user's brand or visual direction, or from [House style](#house-style) when there is none, and author the opening selected in the plan; the example supplies neither a default palette nor a hero preset.

## Render, inspect, revise

After composing, check the saved deck as described in [python-pptx authoring](../python-pptx.md#check-the-saved-deck) and fix every `--check` warning, then follow [Visual review](../quality/visual-review.md) and [Save and delivery](../quality/save-and-delivery.md). Visual review judges text fit, composition, hierarchy, spacing, contrast, and imagery. Fix weaknesses, then check and render again only the slides you changed before delivering.
