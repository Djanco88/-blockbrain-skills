# Preview inspection

The only way to look at a preview is the `run_typescript` tool calling `tools.uploads.analyze_image({ path, question })` with a PNG path that `render-pptx.mjs` printed; read its `analysis` field. Do not open PNGs with `read_file`, `fetch()`, or any other function. Pass this exact `question` for every preview:

```text
Act as a neutral slide reviewer. Report observations, not a PASS/FAIL verdict, using at most four concise bullets.

Report only defects that are actually visible in this image, with their location and evidence. Check text containment and overlap, slide-edge and footer collisions, legibility and contrast, alignment and spacing, connectors or image crops, and composition and hierarchy.

Do not report a hypothetical risk, future display or print concern, or personal stylistic preference as a defect. If you find no actionable visible defect, say so and name the riskiest region plus what you checked there in one bullet.
```

Never ask leading yes/no questions. Image analysis is a fallible visual critic, not a verdict engine. Ask it for concrete observations, then classify them as described in [Visual review](visual-review.md#classify-each-slide).

## Budget

- `tools.uploads.analyze_image` allows 20 vision calls per response, including retries. Count the in-scope slides and plan the iterations and retries within that budget.
- If the function is unavailable or reports that its limit is reached, do not loop. Saving then follows [Save and delivery](save-and-delivery.md).
- If the tool reports an exhausted quota, stop image-analysis calls for the rest of the response. A new `run_typescript` call or render does not reset it. Handle the slides that remain as [Visual review](visual-review.md#classify-each-slide) says.

## Analyze previews

Run the review with the `run_typescript` tool. Its `tools` global does not exist in Python scripts or other bash commands. Process previews in batches of up to six so each call stays within its 60-second limit, analyze the images sequentially within each batch so one failed or replayed call does not duplicate an entire burst, and classify each batch once before the next.

Use the returned `analysis` field. Do not probe for `text`, wrap the whole response under a misleading `text` key, or confuse `success: true` with a quality result.

Submit the following block to `run_typescript`. Define `main` without calling it: the tool invokes it automatically. Adding `main()` or `await main()` would run the review twice and consume the image-analysis quota twice.

```ts
async function main() {
  // Copy the next batch of at most six paths printed by render-pptx.mjs.
  const previews = [
    {
      slide: 1,
      path: "/home/user/tool-results/presentation-builder/<run>/previews-1/slide-001.png",
    },
    {
      slide: 2,
      path: "/home/user/tool-results/presentation-builder/<run>/previews-1/slide-002.png",
    },
  ];
  const reviews = [];
  for (const { path, slide } of previews) {
    const result = await tools.uploads.analyze_image({
      path,
      question: `Act as a neutral slide reviewer. Report observations, not a PASS/FAIL verdict, using at most four concise bullets.

Report only defects that are actually visible in this image, with their location and evidence. Check text containment and overlap, slide-edge and footer collisions, legibility and contrast, alignment and spacing, connectors or image crops, and composition and hierarchy.

Do not report a hypothetical risk, future display or print concern, or personal stylistic preference as a defect. If you find no actionable visible defect, say so and name the riskiest region plus what you checked there in one bullet.`,
    });
    reviews.push(
      result.success
        ? { slide, observations: result.analysis }
        : { slide, error: result.error },
    );
  }
  return reviews;
}
```

## Retry

For an unverifiable result other than an exhausted quota, retry once, for that slide alone, with a narrower neutral question about the unresolved region. Do not tell the vision model the desired conclusion or ask leading questions such as “Are the four cards evenly aligned?” Describe only observable context needed to locate the region.

When you dispute a reported defect, the follow-up that [Visual review](visual-review.md#classify-each-slide) requires is one such narrow, neutral question about that exact region.
