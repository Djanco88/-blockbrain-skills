// Layout warnings for rendered slides, all from the renderer's own model: text
// it measures as hidden under an element drawn above it; text a line runs
// through; text whose lines collide with another shape's text; text, or a table
// that grows to fit its text, that leaves its frame into another element, out
// of the shape it sits on, or past the slide edge; text that runs over the edge
// of a shape drawn under it; and slide text, in shapes or table cells, too
// faint against the plain colour behind it to read. Text the renderer does not
// measure, such as rotated or grouped text, is not checked.
import { createRequire } from "node:module";

import {
  TOLERANCE_PX,
  crossesEdge,
  inside,
  intersection,
  isLine,
  overlapsBy,
  strikeBand,
  turned,
  union,
} from "./layout-geometry.mjs";

const require = createRequire(import.meta.url);
/** @type {typeof import("./runtime/library/bundles/glimpse.ts")} */
const glimpse = require("./runtime/library/.bundled/glimpse.cjs");

/** @typedef {import("@mistral/pptx-diapo-document").PptxSourceModel} Deck */
/** @typedef {import("@mistral/pptx-diapo-document").ComputedElement} Element */
/** @typedef {{ offsetX: number, offsetY: number, scaleX: number, scaleY: number }} Mapping */
/** @typedef {import("./layout-geometry.mjs").Box} Box */
/**
 * An element in paint order. Its form says how text meets it: a straight
 * "line", a diagonal or elbow "bent" connector, whose frame is not where it
 * draws and is not checked, or an "area".
 * @typedef {{ element: Element, box: Box, unknown?: boolean }} Layer
 * @typedef {Layer & { form: "line" | "bent" | "area" }} Drawn
 */
/** @typedef {Drawn & { index: number }} Placed */
/** @typedef {Placed & { lines: readonly Box[] }} Text */
/** @typedef {{ key: string, amount: number, message: string }} Warning */
/** @typedef {import("@mistral/pptx-diapo-document").ComputedFill} Fill */
/** @typedef {import("@mistral/pptx-diapo-document").ComputedColor} Color */
/** @typedef {import("@mistral/pptx-diapo-document").ComputedBackground} Background */
/** @typedef {import("@mistral/pptx-diapo-document").ComputedTextBody} Body */
/** @typedef {import("@mistral/pptx-diapo-document").SourceTextBody} SourceBody */
/** @typedef {import("@mistral/pptx-diapo-document").RawOoxmlNode} RawNode */
/** @typedef {[number, number, number]} Rgb */
/** @typedef {{ text: Rgb, behind: Rgb, ratio: number, needed: number }} Contrast */

/** @type {Mapping} */
const IDENTITY = { offsetX: 0, offsetY: 0, scaleX: 1, scaleY: 1 };
/** The share of a text frame a filled shape must hold to be its card. */
const CARD_SHARE = 0.8;
/** Letter spacing beyond this share of the font size is a unit mistake. */
const MAX_SPACING_SHARE = 0.5;
const EMU_PER_PX = 914_400 / 96;
// The renderer's size for a run without one, and its colours for a run and a
// slide background without one.
const DEFAULT_FONT_SIZE_PT = 18;
/** @type {Color} */
const BLACK = { hex: "#000000", alpha: 1 };
/** @type {Color} */
const WHITE = { hex: "#ffffff", alpha: 1 };
// A run's fills other than a solid colour, which the document model keeps raw.
const OTHER_FILLS = new Set([
  "noFill",
  "gradFill",
  "pattFill",
  "blipFill",
  "grpFill",
]);
// Contrast below which text is too faint to read: bold or large text reads at
// lower contrast than regular text. Set on real decks, not WCAG, whose 4.5:1
// flags brand oranges on white that read well in bold.
const HEAVY_CONTRAST = 2;
const REGULAR_CONTRAST = 3.5;
// A family name ending in a bold weight, which draws bold ("Inter SemiBold",
// "Arial Black").
const HEAVY_FAMILY = /[\s-](?:(?:semi|extra)[\s-]?)?(?:bold|black)$/iu;

/**
 * The warnings of the given slides, split into new ones and those the original
 * deck already had on the same slide, elements and text, no worse. python-pptx
 * keeps each slide's p:sldId id when it saves, while it renames the slide
 * parts, so the id finds a rendered slide's original; a slide the edit added
 * has a new id.
 * @param {Deck} deck
 * @param {readonly number[]} slideNumbers
 * @param {Deck | undefined} original
 * @returns {Promise<{ fresh: Warning[], existing: Warning[] }>}
 */
export async function layoutWarnings(deck, slideNumbers, original) {
  const warnings = await deckWarnings(deck, slideNumbers);
  if (original === undefined) return { fresh: warnings, existing: [] };
  const ids = new Set(
    slideNumbers.map((number) => deck.slides[number - 1]?.numericId),
  );
  const originalNumbers = original.slides.flatMap((slide, index) =>
    slide.numericId !== undefined && ids.has(slide.numericId)
      ? [index + 1]
      : [],
  );
  const before = new Map(
    (await deckWarnings(original, originalNumbers)).map((warning) => [
      warning.key,
      warning.amount,
    ]),
  );
  const existing = warnings.filter(
    (warning) => (before.get(warning.key) ?? -1) >= warning.amount,
  );
  return {
    fresh: warnings.filter((warning) => !existing.includes(warning)),
    existing,
  };
}

