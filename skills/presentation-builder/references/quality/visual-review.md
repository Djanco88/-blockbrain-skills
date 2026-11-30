# Visual review

A visual review gathers concrete observations; it is not a verdict. From those observations, decide whether to accept, revise, or mark the slide unverifiable. A generated preview, successful render, file listing, generic “looks good,” or bare `PASS` is not visual acceptance. A stylistic preference or theoretical risk is not a defect unless the rendered pixels show a material problem.

Look at each preview only as [Preview inspection](preview-inspection.md) describes. It also sets the per-response budget, batching, and retries.

## Scope and budget

- In-scope slides are the slides you created or changed. In Edit and Template following, untouched source slides need no acceptance: report visible pre-existing issues to the user instead of fixing them, and do not let them block saving.
- Render only after `render-pptx.mjs --check` is clean, or its only warnings are ones you will name in the reply, and only affected slides: in-scope slides plus any slide whose layout or shared styling changed. Review every preview from that render; do not sample representative slides.
- There is no separate final render: each slide's last render is its final render. A slide accepted earlier stays accepted while its content and geometry are unchanged, so after a correction render and inspect only the slides it changed.
- Count the in-scope slides and plan the iterations and retries within the preview-inspection budget.

## Classify each slide

Classify each batch of previews before inspecting the next, retaining one compact classification and the actionable evidence for each slide:

- `revise`: the observations identify a concrete visible defect or a material composition weakness supported by visible evidence;
- `accepted`: the review names the riskiest region, gives concrete evidence for the requested checks, and identifies no actionable issue;
- `unverifiable`: the inspection fails, is truncated or incomplete, returns a bare verdict, gives generic reassurance such as “none detected,” contradicts programmatic evidence, or cannot resolve a suspicious region.

For an unverifiable result, follow the retry rule in [Preview inspection](preview-inspection.md).

When preview inspection is unavailable or its budget is exhausted, do not loop. Keep unreviewed or unresolved slides `unverifiable`, retain the authoring script and current previews for resuming review, and report which slides still need review. Do not mark them accepted because their script checks pass or they reuse an accepted layout; whether to save is decided by [Save and delivery](save-and-delivery.md).

Language such as “might,” “could,” or “risks” does not justify revision without visible evidence in the current render. Record optional aesthetic preferences separately; they block delivery only when they materially reduce legibility, hierarchy, alignment, or comprehension.

Shape positions read from the file do not prove that rendered text fits or is unobstructed: python-pptx does not measure text, outlines extend beyond shape frames, and drawing order can cover content. Inspect the reported pixels.

When the review asserts a currently visible defect and you disagree, inspect
that exact region once more, without assuming the conclusion, before
classifying the slide. If the focused review confirms the defect, revise it; if it finds no
visible evidence, record the first report as unconfirmed. Intent or the
planned composition is not a reason to skip this follow-up.

## Clean up each render

After the current render has been fully reviewed, delete the output directory you passed to `render-pptx.mjs` for that render. Do this before another render or the final delivery so preview PNGs do not accumulate in the persisted filesystem. Remove only that exact render directory; keep the authoring script and presentation output. Use a new output directory name for each render, and do not create another preview directory after the final review.

Do not postpone cleanup until the end of the task. Once accumulated files exceed the filesystem snapshot limit, later commands—including cleanup commands—may fail before their changes can be synchronized.

## Visible defects and composition

Every slide review must cover both mechanical defects and composition quality. Look for clipping, text escaping its container, unintended overlap, weak contrast, inconsistent alignment or spacing, broken connectors, bad image crops, collisions with footers or slide edges, weak hierarchy, awkward empty space, tiny secondary content, repeated UI-card layouts, and decoration that materially distracts from the message.

For `pptx_diagrams` diagrams, also check that arrows do not cross each other or pass through boxes, that each arrowhead touches the intended box, that every label is readable inside its shape, and that no arrow label covers a box. Fix these by editing the D2 (direction, order, fewer nodes or labels) and redrawing, never by moving the shapes by hand.

Background geometry may cross behind content. Revise it only when it reduces legibility, competes with the primary hierarchy, or creates a misleading structural relationship such as a second divider. Do not reject a treatment merely because its frame intersects a content frame.

After reviewing the slides, compare the composition observations for consistency, pacing, density, and silhouette variety. Use a whole-deck overview when one is available, but never replace per-slide coverage with a sample of two or three slides.

Previews substitute fonts as described in the [design system contract](../design/design-system-contract.md), so their metrics may differ from PowerPoint. Treat text that wraps unexpectedly or crosses its container's edge as a failure and fix it as the overflow rule in [Invariants](../../SKILL.md#invariants) says. Leave visible slack where a template font was substituted.

A visual review cannot override a failed script assertion, render error, or another directly observable defect.

Following a planned composition is not evidence that the slide is visually acceptable. If the review identifies a weakness such as purposeless geometry, awkward whitespace, or weak hierarchy, adjust the layout, choose another composition, or compose that slide differently.

## Revise

Make one targeted correction per identified issue in the script and rerun it from the original input with `--check` until clean. Then render and reinspect only the slides the correction changed, plus any other slide whose layout or shared styling changed.

Inspect previews only for visible properties in the current render. Do not use OCR or preview inspection to decide whether exact text changed, a requested style or colour was applied, an element kept its identity, or unseen content was preserved; verify these through python-pptx inspection of the saved deck.

Allow at most three corrective cycles for the same visual defect after the initial preview. If it remains, describe the limitation and ask whether to save the current version or leave it unsaved.
