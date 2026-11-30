# Asset selection

Resolve assets before positioning elements around them.

- Use only PNG or JPEG images that the user uploaded or that image generation saved for new image assets. Preserve existing media in supplied presentations.
- Use the supplied local path under `/home/user/uploads/` for an upload, and the `file_path` returned by `generate_image` for a generated image. Derived copies or crops may be stored under `/home/user/tool-results/`.
- A generated file may be WEBP. Convert any generated file that is not PNG or JPEG to a PNG under `/home/user/tool-results/` with Pillow and add that copy.
- Inspect each image before layout with `tools.uploads.analyze_image({ path, question })` when available; a filename alone does not establish what it shows.
- Do not pass URLs to `add_picture()` and do not invent paths for unavailable assets.
- Do not search for or download images for presentations. A generated image without a `file_path` cannot be added: its `url` and `uri` are not files.
- Generate images only when the user explicitly asks for generated images in the deck. Generate as many as the request implies, and at most three when it gives no number. Use each one for a scene or illustration that serves its slide, never as a stand-in for evidence, such as a chart, screenshot, product, or real person.
- Generated images are 4:3 landscape (1024 × 768), narrower than a 16:9 slide. Place one in a split or half-slide region, or size and crop it to fill the slide after asking `generate_image` for a centered subject with space around it.
- Crop to fill a region for intentional framing, and fit the whole image inside its region when the complete image must remain visible.
- Supply concise, meaningful alt text for every added image.
- Without a suitable upload or a requested generated image, compose with native shapes, diagrams, charts, and text. Ask for an upload only when an image is essential to the request.

Images should provide evidence, explain a subject, or establish a deliberate scene. Do not add unrelated imagery merely to fill space.