/**
 * The warnings of the given slides, one at a time, with the deck's fonts
 * resolved once.
 * @param {Deck} deck
 * @param {readonly number[]} slideNumbers
 * @returns {Promise<Warning[]>}
 */
async function deckWarnings(deck, slideNumbers) {
  const fonts = glimpse.fontsFor(deck);
  /** @type {Warning[]} */
  const warnings = [];
  for (const slideNumber of slideNumbers) {
    warnings.push(...(await slideWarnings(deck, slideNumber, fonts)));
  }
  return warnings;
}

/**
 * Layout warnings for one slide, from the renderer's measured text lines and
 * table heights and the computed frames of the elements in paint order, in
 * pixels at 96 per inch. Overflow or table growth into empty space is not
 * reported. A warning's key joins the
 * slide's p:sldId id, the kind, the identities of the elements, and their text.
 * @param {Deck} deck
 * @param {number} slideNumber
 * @param {ReturnType<typeof glimpse.fontsFor>} fonts the deck's fonts
 * @returns {Promise<Warning[]>}
 */
async function slideWarnings(deck, slideNumber, fonts) {
  const view = glimpse.document.createComputedView(deck, {
    slides: [slideNumber],
  });
  const slide = view.slides.find((item) => item.slideNumber === slideNumber);
  if (!slide) throw new Error(`Slide ${slideNumber} could not be computed.`);
  // A slide without a valid id never matches one in the original.
  const slideId =
    deck.slides[slideNumber - 1]?.numericId ?? `no id, slide ${slideNumber}`;
  const size = view.slideSize ?? deck.presentation.slideSize;
  const slideBox = size
    ? {
        x: 0,
        y: 0,
        w: Number(size.width) / EMU_PER_PX,
        h: Number(size.height) / EMU_PER_PX,
      }
    : null;
  // Measured against this view, the results carry its elements' own handles.
  const measurements = await glimpse.measurePptxText(deck, [slideNumber], {
    fonts,
    computed: view,
  });
  const measured = new Map(
    measurements.text.map((item) => [item.handle, item.lines]),
  );
  const tableHeights = new Map(
    measurements.tables.map((item) => [item.handle, item]),
  );
  // Drawn elements in paint order: master, layout, then slide shapes. Those
  // whose frames cannot be placed, and those kept as raw XML, only count as a
  // backdrop the contrast check cannot see through.
  const layers = paintOrder(slide.elements, IDENTITY);
  /** @type {Drawn[]} */
  const drawn = layers
    .filter((item) => !item.unknown)
    .map((item) => ({ ...item, form: formOf(item) }));
  /** The layers drawn before an element. @param {Element} element */
  const under = (element) =>
    layers.slice(
      0,
      layers.findIndex((item) => item.element === element),
    );
  /** @type {Text[]} */
  const texts = drawn.flatMap((item, index) => {
    const handle = item.element.sourceNode.handle;
    const lines = handle && measured.get(handle);
    return lines && lines.length > 0 && item.element.sourceLayer === "slide"
      ? [{ ...item, index, lines }]
      : [];
  });
  /** @type {Warning[]} */
  const found = [];
  /** @param {string[]} key @param {number} amount @param {string} message */
  const warn = (key, amount, message) =>
    found.push({
      key: [slideId, ...key].join("\u0000"),
      amount,
      message: `Slide ${slideNumber}: ${message}`,
    });
  for (const item of drawn) {
    if (item.element.sourceLayer !== "slide") continue;
    const spacing = extremeSpacing(item.element);
    if (!spacing) continue;
    const label = describe(item.element);
    warn(
      ["spacing", identity(item.element), textOf(item.element)],
      0,
      `the letter spacing in ${label} is ${spacing.points} pt per character on ${spacing.size} pt text, which collapses or scatters its letters; \`spc\` is in hundredths of a point, so -1% of a ${spacing.size} pt font is \`spc="-${spacing.size}"\`.`,
    );
  }
  for (const text of texts) {
    const label = describe(text.element);
    const words = textOf(text.element);
    for (const [otherIndex, other] of drawn.entries()) {
      // Only an element drawn later hides text; a filled shape under its own
      // text is its background.
      if (otherIndex <= text.index || !hides(other.element)) continue;
      const hidden = text.lines.filter((line) =>
        overlapsBy(line, other.box, TOLERANCE_PX),
      ).length;
      if (hidden === 0) continue;
      warn(
        ["cover", identity(text.element), identity(other.element), words],
        hidden,
        `${describe(other.element)} is drawn over ${hidden} line(s) of text in ${label}; move or resize one of them so the text is not hidden.`,
      );
    }
    // Lines outside the frame are spill, reported below.
    for (const other of drawn) {
      if (other.form !== "line" || !visible(other.element)) continue;
      const struck = text.lines.filter((line) => {
        const band = strikeBand(line, text.box);
        return band !== null && crossesLine(band, other.element, other.box);
      }).length;
      if (struck === 0) continue;
      warn(
        ["strike", identity(text.element), identity(other.element), words],
        struck,
        `${describe(other.element)} runs through ${struck} line(s) of text in ${label}; move the line or the text so they no longer cross.`,
      );
    }
    /** @type {Set<Element>} text elements this text's lines run into */
    const colliding = new Set();
    for (const other of texts) {
      if (other === text) continue;
      const hit = text.lines.filter((line) =>
        other.lines.some((otherLine) =>
          overlapsBy(line, otherLine, TOLERANCE_PX),
        ),
      ).length;
      if (hit === 0) continue;
      colliding.add(other.element);
      // Each pair is reported once, from the text drawn first.
      if (other.index < text.index) continue;
      warn(
        [
          "text",
          identity(text.element),
          identity(other.element),
          words,
          textOf(other.element),
        ],
        hit,
        `the text of ${label} and ${describe(other.element)} overlaps; move, resize, or reflow one of them.`,
      );
    }
    const left = leaves(text, label, drawn, slideBox, colliding);
    if (left) {
      warn(
        [left.kind, identity(text.element), left.target, words],
        left.amount,
        left.message,
      );
    }
    if (text.element.kind !== "shape") continue;
    const behind = backdrop(
      text.element.fill,
      text.box,
      union(text.lines),
      under(text.element),
      slide.background,
    );
    const poor =
      behind &&
      worstRun(
        text.element.textBody,
        text.element.sourceNode.textBody,
        behind,
        knownColour(text.element),
      );
    if (poor) {
      warn(
        ["contrast", identity(text.element), words],
        Math.round(shortfall(poor) * 100),
        `the text of ${label} ${contrastPhrase(poor)}`,
      );
    }
  }
  for (const [index, item] of drawn.entries()) {
    const table = item.element;
    if (table.kind !== "table" || table.sourceLayer !== "slide") continue;
    const below = under(table);
    // One warning per table, for its worst cell.
    /** @type {Contrast | null} */
    let poor = null;
    for (const cell of table.table.rows.flatMap((row) => row.cells)) {
      // A cell a merge covers is not drawn, whatever text it keeps.
      if (cell.hMerge || cell.vMerge) continue;
      const behind = backdrop(
        cell.fill,
        item.box,
        item.box,
        below,
        slide.background,
      );
      poor = worse(
        poor,
        behind &&
          worstRun(cell.textBody, cell.source.textBody, behind, () => true),
      );
    }
    if (poor) {
      warn(
        ["contrast", identity(table), textOf(table)],
        Math.round(shortfall(poor) * 100),
        `the text of a cell in ${describe(table)} ${contrastPhrase(poor)}`,
      );
    }
    const handle = table.sourceNode.handle;
    const heights = handle && tableHeights.get(handle);
    if (!heights) continue;
    // Diapo draws a table at its columns' widths and grows its rows down from
    // the frame's top edge, past their authored heights, to fit their text.
    const grown = heights.height - heights.authoredHeight;
    if (grown <= TOLERANCE_PX) continue;
    const width =
      table.table.columns.reduce(
        (total, column) => total + Number(column.width),
        0,
      ) / EMU_PER_PX;
    const added = {
      x: item.box.x,
      y: item.box.y + heights.authoredHeight,
      w: width,
      h: grown,
    };
    const reach = spillReach(
      { ...item, index },
      [added],
      drawn,
      slideBox,
      new Set(),
    );
    if (reach) {
      warn(
        ["table", identity(table), reach.target, textOf(table)],
        Math.round(grown),
        `${describe(table)} grows from ${inches(heights.authoredHeight)} in to ${inches(heights.height)} in to fit its text and ${reach.phrase}; shorten cell text, widen columns, or move or resize elements to make room.`,
      );
    }
  }
  return found;
}

