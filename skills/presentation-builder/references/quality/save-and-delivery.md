# Save and delivery

Deliver the deck only after the script's checks pass and every in-scope slide in the final render has an evidence-based visual review classified as `accepted`, as scoped in [Visual review](visual-review.md). A generated preview, successful render, file listing, script assertion, or bare review verdict is not visual acceptance. Do not deliver while an in-scope slide is `revise` or `unverifiable`, except:

- [preview inspection](preview-inspection.md) is unavailable or its budget is exhausted: deliver after the script's checks pass and the render succeeds, and tell the user which slides were not visually reviewed;
- a defect remains after three corrective cycles: save only if the user explicitly accepts the described limitation.

If review cannot finish, follow [Visual review](visual-review.md#classify-each-slide) and report the outstanding slides. Distinguish successful script checks from completed visual review; disclosing a review gap does not make a slide accepted.

If a PPTX build or its checks remain blocked, report the failure and retain the authoring script for recovery. Do not publish a Marp/Markdown (`type: slides`), HTML, or PDF substitute unless the user explicitly approves changing the requested format. A successfully published substitute is not a successful PPTX delivery.

Before delivering, confirm from the script's checks on the reviewed working deck that the requested edits are present and nothing else changed: slide count and order, each changed shape's text, formatting, position, and size, and the untouched slides' text compared with the original. Check notes, charts, tables, and images the request changed by reading them from that deck with python-pptx. If a requested edit is missing, it was not applied: report it as not done, or correct it and repeat render and review.

After deleting the accepted render's preview directory, copy the exact working deck that passed review to its destination with `cp`; do not rebuild it, because a new build would not be the deck that was reviewed. Do not render again after this copy. Do not turn a failed script run, failed check, or failed copy into a successful result.

Deliver every deck as a Presentation Canvas, including an edited upload, and never through Artifacts. For a Presentation Canvas:

- save the final deck to `/home/user/canvases/<name>/presentation.pptx` by copying the reviewed working deck there;
- keep scripts and any required intermediate files under `/home/user/tool-results/presentation-builder/`; delete reviewed preview directories as required by [Visual review](visual-review.md);
- keep only `CANVAS.md` and `presentation.pptx` in the Canvas directory;
- include a `name` matching the Canvas directory, a concise nonblank `title` for the user-visible deck name, `type: presentation`, and `entryPoint: presentation.pptx` in `CANVAS.md`, with an empty body. `name` is the stable identifier; it does not supply the display title;
- write or update `CANVAS.md` only after the final PPTX has saved successfully.

`CANVAS.md` is YAML front matter between `---` lines with nothing after it. Quote a title that contains a colon, `#`, or leading punctuation:

```md
---
name: quarterly-review
title: "Quarterly Review: FY26 Results"
type: presentation
entryPoint: presentation.pptx
---
```

When editing an existing Canvas, preserve its stable name and path, and keep its existing nonblank title unless the user requests a rename. Supply a meaningful title if it is missing. A filesystem write does not itself create a user-visible download; use the Canvas export/download control for download requests.

Finish, save, and verify the Canvas before any connector call that posts, sends, or shares the deck or its content; such calls can pause for confirmation before the Canvas reaches the user.
