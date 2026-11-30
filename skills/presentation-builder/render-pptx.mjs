// Render PPTX slides to PNG previews with the product preview's renderer and
// fonts. It prints the written paths, then the layout warnings of the rendered
// slides; with --original, those the upload already had are only counted. With
// --check it renders nothing and prints only the layout warnings.
import { mkdir, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import path from "node:path";
import { parseArgs as parseCliArgs } from "node:util";

import { layoutWarnings } from "./layout-warnings.mjs";

const USAGE = `Usage: node render-pptx.mjs <deck.pptx> <output-directory> [2,5 | --slides 2,5] [--original <upload.pptx>]
       node render-pptx.mjs <deck.pptx> --check [--slides 2,5] [--original <upload.pptx>]`;

/** @param {string} message @param {number} [code] @returns {never} */
function fail(message, code = 1) {
  process.stderr.write(`${message}\n`);
  process.exit(code);
}

/** @param {unknown} error */
function errorText(error) {
  return error instanceof Error ? error.message : String(error);
}

/** @param {string | undefined} list @param {number} total @returns {number[]} */
function selectSlides(list, total) {
  if (list === undefined) {
    return Array.from({ length: total }, (_, index) => index + 1);
  }
  const numbers = list.split(",").map((item) => Number(item.trim()));
  for (const number of numbers) {
    if (!Number.isInteger(number) || number < 1 || number > total) {
      fail(
        `Slide numbers must be integers from 1 to ${total}; got "${list}".`,
        2,
      );
    }
  }
  return [...new Set(numbers)];
}

/** @param {string[]} args */
function parseOptions(args) {
  try {
    return parseCliArgs({
      args,
      allowPositionals: true,
      options: {
        slides: { type: "string", multiple: true },
        original: { type: "string", multiple: true },
        check: { type: "boolean" },
      },
      tokens: true,
    });
  } catch {
    return fail(USAGE, 2);
  }
}

/**
 * Accept the slide list positionally, as `--slides 2,5`, or as `--slides=2,5`.
 * A check takes no output directory, so its slides come only from `--slides`.
 * @param {string[]} args
 * @returns {{ deck: string, check: boolean, output: string | undefined, slides: string | undefined, original: string | undefined }}
 */
function parseArguments(args) {
  const { positionals, tokens, values } = parseOptions(args);
  const optionSlides = values.slides ?? [];
  const check = values.check === true;
  const [deck, output, positionalSlides, ...extra] = positionals;
  if (
    deck === undefined ||
    (check ? output !== undefined : output === undefined) ||
    extra.length > 0 ||
    optionSlides.length > 1 ||
    (values.original ?? []).length > 1 ||
    (positionalSlides !== undefined && optionSlides.length > 0) ||
    // `-` and `--` are not options or paths this CLI accepts.
    positionals.includes("-") ||
    tokens.some((token) => token.kind === "option-terminator")
  ) {
    fail(USAGE, 2);
  }
  return {
    deck,
    check,
    output,
    slides: optionSlides[0] ?? positionalSlides,
    original: values.original?.[0],
  };
}

const {
  deck: deckArgument,
  check,
  output: outputArgument,
  slides: slidesArgument,
  original: originalArgument,
} = parseArguments(process.argv.slice(2));

const require = createRequire(import.meta.url);
/** @type {typeof import("./runtime/library/bundles/glimpse.ts")} */
const glimpse = require("./runtime/library/.bundled/glimpse.cjs");

// Images stay in the file and are read per slide: reading the whole deck into
// memory needs several times its size. The archives stay open until the
// layout warnings, which read slides from them, are done.
/** @type {{ close(): void }[]} */
const archives = [];

/** @param {string} file */
async function readDeck(file) {
  try {
    const archive = glimpse.ZipArchive.openFile(path.resolve(file));
    archives.push(archive);
    return await glimpse.readPackageArchive(archive);
  } catch (error) {
    return fail(`Could not read ${file}: ${errorText(error)}`);
  }
}

const source = await readDeck(deckArgument);
const original =
  originalArgument === undefined ? undefined : await readDeck(originalArgument);

const slideNumbers = selectSlides(slidesArgument, source.slides.length);
if (outputArgument !== undefined) {
  await renderPreviews(outputArgument);
}

/** @param {string} output */
async function renderPreviews(output) {
  const outputDirectory = path.resolve(output);
  await mkdir(outputDirectory, { recursive: true });

  /** @type {Set<number>} */
  const written = new Set();
  // rasterizePptx hands over one PNG at a time, so a single raster is in memory.
  try {
    await glimpse.rasterizePptx(
      source,
      { logLevel: "off", slides: slideNumbers },
      async ({ slideNumber, png }) => {
        const previewPath = path.join(
          outputDirectory,
          `slide-${String(slideNumber).padStart(3, "0")}.png`,
        );
        await writeFile(previewPath, png);
        process.stdout.write(`${previewPath}\n`);
        written.add(slideNumber);
        return true;
      },
    );
  } catch (error) {
    fail(`The slides could not be rendered: ${errorText(error)}`);
  }
  const missing = slideNumbers.filter((number) => !written.has(number));
  if (missing.length > 0) {
    fail(`Slide ${missing.join(", ")} could not be rendered.`);
  }
}

// After a render the warnings are advice on top of the previews: if they
// cannot be computed, say so and keep the previews. A check fails instead.
try {
  const { fresh, existing } = await layoutWarnings(
    source,
    slideNumbers,
    original,
  );
  if (fresh.length > 0) {
    process.stdout.write(
      `Layout warnings (${fresh.length}). Fix each one on a slide you created or changed, rebuild the deck, then run --check again:\n${fresh.map((warning) => `- ${warning.message}`).join("\n")}\n`,
    );
  } else if (check) {
    process.stdout.write(
      original === undefined
        ? "No layout warnings.\n"
        : "No new layout warnings.\n",
    );
  }
  if (existing.length > 0) {
    process.stdout.write(
      `${existing.length} layout warning(s) were already in the original deck; leave them unless the request asks to fix them.\n`,
    );
  }
} catch (error) {
  process.stderr.write(
    `The layout warnings could not be computed: ${errorText(error)}\n`,
  );
  if (check) process.exitCode = 1;
} finally {
  for (const archive of archives) {
    archive.close();
  }
}