/**
 * The run of the text body furthest below the contrast it needs with the colour
 * behind it, or null when every run passes. Heavy text, 18 pt or more, bold, or
 * in a bold family, needs 2:1; other text 3.5:1. Sizes are scaled by the body's
 * autofit font scale; a run without a colour is drawn black. Runs whose colour
 * is not known are skipped, as are highlighted runs and runs filled other than
 * with a solid colour, which the computed view does not colour.
 * @param {Body | undefined} body
 * @param {SourceBody | undefined} source the body's source, run for run
 * @param {Rgb} behind
 * @param {(paragraph: number, run: number) => boolean} known whether a run's colour is known
 * @returns {Contrast | null}
 */
function worstRun(body, source, behind, known) {
  const scale = body?.properties?.fontScale ?? 1;
  /** @type {Contrast | null} */
  let worst = null;
  for (const [paragraphIndex, paragraph] of (
    body?.paragraphs ?? []
  ).entries()) {
    for (const [runIndex, run] of paragraph.runs.entries()) {
      if (run.text.trim() === "" || !known(paragraphIndex, runIndex)) continue;
      const properties = run.properties;
      const sidecars =
        source?.paragraphs[paragraphIndex]?.runs[runIndex]?.rawSidecars ?? [];
      if (
        properties?.highlight !== undefined ||
        sidecars.some((sidecar) => OTHER_FILLS.has(localOf(sidecar.node)))
      ) {
        continue;
      }
      const size = Number(properties?.fontSize ?? DEFAULT_FONT_SIZE_PT) * scale;
      const heavy =
        size >= 18 ||
        properties?.bold === true ||
        HEAVY_FAMILY.test(properties?.typeface ?? "");
      const text = blend(properties?.color ?? BLACK, behind);
      const found = {
        text,
        behind,
        ratio: contrastRatio(text, behind),
        needed: heavy ? HEAVY_CONTRAST : REGULAR_CONTRAST,
      };
      if (shortfall(found) > 0) worst = worse(worst, found);
    }
  }
  return worst;
}

