# Slide compositions

These are layout ideas for planning newly created 13.333 × 7.5 inch decks, not built-in functions: you build each one yourself from native python-pptx shapes, text boxes, pictures, charts, tables, and `pptx_diagrams` diagrams, as described in [python-pptx authoring](../python-pptx.md). They leave narrative, content, theme, and pattern selection to the author. Do not apply them to template-following or bounded-edit workflows.

Take colors and fonts from the supplied brand or reference when there is one; otherwise from [House style](../workflows/create.md#house-style). Do not copy a sample palette.

## Slide compositions

- `hero`: choose an opening structure with the hero chooser below; resolve any required visual assets before authoring.
- `split layout`: two ideas or states compared across a strong central divider.
- `process flow`: two to five ordered stages on one continuous track, drawn with [`pptx_diagrams`](../python-pptx.md#diagrams), not Unicode arrows.
- `boundary diagram`: two to four components inside one explicit system or trust boundary, with external input and output labels, drawn with [`pptx_diagrams`](../python-pptx.md#diagrams) as a container.
- `checklist grid`: three to six checks, using two columns when needed to protect the footer and keep rows readable. Use either a meaningful marker shape for every item or a plain dot for every item; never mix the two treatments within one grid.
- `paired metrics`: two like-for-like measures with equal geometry and optional emphasis on one side. Use it when the values themselves are the evidence.
- `trade-off rail`: three to six criteria positioned between two named alternatives. Use it for directional trade-offs, not for scores with an objective zero point.
- `comparison matrix`: three to six aligned factors across two alternatives, with optional per-row emphasis. Use it when the audience needs to scan several concrete differences.

Give each slide one composition, with its own background, title hierarchy, and optional footer.

Comparison compositions encode structure, not a recommendation. Emphasize a side only when it has a meaningful advantage. On a trade-off rail, place each criterion at the fraction of the way from the left alternative to the right one that the evidence supports; use the midpoint when it is balanced.

## Reusable elements

- `feature card`: one bounded supporting concept. Cards are not a default slide layout.
- `terminal panel`: a short command or output excerpt in a dark shell surface. Use it for execution, logs, and command-line interaction.
- `code panel`: a short source excerpt in a light editor surface, optionally with line numbers and highlighted lines. Use it for code, configuration, and API examples.
- `callout strip`: a concise conclusion or constraint.
- `footer`: a quiet line for source, date, or section, kept clear of the content area.

Keep each element's content inside its region and above the footer, and every shape, including decoration, inside the slide.

Use a meaningful marker shape or symbol only when it improves recognition or reduces textual labeling. Do not decorate every heading or card. Keep the marker treatment consistent within a slide.

Keep terminal and code excerpts short enough to remain comfortably readable, in a monospace font.

## Visual treatments

Use these as composable planning terms, not modes. During planning,
actively consider a treatment for selected narrative focal points such as the
opening, a section transition, a major finding, or the closing. Treatments stay
optional: use one when it materially strengthens focus, hierarchy, or pacing,
and choose `none` deliberately when the composition or evidence already gives
the slide enough visual character. A composition describes where content goes;
a treatment describes how the canvas feels. Keep the deck coherent through
typography, spacing, and color semantics instead of applying decoration
mechanically.

When repeating a composition for comparability, preserve its alignment and vary the visual anchor only when that variation helps the narrative. Judge the combined visual weight of the composition's native accents and any added treatments instead of counting decorative elements.

- **Opacity splash:** oversized translucent geometry behind a focal area.
  Consider it when a focal slide has useful negative space and needs depth or
  emphasis without another content container.
- **Color block or split canvas:** one strong region that establishes contrast or separates two ideas.
- **Full-bleed visual:** an image carries the canvas while copy occupies a deliberately quiet region.
- **Editorial frame:** large typography, thin structural rules, and purposeful negative space.
- **Oversized type or number-first:** one word, statement, or metric acts as the primary visual object.
- **Floating or layered cards:** a small number of related surfaces overlap when depth clarifies grouping; do not turn every slide into cards.
- **Monochrome plus accent:** neutral content with one meaningful accent color.
- **Soft geometry:** restrained circles or rounded forms that support the focal point.
- **Technical geometry:** grids, nodes, boundaries, and thin connectors for engineering material.
- **Diagram canvas:** the relationships between labeled objects provide the visual structure.

Use opacity splashes selectively on focal slides, anchored to an intentional edge, corner, or area of useful negative space. Leave them out when the content already provides enough visual structure; do not add one to every slide or scatter them to fill gaps. A splash may extend behind text if it remains subordinate, preserves contrast, and does not introduce distracting contours through the reading area. Usually stay around `0.05–0.14` opacity. Build one from a native shape with a translucent fill and no outline, and add it before the content so it stays behind it. Keep it inside the slide: anchor it flush against an edge or corner rather than pushing it past the edge.

Vary shape or placement only when it improves the composition or narrative; omit a treatment rather than changing it just for variety.

## Hero chooser

Choose the opening's focal point from the message, then select its composition. These sketches show content placement, not a prescribed palette or decoration:

```text
editorial              statement              metric
+------------------+   +------------------+   +------------------+
| TITLE            |   |                  |   | VALUE | TITLE    |
| copy             |   |    ASSERTION     |   | label | copy     |
|                  |   |       copy       |   |       |          |
+------------------+   +------------------+   +------------------+

media-split            full-bleed             framed-canvas
+------------------+   +------------------+   +------------------+
| TITLE  |         |   | COPY PANEL| IMAGE|   | +--------------+ |
| copy   |  IMAGE  |   | on image  |      |   | |TITLE | IMAGE | |
|        |         |   |           |      |   | +--------------+ |
+------------------+   +------------------+   +------------------+

icon
+------------------+
| TITLE     ICON   |
| copy             |
|                  |
+------------------+
```

| Variant         | Choose when the opening is driven by…                                                             |
| --------------- | ------------------------------------------------------------------------------------------------- |
| `editorial`     | A headline and supporting context, with left-aligned type and open space.                         |
| `statement`     | A short thesis, challenge, or quotation that should dominate a centered opening or section break. |
| `metric`        | One sourced number that carries the opening argument.                                             |
| `media-split`   | A subject or product image beside explanatory copy.                                               |
| `full-bleed`    | A scene or photograph with enough visual impact to carry the canvas.                              |
| `framed-canvas` | A product, screenshot, or system visual presented inside a contained surface.                     |
| `icon`          | A concept that a simple symbolic mark, drawn from native shapes, helps the audience recognize.    |

Shared copy is an optional eyebrow, the title, an optional subtitle, and an optional footer.

Select from the content before considering implementation convenience. Record the variant and a short reason in the slide plan; when more than one fits, use the brief's tone and intended visual emphasis to decide. A design-system name does not mandate the hero with the same name. Compose a different opening when none fits.

For image variants, follow [Asset selection](../planning/asset-selection.md) to use a suitable uploaded or generated PNG/JPEG with its local path and useful alt text. Without a suitable image, choose another variant. Size the picture to its region and crop it there (see [Images](../python-pptx.md#images)), or fit the whole image inside the region when the complete source must remain visible. A full-bleed image is sized exactly to the slide, not past it.

Choose any decoration independently from the variant.

## Contracts

- Visible text has no character-count cap. Author the copy, size frames for it, and check the fit in the render. When text does not fit, move or reframe the element, or split the content across slides; do not shrink typography below the system's sizes.
- Use consistent margins and a spacing unit so related elements share invisible guides.
- Leave clear gaps between regions intended to be separate, such as body content and the footer. Backgrounds, intentional overlays, and parent-child containment are not collisions.
- A composition does not check its own layout; full-slide rendering and visual review remain required.
