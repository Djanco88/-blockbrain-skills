---
name: "presentation-builder"
description: "Create, edit, or restructure native PPTX presentations only in Vibe's upgraded sandbox, including template-following and style-transfer workflows with programmatic and visual verification. Use for any new slide deck (slides, deck, pitch deck, presentation, PowerPoint/PPT, or .pptx), or when the user asks for Vibe Slides by name."
---
# Presentation Builder

Create or edit a native `.pptx` while keeping the PPTX package authoritative.

## Execution environment

This skill works only in Vibe's upgraded sandbox environment, which supplies python-pptx, the preview renderer, fonts, and the Canvas filesystem. If that environment is unavailable, report the limitation; do not attempt to run the skill on the user's local machine.

Unless the execution environment is already upgraded, call the top-level `upgrade_execution_environment` tool before the first Python or Node command and wait for success. Then use the sandbox's filesystem and bash tools to write and execute Python scripts.

| Context                                                           | Entry point                                                                                                             |
| ----------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| python-pptx `.py` file executed through bash                      | An ordinary top-level script; let exceptions propagate so the command exits nonzero.                                    |
| `run_typescript` for tool orchestration, including image analysis | Define `async function main()` and return results; **never call `main()` yourself**. The tool invokes it automatically. |

Write each deck script to a `.py` file, then compile it, run it with the bundled Python packages activated, and check the saved deck's layout, all in one command:

```bash
. /home/user/skills/presentation-builder/activate.sh && python -m py_compile /home/user/tool-results/presentation-builder/<run>/deck.py && python /home/user/tool-results/presentation-builder/<run>/deck.py && node /home/user/skills/presentation-builder/render-pptx.mjs /home/user/tool-results/presentation-builder/<run>/deck.pptx --check
```

Never spend a separate tool call on `py_compile`. To change `deck.py`, edit the file with the file edit tool, not with a heredoc or a patch script.

**Every Python command starts with `. /home/user/skills/presentation-builder/activate.sh &&` in the same bash command**, including one-line checks (`python -c`) and heredocs (`python - <<EOF`). Bare `python` and `python3` do not have python-pptx, environment changes do not persist across tool calls, and package installation (`pip install`) is disabled.

`--check` renders no images. It prints the layout warnings, or one line saying there are none: text hidden under an element drawn above it; text that runs into other text; text, or a table that grows to fit its text, that leaves its frame into another element, out of its shape, or past the slide edge; and text too faint to read against the plain colour behind it. Add `--slides 2,5` to check only some 1-based slide numbers. When editing an upload, add `--original /home/user/uploads/<file>.pptx`; warnings the upload already had on unchanged text are then only counted.

Fix every layout warning on a slide you created or changed by moving, resizing, or reflowing the content you added or changed, or, for faint text, by changing its colour or the fill behind it, then rebuild and check again with the same command. A warning stays a defect even when the preview looks fine; if one cannot be fixed without breaking the request, name it in the reply.

Once the check is clean, or its only warnings are ones you will name in the reply, render the deck to one PNG per slide for visual review:

```bash
node /home/user/skills/presentation-builder/render-pptx.mjs /home/user/tool-results/presentation-builder/<run>/deck.pptx /home/user/tool-results/presentation-builder/<run>/previews-1
```

It renders every slide by default. To render only some, add their 1-based slide numbers, either as a third argument (`2,5`) or as `--slides 2,5`, and pass `--original` as for `--check`. It prints one PNG path per line, then the same layout warnings.

Run every script and render command with `timeout_seconds: 300`. Invoke them directly. Do not pipe or redirect their output through `tail`, `head`, `grep`, or another command; a pipeline can hide the exit status.

## Choose one workflow