/**
 * Whether the computed colour of a shape's run is the one PowerPoint draws.
 * It is not when the colour may come from what the computed view does not
 * resolve: a placeholder whose master placeholder it cannot match, so it falls
 * back to the master's text styles, or a shape style's font reference, which it
 * does not read. Such a run's colour is known only when it is set on the run,
 * on its paragraph, in the shape's own list style, or, for a placeholder, in its layout
 * placeholder's list style.
 * @param {Element & { kind: "shape" }} element
 * @returns {(paragraph: number, run: number) => boolean}
 */
function knownColour(element) {
  const unmatched =
    element.placeholder !== undefined &&
    element.placeholderMatch?.master === undefined;
  if (!unmatched && element.sourceNode.style === undefined) return () => true;
  const source = element.sourceNode.textBody;
  const styles = [
    source?.listStyle,
    element.placeholderMatch?.layout?.textBody?.listStyle,
  ];
  return (paragraphIndex, runIndex) => {
    const paragraph = source?.paragraphs[paragraphIndex];
    if (
      paragraph?.runs[runIndex]?.properties?.color !== undefined ||
      paragraph?.properties?.defaultRunProperties?.color !== undefined
    ) {
      return true;
    }
    const level = paragraph?.properties?.level ?? 0;
    return styles.some(
      (style) =>
        (style?.levels[level]?.defaultRunProperties?.color ??
          style?.defaultParagraph?.defaultRunProperties?.color) !== undefined,
    );
  };
}

/** @param {Contrast} contrast */
function shortfall(contrast) {
  return contrast.needed - contrast.ratio;
}

/**
 * The one further below its threshold.
 * @param {Contrast | null} a
 * @param {Contrast | null} b
 */
function worse(a, b) {
  if (!a || !b) return a ?? b;
  return shortfall(b) > shortfall(a) ? b : a;
}

/** @param {Contrast} contrast */
function contrastPhrase(contrast) {
  // Rounded down, so a ratio just short of the threshold does not print as it.
  const ratio = Math.floor(contrast.ratio * 10) / 10;
  return `is ${hexOf(contrast.text)} on ${hexOf(contrast.behind)}, a contrast of ${ratio}:1 (needs ${contrast.needed}:1); change the text colour or the fill behind it.`;
}

/**
 * The plain colour behind an area of text: its own fill, where its frame
 * holds the area, then the fills drawn
 * before it that cover the area, then the slide background, blended where
 * semi-transparent. Null when a picture, gradient, pattern, chart, diagram,
 * table, embedded object, a rotated, flipped or otherwise unplaced element, a
 * shape that is not a rectangle or rounded rectangle, a fill that covers only
 * part of the area, or a background that is not a plain colour decides it.
 * @param {Fill | undefined} own
 * @param {Box} frame the frame its own fill paints
 * @param {Box} area
 * @param {readonly Layer[]} below the elements drawn before, in paint order
 * @param {Background | undefined} background
 * @returns {Rgb | null}
 */
function backdrop(own, frame, area, below, background) {
  const first = plainColor(own);
  if (first === null || (first !== "clear" && !inside(area, frame))) {
    return null;
  }
  /** @type {Color[]} from the top down */
  const layers = first === "clear" ? [] : [first];
  const opaque = () => (layers.at(-1)?.alpha ?? 0) >= 1;
  for (const { element, box, unknown } of [...below].reverse()) {
    if (opaque()) break;
    if (element.kind === "connector" || !overlapsBy(area, box, TOLERANCE_PX)) {
      continue;
    }
    const color = element.kind === "shape" ? plainColor(element.fill) : null;
    if (color === "clear") continue;
    if (color === null || unknown || !covers(element, box, area)) return null;
    layers.push(color);
  }
  if (!opaque()) {
    const base = backgroundColor(background);
    if (base === null) return null;
    layers.push(base);
  }
  // The bottom layer is opaque, so blending onto any colour gives its own.
  return layers.reduceRight(
    /** @param {Rgb} under */ (under, color) => blend(color, under),
    /** @type {Rgb} */ ([0, 0, 0]),
  );
}

/**
 * Whether a shape's geometry paints all of the area: a rectangle that holds it,
 * or a rounded rectangle whose corners leave it whole. Other geometries are not
 * worked out.
 * @param {Element} element
 * @param {Box} box the shape's frame
 * @param {Box} area
 */
function covers(element, box, area) {
  if (element.kind !== "shape" || !inside(area, box)) return false;
  const geometry = element.geometry;
  if (geometry === undefined || "kind" in geometry) return false;
  if (geometry.preset === "rect") return true;
  if (geometry.preset !== "roundRect") return false;
  // The corner radius, from the adjust value in 1/100000 of the shorter side.
  const adjust = Math.min(
    Math.max(geometry.adjustValues?.adj ?? 16_667, 0),
    50_000,
  );
  const radius = (Math.min(box.w, box.h) * adjust) / 100_000;
  /** @type {[number, number][]} */
  const corners = [
    [area.x, area.y],
    [area.x + area.w, area.y],
    [area.x, area.y + area.h],
    [area.x + area.w, area.y + area.h],
  ];
  return corners.every(([x, y]) => {
    const nearX = Math.min(Math.max(x, box.x + radius), box.x + box.w - radius);
    const nearY = Math.min(Math.max(y, box.y + radius), box.y + box.h - radius);
    return Math.hypot(x - nearX, y - nearY) <= radius + TOLERANCE_PX;
  });
}

/**
 * The slide background's colour as the renderer draws it, white when it has
 * none, or null when it is not an opaque plain colour.
 * @param {Background | undefined} background
 * @returns {Color | null}
 */
function backgroundColor(background) {
  if (background === undefined) return WHITE;
  if (background.kind === "raw") return null;
  const color =
    background.kind === "styleReference"
      ? (background.color ?? WHITE)
      : plainColor(background.fill);
  if (color === "clear") return WHITE;
  return color && color.alpha >= 1 ? color : null;
}

/**
 * A fill's single colour, "clear" when it paints nothing, or null when it is
 * not a plain colour.
 * @param {Fill | undefined} fill
 * @returns {Color | "clear" | null}
 */
function plainColor(fill) {
  if (!isPainted(fill)) return "clear";
  return fill?.kind === "solid" ? fill.color : null;
}

/** @param {Color} color @param {Rgb} under @returns {Rgb} */
function blend(color, under) {
  const [r, g, b] = rgbOf(color.hex);
  const alpha = Math.min(Math.max(color.alpha, 0), 1);
  /** @param {number} top @param {number} bottom */
  const mix = (top, bottom) => top * alpha + bottom * (1 - alpha);
  return [mix(r, under[0]), mix(g, under[1]), mix(b, under[2])];
}

/** @param {string} hex @returns {Rgb} */
function rgbOf(hex) {
  const digits = hex.replace("#", "");
  /** @param {number} start */
  const channel = (start) =>
    Number.parseInt(digits.slice(start, start + 2), 16);
  return [channel(0), channel(2), channel(4)];
}

/** @param {Rgb} rgb */
function hexOf(rgb) {
  return `#${rgb
    .map((channel) => Math.round(channel).toString(16).padStart(2, "0"))
    .join("")
    .toUpperCase()}`;
}

/** The WCAG contrast ratio of two colours. @param {Rgb} a @param {Rgb} b */
function contrastRatio(a, b) {
  const lighter = Math.max(luminance(a), luminance(b));
  const darker = Math.min(luminance(a), luminance(b));
  return (lighter + 0.05) / (darker + 0.05);
}

/** The WCAG relative luminance of a colour. @param {Rgb} rgb */
function luminance(rgb) {
  /** @param {number} channel */
  const linear = (channel) => {
    const value = channel / 255;
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  };
  return (
    linear(rgb[0]) * 0.2126 + linear(rgb[1]) * 0.7152 + linear(rgb[2]) * 0.0722
  );
}

/**
 * Where the text leaves its place, the first found of: lines that spill out of
 * the frame into another element, out of the shape the frame sits on, or past
 * the slide edge; lines inside a frame that hangs past its card; and lines that
 * run over the edge of a shape drawn under them. Each check runs only when the
 * ones before found nothing, so the edge check knows the text's card, if any,
 * holds every line.
 * @param {Text} text
 * @param {string} label
 * @param {readonly Drawn[]} drawn
 * @param {Box | null} slideBox
 * @param {Set<Element>} colliding text elements the text's lines already run into
 * @returns {{ kind: string, target: string, amount: number, message: string } | null}
 */
function leaves(text, label, drawn, slideBox, colliding) {
  const reach = spillReach(text, textSpill(text), drawn, slideBox, colliding);
  if (reach) {
    return {
      kind: "overflow",
      target: reach.target,
      amount: 0,
      message: `the text of ${label} does not fit its frame and ${reach.phrase}; shorten it, enlarge the frame, or use another composition.`,
    };
  }
  const card = cardLeft(text, drawn);
  if (card) {
    return {
      kind: "card",
      target: identity(card.element),
      amount: 0,
      message: `the text of ${label} runs out of ${describe(card.element)}, the shape it sits on; shorten it, enlarge the shape, or use another composition.`,
    };
  }
  const edge = edgeCrossed(text, drawn);
  if (edge) {
    const others = edge.shapes - 1;
    return {
      kind: "edge",
      target: identity(edge.first.element),
      amount: edge.lines,
      message: `${edge.lines} line(s) of text in ${label} run over the edge of ${describe(edge.first.element)}${others > 0 ? ` and ${others} other shape(s)` : ""} drawn under it; move or resize one of them so the text sits wholly on or off the shape.`,
    };
  }
  return null;
}