- Existing slides must follow, match, or comply with a template, brand, or branding guidelines, including the deck's own template (its masters and layouts, not its slides' current look): read [Bring existing slides onto a template](references/workflows/template-following.md#bring-existing-slides-onto-a-template).
- New slides take an uploaded PPTX's layouts or style: read [Template following](references/workflows/template-following.md).
- An existing PPTX needs bounded changes to its current slides, including switching a slide to another of its layouts: read [Edit](references/workflows/edit.md).
- A screenshot, PDF, webpage, or other non-PPTX reference supplies visual direction: read [Style transfer](references/workflows/style-transfer.md).
- No reusable source or visual reference: read [Create](references/workflows/create.md).

Read the first matching workflow above before writing code. It remains the primary workflow even when it reuses guidance from another reference. Read only references required by that workflow or the steps below.

## Other presentation formats

This skill builds only PPTX. The sandbox has no LibreOffice or other office suite, package installs are blocked, and the preview renderer reads only PPTX, so nothing here can convert to, render, or check another format. When the user asks for the deck as ODP or for LibreOffice Impress, Keynote, or Google Slides, tell them the PPTX opens natively there; in Impress, File > Open, then File > Save As with the ODF Presentation (`.odp`) type keeps an ODP copy. Deliver or point to the PPTX. Do not look for a converter, install one, or write an ODP by hand: a hand-built `.odp` could not be rendered or checked here, so say that instead.

## Author with python-pptx

Read [python-pptx authoring](references/python-pptx.md) before writing the first script. It covers slide size and units, text, theme fonts and colors, shapes, images, native charts and tables, diagrams, editing an uploaded deck, slide operations, template layouts and placeholders, fill-in templates, and known pitfalls.

Draw flow, architecture, pipeline, tree, state machine, schema, class, and sequence diagrams with the bundled `pptx_diagrams` helper, as [Diagrams](references/python-pptx.md#diagrams) describes. D2 is for graphs, where the arrows between boxes are the content and placing them is the hard part. When the arrangement itself carries the meaning (a cycle, hub and spokes, a timeline, a 2×2 matrix, a funnel, a pyramid, a Venn, chevron steps, or an illustrated layout with icons), build it from native shapes instead, as [Shapes and lines](references/python-pptx.md#shapes-and-lines) describes. In a graph diagram, never place the boxes and connectors by hand. Use only `add_diagram` and `read_diagram`. To change a diagram already on a slide (shapes named `dg:<id>:…`), read its D2 with `read_diagram`, edit that D2, and redraw it with `add_diagram(..., keep_positions=True)`; never rewrite it from memory.

For new 13.333 × 7.5 inch decks without a reusable PPTX template, read [Slide compositions](references/design/compositions.md) and choose a composition for each slide in the plan.

## Invariants

- The sandbox provides python-pptx, lxml, Pillow, and XlsxWriter plus the Python standard library, and the skill's `slide_ops` module for adding, duplicating, moving, and deleting slides, `template_ops` module for building slides from a template's layouts and turning text boxes into prompting placeholders, and `deck_checks` module for checking a saved deck; activate them as shown above. Every python-pptx save to a `.pptx` file also embeds the bundled open fonts its text uses, such as Inter; do not embed fonts yourself. Do not try to install anything.
- Read and change the deck through python-pptx. When it has no API for an element, edit that element's XML through python-pptx's lxml tree (`shape._element`, `slide._element`, a part's `_element`) in the same script, as a last resort. Never unzip the package or edit its XML with shell tools.
- Write every authoring script as a `.py` file under `/home/user/tool-results/presentation-builder/<run>/`. Do not run deck code through `python -c` or by piping source into Python.
- Each run must be deterministic: build from the original input (or from nothing, for a new deck) and save to a working file under the same run directory. Never overwrite an upload.
- Do not inspect or search `runtime/library/.bundled`; use the documented commands.
- After saving, call `check_deck(path, slides=..., texts=...)` from `deck_checks` in the same script. It reopens the saved file, checks the slide count and the requested text, prints the saved path and slide count, and returns the reopened deck for any further checks. Do not hand-check overflow or overlap; `--check` covers those. It does not check that every shape lies on the slide, nor that shapes you did not mean to move kept their place: assert those yourself.
- Treat slide indexes, shape IDs, names, and text read from the file as evidence of what changed. For each requested edit to existing content, assert that the selection of its targets matches at least one shape on every targeted slide; on a slide with no match, select the shape another way or report that slide as unchanged. After the edit, find each target again in the deck `check_deck` returns by slide index and `shape_id`, and check the changed value (see [Check the saved deck](references/python-pptx.md#check-the-saved-deck)). Use visual review only for visible quality, never as proof that a requested change was applied.
- Preserve masters, layouts, themes, unsupported elements, relationships, notes, and media unless the requested operation explicitly changes them.
- Add slide transitions and builds only when the user asks for motion, and keep it restrained so it supports the content rather than competing with it: unless the user asks for more, most slides need only the transition, and each build reveals a whole idea. Write them with the skill's `animation_ops` module and check them with `describe_builds`, as [Transitions and builds](references/python-pptx.md#transitions-and-builds) describes.
- Speaker notes are what the presenter says, not slide text. When the user asks for speaker notes, a presenter script, or talking points to say while presenting, set each slide's `slide.notes_slide.notes_text_frame.text`, one line per paragraph, instead of adding them to the slide. To read notes, check `slide.has_notes_slide` first: `slide.notes_slide` creates them.
- Change only the targeted text and shapes. Never overwrite, shorten, or move neighbouring content to make room; put new content in its own shape or in an empty placeholder meant for it.
- Keep every shape you add or move fully inside the slide: `left >= 0`, `top >= 0`, `left + width <= slide_width`, and `top + height <= slide_height`. python-pptx does not crop shapes at the slide edge, so a shape past it stays off-slide; use a smaller shape, a partial shape, or a cropped picture instead.
- Source new image assets only as [Asset selection](references/planning/asset-selection.md) allows; do not search for or download images.
- Never flatten an editable deck into slide images, invent a remote image path, or claim success before the render review and save have succeeded.
- The preview renderer is approximate. If a preview disagrees with the saved file (a missing background, a black slide, an ignored rotation), treat it as a preview limitation: verify that element through python-pptx or the slide XML, mark the slide `unverifiable`, and move on. Never probe the renderer, and never rewrite image pixels to work around it; for example, rotate with `shape.rotation`.
- Text that wraps unexpectedly or crosses its frame's edge is a defect. Never cut the user's existing copy to fit unless the request asked to shorten or condense: enlarge its frame or choose a layout with a larger placeholder, or if a requested font size or slide count prevents that, use `ask_user_question` with options (more slides, a smaller font size, or condensing). For text you wrote, shorten it or enlarge its frame, keeping the planned font size. The preview substitutes fonts it does not have (see [Design system contract](references/design/design-system-contract.md)), so leave visible slack in every frame that uses such a font.
- Keep the user's existing words unless the request asks to edit content. Writing rules from the user's knowledge or memory, such as spelling out acronyms or adding a confidentiality label, apply to text you write; for existing copy, offer them in the reply.
- Every factual number on a slide comes from the user's data or a cited source, or is derived from them with a valid formula and units. Keep each statistic's population and definition. If the data cannot support a requested metric, say so instead of approximating it. Label values the user asked to be illustrative as illustrative.
- Report only what the render, saved file, and visual review showed, scoped to that evidence (for example, "looks right in our preview; not checked in PowerPoint or Keynote"). Claim a requested change only when python-pptx inspection of the saved deck and the pre-delivery check in [Save and delivery](references/quality/save-and-delivery.md) confirm it. Do not call text fitted, a slide clean, or the deck verified beyond that evidence.
- In the reply, name any slides not reviewed, any remaining limitations, such as substituted fonts, and any requested image that was not added, with the reason.
- Preserve the requested output format. A failed PPTX build does not authorize a Marp, Markdown, HTML, or PDF substitute. Follow [Save and delivery](references/quality/save-and-delivery.md) when delivery is blocked.
- Tool calls emitted in one response may execute concurrently. For one filesystem path, combine all intended changes into one edit or write. When a later mutation, build, render, or save depends on an earlier filesystem change, wait for that tool result before issuing the dependent call. Parallelize independent reads or work on different paths only.

## Common lifecycle

1. Inspect the source or define the intended deck before mutating it. A requested slide count includes the title slide unless the user says otherwise.
2. Resolve targets and assets before authoring. Ask only when missing information materially changes the result.
3. Write a deterministic script under `/home/user/tool-results/presentation-builder/<run>/` that saves a working deck in the same directory.
4. In the same script, check the saved deck with `check_deck` and check the requested changes and preservation properties described in [python-pptx authoring](references/python-pptx.md#check-the-saved-deck). Run it with the build-and-check command above; fix, rebuild, and check again until `--check` is clean.
5. Render the slides to review with `render-pptx.mjs` and review their previews with the evidence-first process in [Visual review](references/quality/visual-review.md). Rendering, listing previews, or collecting bare verdicts is not inspection.
   Look at a preview only by calling `tools.uploads.analyze_image` from `run_typescript`, with the exact question in [Preview inspection](references/quality/preview-inspection.md). Never `read_file` a PNG.
   Read Preview inspection before reviewing the first preview; it sets the per-response budget, batching, and retries, so plan the review around it.
   For decks over 12 slides, render in batches of at most 10 slide numbers, one command per batch.
6. Delete that render's output directory after its images have been reviewed. Do not accumulate preview images across review passes.
7. Correct visible issues, rerun the same script from the original input, check until clean, then render and review only the slides changed since their last review, or every slide if shared layout, theme, or master styling changed. There is no separate final render: a slide accepted on a render of its current state stays accepted.
8. Deliver the exact working deck that passed review as a Presentation Canvas by following [Save and delivery](references/quality/save-and-delivery.md). This includes an edited upload: its result is a new deck in its own Canvas. Never publish a deck through Artifacts; the Canvas provides its download. `CANVAS.md` is front matter only, with nothing after the closing `---`:

   ```md
   ---
   name: <canvas-directory-name>
   title: "<Deck title>"
   type: presentation
   entryPoint: presentation.pptx
   ---
   ```

Give one concise progress update when work starts. Add another only for a material result, decision, or blocker; do not narrate routine tool calls.

## Completion checklist

- Check the requested slide count and order with `check_deck`. State the actual slide count in the final reply.
- Visually review every in-scope final slide and resolve reported defects; a successful script run and reused layouts do not substitute for visual acceptance. Follow the visual-review reference when a review fails or the preview-inspection budget is exhausted.
- After visual acceptance or an allowed exception in the save-and-delivery reference, deliver the reviewed working deck as a Presentation Canvas.
- Include a concise nonblank `title` in `CANVAS.md`; `name` is the stable identifier, not the display title. Follow the save-and-delivery reference for the complete Canvas format.