/**
 * The filled shape the text's frame lies on, drawn before it, when the text's
 * lines leave it. The shape holds most of the frame, or the frame starts on it
 * and it spans most of the frame's width, however far the frame hangs below
 * it. Lines inside the frame are not spill, so a frame that hangs past its
 * card is only found here.
 * @param {Text} text
 * @param {readonly Drawn[]} drawn
 * @returns {Drawn | null}
 */
function cardLeft(text, drawn) {
  const frame = text.box;
  const area = frame.w * frame.h;
  if (!(area > 0)) return null;
  for (const [index, other] of drawn.entries()) {
    if (index >= text.index) break;
    if (!isFilledArea(other)) continue;
    const box = other.box;
    const { width, height } = intersection(frame, box);
    if (width <= 0 || height <= 0) continue;
    const startsOn = frame.y >= box.y - TOLERANCE_PX && frame.y < box.y + box.h;
    const isCard =
      width * height >= CARD_SHARE * area ||
      (startsOn && width >= CARD_SHARE * frame.w);
    if (!isCard) continue;
    if (text.lines.some((line) => line.w > 0 && !inside(line, box))) {
      return other;
    }
  }
  return null;
}

/**
 * The filled shapes drawn before the text whose edge its lines run over, and
 * how many lines do: lines inside the frame that lie half on a shape and stick
 * out of it. The text's card, which holds every line once cardLeft finds
 * nothing, is never crossed. Ellipses, set behind text as soft decoration, and
 * lines, checked as strikes, are left out.
 * @param {Text} text
 * @param {readonly Drawn[]} drawn
 * @returns {{ first: Drawn, shapes: number, lines: number } | null}
 */
function edgeCrossed(text, drawn) {
  const frame = text.box;
  const lines = text.lines.filter((line) => line.w > 0 && inside(line, frame));
  /** @type {Drawn[]} */
  const shapes = [];
  /** @type {Set<Box>} */
  const crossing = new Set();
  for (const [index, other] of drawn.entries()) {
    if (index >= text.index) break;
    if (!isFilledArea(other) || preset(other.element) === "ellipse") continue;
    const crossed = lines.filter((line) => crossesEdge(line, other.box));
    if (crossed.length === 0) continue;
    shapes.push(other);
    for (const line of crossed) crossing.add(line);
  }
  const [first] = shapes;
  return first === undefined
    ? null
    : { first, shapes: shapes.length, lines: crossing.size };
}

/**
 * The first run whose letter spacing is more than half its font size, a unit
 * mistake rather than a style: wide tracking stays well under that.
 * @param {Element} element
 * @returns {{ points: number, size: number } | null}
 */
function extremeSpacing(element) {
  if (element.kind !== "shape") return null;
  for (const paragraph of element.textBody?.paragraphs ?? []) {
    for (const run of paragraph.runs) {
      const spacing = run.properties?.charSpacing;
      if (spacing === undefined || run.text.trim() === "") continue;
      const size = Number(run.properties?.fontSize ?? DEFAULT_FONT_SIZE_PT);
      const points = spacing / 100;
      if (Math.abs(points) > size * MAX_SPACING_SHARE) {
        return { points, size };
      }
    }
  }
  return null;
}

/** @param {number} px */
function inches(px) {
  return String(Number((px / 96).toFixed(2)));
}

/**
 * The parts of the text's lines outside its frame.
 * @param {Text} text
 * @returns {Box[]}
 */
function textSpill(text) {
  const frame = text.box;
  /** @type {Box[]} */
  const spill = [];
  for (const line of text.lines) {
    const right = line.x + line.w;
    const bottom = line.y + line.h;
    if (right > frame.x + frame.w + TOLERANCE_PX) {
      spill.push({
        x: frame.x + frame.w,
        y: line.y,
        w: right - frame.x - frame.w,
        h: line.h,
      });
    }
    if (line.x < frame.x - TOLERANCE_PX) {
      spill.push({ x: line.x, y: line.y, w: frame.x - line.x, h: line.h });
    }
    if (bottom > frame.y + frame.h + TOLERANCE_PX) {
      const top = Math.max(line.y, frame.y + frame.h);
      spill.push({ x: line.x, y: top, w: line.w, h: bottom - top });
    }
    if (line.y < frame.y - TOLERANCE_PX) {
      const end = Math.min(bottom, frame.y);
      spill.push({ x: line.x, y: line.y, w: line.w, h: end - line.y });
    }
  }
  return spill;
}

/**
 * Where an element's spill outside its frame ends up, as the identity of what
 * it reaches and a phrase naming it, or null when there is none or it lands
 * only in empty space. Running into text it already collides with is a text
 * warning instead; leaving that text's shape when it sits on it is not.
 * @param {Placed} item the element, its frame and its paint index
 * @param {readonly Box[]} spill
 * @param {readonly Drawn[]} drawn
 * @param {Box | null} slideBox
 * @param {ReadonlySet<Element>} colliding text elements whose lines it runs into
 * @returns {{ target: string, phrase: string } | null}
 */
function spillReach(item, spill, drawn, slideBox, colliding) {
  if (spill.length === 0) return null;
  if (
    slideBox &&
    spill.some(
      (part) =>
        part.x < slideBox.x - TOLERANCE_PX ||
        part.y < slideBox.y - TOLERANCE_PX ||
        part.x + part.w > slideBox.x + slideBox.w + TOLERANCE_PX ||
        part.y + part.h > slideBox.y + slideBox.h + TOLERANCE_PX,
    )
  ) {
    return { target: "slide edge", phrase: "runs past the slide edge" };
  }
  const frame = item.box;
  const centre = { x: frame.x + frame.w / 2, y: frame.y + frame.h / 2 };
  for (const [index, other] of drawn.entries()) {
    if (index === item.index || !visible(other.element)) continue;
    const box = other.box;
    if (other.form === "bent") continue;
    // An element drawn before this one and under its frame's centre is what
    // it sits on: leaving it is the defect, not touching it. A hairline is
    // not something text sits on; spill that crosses it runs into it.
    const sitsOn =
      index < item.index &&
      other.form === "area" &&
      centre.x >= box.x &&
      centre.x <= box.x + box.w &&
      centre.y >= box.y &&
      centre.y <= box.y + box.h;
    if (sitsOn) {
      if (spill.some((part) => !inside(part, box))) {
        return {
          target: `out of ${identity(other.element)}`,
          phrase: `runs out of ${describe(other.element)}, the shape it sits on`,
        };
      }
      continue;
    }
    // Text it already collides with is a text warning; keep looking.
    if (colliding.has(other.element)) continue;
    const reaches =
      other.form === "line"
        ? (/** @type {Box} */ part) => crossesLine(part, other.element, box)
        : (/** @type {Box} */ part) => overlapsBy(part, box, TOLERANCE_PX);
    if (spill.some(reaches)) {
      return {
        target: `into ${identity(other.element)}`,
        phrase: `runs into ${describe(other.element)}`,
      };
    }
  }
  return null;
}

/**
 * Whether the element paints something text could run into: a fill, an
 * outline, text, a line, a picture, a table, a chart or a diagram.
 * @param {Element} element
 */
function visible(element) {
  if (element.kind === "shape") {
    return (
      isPainted(element.fill) ||
      isPainted(element.outline?.fill) ||
      textOf(element) !== ""
    );
  }
  if (element.kind === "connector") {
    return isPainted(element.outline?.fill);
  }
  return element.kind !== "group";
}

/**
 * How text meets a drawn element: a frame no thicker than the tolerance draws a
 * straight line, as a straight connector or a hairline rule drawn as a thin
 * rectangle; another connector is diagonal or bent.
 * @param {Layer} item
 * @returns {Drawn["form"]}
 */
function formOf(item) {
  if (isLine(item.box)) return "line";
  return item.element.kind === "connector" ? "bent" : "area";
}

/**
 * Whether the element is a filled shape text can sit on or cross the edge of.
 * @param {Drawn} item
 */
function isFilledArea(item) {
  return (
    item.form === "area" &&
    item.element.kind === "shape" &&
    isPainted(item.element.fill)
  );
}

/** The preset geometry of a shape, if it has one. @param {Element} element */
function preset(element) {
  const geometry = element.kind === "shape" ? element.geometry : undefined;
  return geometry && !("kind" in geometry) ? geometry.preset : undefined;
}

/**
 * Whether text crosses a line: its box widened to the stroke (at least 1 px),
 * crossed along more than the tolerance. A hairline's box is thinner than the
 * tolerance, so the overlap test for areas never finds it.
 * @param {Box} part
 * @param {Element} element
 * @param {Box} box
 */
function crossesLine(part, element, box) {
  const stroke =
    element.kind === "connector" ? element.outline?.width : undefined;
  const half = Math.max(1, Number(stroke ?? 0) / EMU_PER_PX) / 2;
  const { width, height } = intersection(part, {
    x: box.x - half,
    y: box.y - half,
    w: box.w + 2 * half,
    h: box.h + 2 * half,
  });
  return width > 0 && height > 0 && Math.max(width, height) > TOLERANCE_PX;
}

/** @param {Fill | undefined} fill */
function isPainted(fill) {
  return fill !== undefined && fill.kind !== "none";
}

/** @param {Element} element @returns {string} */
function textOf(element) {
  if (element.kind === "shape") return bodyText(element.textBody);
  if (element.kind === "table") {
    return element.table.rows
      .map((row) => row.cells.map((cell) => bodyText(cell.textBody)).join("\t"))
      .join("\n");
  }
  return "";
}

/** @param {Body | undefined} body */
function bodyText(body) {
  return (body?.paragraphs ?? [])
    .map((paragraph) => paragraph.runs.map((run) => run.text).join(""))
    .join("\n")
    .trim();
}

/**
 * Leaf elements with their slide-space boxes in pixels, in paint order. A group
 * contributes its children unless its rotation or flips keep their frames from
 * being composed. Hidden elements, which the renderer does not draw, are left
 * out. A rotated or flipped leaf, an element the document model keeps as raw
 * XML, such as an embedded object, or a group whose children cannot be placed,
 * is kept as unknown, with the box around it as turned.
 * @param {readonly Element[]} elements
 * @param {Mapping} mapping
 * @returns {Layer[]}
 */
function paintOrder(elements, mapping) {
  return elements.flatMap((element) => {
    const t =
      element.kind === "raw"
        ? rawFrame(element.sourceNode.raw.node)
        : element.sourceNode.hidden !== true && element.transform;
    if (!t) return [];
    const box = {
      x: (mapping.offsetX + Number(t.offsetX) * mapping.scaleX) / EMU_PER_PX,
      y: (mapping.offsetY + Number(t.offsetY) * mapping.scaleY) / EMU_PER_PX,
      w: (Number(t.width) * mapping.scaleX) / EMU_PER_PX,
      h: (Number(t.height) * mapping.scaleY) / EMU_PER_PX,
    };
    if (
      element.kind === "raw" ||
      t.rotation ||
      t.flipHorizontal ||
      t.flipVertical
    ) {
      return [
        {
          element,
          box: t.rotation ? turned(box, Number(t.rotation)) : box,
          unknown: true,
        },
      ];
    }
    if (element.kind !== "group") return [{ element, box }];
    const c = element.childTransform;
    if (!c || !(Number(c.width) > 0) || !(Number(c.height) > 0)) {
      return [{ element, box, unknown: true }];
    }
    const scaleX = (mapping.scaleX * Number(t.width)) / Number(c.width);
    const scaleY = (mapping.scaleY * Number(t.height)) / Number(c.height);
    return paintOrder(element.children, {
      offsetX:
        mapping.offsetX +
        mapping.scaleX * Number(t.offsetX) -
        scaleX * Number(c.offsetX),
      offsetY:
        mapping.offsetY +
        mapping.scaleY * Number(t.offsetY) -
        scaleY * Number(c.offsetY),
      scaleX,
      scaleY,
    });
  });
}

/**
 * The frame of an element kept as raw XML, from its first a:xfrm or p:xfrm, or
 * null when it is hidden or has none.
 * @param {RawNode} node
 */
function rawFrame(node) {
  const hidden = findRaw(node, "cNvPr")?.attributes?.hidden;
  const xfrm = findRaw(node, "xfrm");
  const off = xfrm?.children?.find((child) => localOf(child) === "off");
  const ext = xfrm?.children?.find((child) => localOf(child) === "ext");
  if (hidden === "1" || hidden === "true" || !off || !ext) return null;
  return {
    offsetX: Number(off.attributes?.x ?? 0),
    offsetY: Number(off.attributes?.y ?? 0),
    width: Number(ext.attributes?.cx ?? 0),
    height: Number(ext.attributes?.cy ?? 0),
    rotation: Number(xfrm?.attributes?.rot ?? 0),
    flipHorizontal: false,
    flipVertical: false,
  };
}

/**
 * The first node, depth first, with the local name.
 * @param {RawNode} node
 * @param {string} name
 * @returns {RawNode | undefined}
 */
function findRaw(node, name) {
  if (localOf(node) === name) return node;
  for (const child of node.children ?? []) {
    const found = findRaw(child, name);
    if (found) return found;
  }
  return undefined;
}

/** @param {RawNode} node */
function localOf(node) {
  return node.name.slice(node.name.indexOf(":") + 1);
}

/**
 * Whether text under this element would be hidden: an opaque fill, a picture,
 * a table, a chart or a diagram, but not an outline, a line or an unfilled
 * text frame.
 * @param {Element} element
 */
function hides(element) {
  if (element.kind === "shape") {
    const fill = element.fill;
    if (!fill || fill.kind === "none") return false;
    if (fill.kind === "solid") return fill.color.alpha >= 0.5;
    return true;
  }
  return (
    element.kind === "image" ||
    element.kind === "table" ||
    element.kind === "chart" ||
    element.kind === "smartArt"
  );
}

/**
 * The element's identity across a python-pptx save, which keeps shape ids and
 * names but renames slide parts: its layer, OOXML shape id and name.
 * @param {Element} element
 */
function identity(element) {
  return `${element.sourceLayer}:${element.sourceNode.nodeId ?? ""}:${nameOf(element)}`;
}

/** @param {Element} element */
function nameOf(element) {
  const node = element.sourceNode;
  return "name" in node ? (node.name ?? "") : "";
}

/** @param {Element} element */
function describe(element) {
  const name = nameOf(element);
  const kind = element.kind === "image" ? "picture" : element.kind;
  const label = name
    ? `"${name.length > 50 ? `${name.slice(0, 49)}…` : name}"`
    : `a ${kind}`;
  return element.sourceLayer === "slide"
    ? label
    : `${label} (from the ${element.sourceLayer})`;
}
