// Box geometry for the layout warnings, in pixels at 96 per inch.

/** @typedef {{ x: number, y: number, w: number, h: number }} Box */

/** How far apart, in pixels, two edges may be and still count as touching. */
export const TOLERANCE_PX = 2;
/** The middle share of a text line's height a line must run through to strike it. */
const STRIKE_SHARE = 0.6;

/**
 * How far two boxes overlap along each axis; negative where they do not.
 * @param {Box} a @param {Box} b
 */
export function intersection(a, b) {
  return {
    width: Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x),
    height: Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y),
  };
}

/** @param {Box} a @param {Box} b @param {number} tolerance */
export function overlapsBy(a, b, tolerance) {
  const { width, height } = intersection(a, b);
  return width > tolerance && height > tolerance;
}

/** @param {Box} part @param {Box} box */
export function inside(part, box) {
  return (
    part.x >= box.x - TOLERANCE_PX &&
    part.y >= box.y - TOLERANCE_PX &&
    part.x + part.w <= box.x + box.w + TOLERANCE_PX &&
    part.y + part.h <= box.y + box.h + TOLERANCE_PX
  );
}

/** The box around the given boxes. @param {readonly Box[]} boxes */
export function union(boxes) {
  const x = Math.min(...boxes.map((box) => box.x));
  const y = Math.min(...boxes.map((box) => box.y));
  return {
    x,
    y,
    w: Math.max(...boxes.map((box) => box.x + box.w)) - x,
    h: Math.max(...boxes.map((box) => box.y + box.h)) - y,
  };
}

/**
 * The box around a box turned about its centre.
 * @param {Box} box
 * @param {number} rotation in 60,000ths of a degree
 */
export function turned(box, rotation) {
  const angle = (rotation / 60_000) * (Math.PI / 180);
  const cos = Math.abs(Math.cos(angle));
  const sin = Math.abs(Math.sin(angle));
  const w = box.w * cos + box.h * sin;
  const h = box.w * sin + box.h * cos;
  return { x: box.x + (box.w - w) / 2, y: box.y + (box.h - h) / 2, w, h };
}

/**
 * Whether the element draws a straight horizontal or vertical line: its frame
 * is no thicker than the tolerance, as a straight connector or a hairline rule
 * drawn as a thin rectangle.
 * @param {Box} box
 */
export function isLine(box) {
  return Math.min(box.w, box.h) <= TOLERANCE_PX;
}

/**
 * The middle of a text line, where a line drawn through it strikes the letters,
 * cut to the text's frame; null when none of it is inside the frame. A rule
 * just under or over the text only meets the line's leading.
 * @param {Box} line
 * @param {Box} frame
 * @returns {Box | null}
 */
export function strikeBand(line, frame) {
  const band = {
    x: line.x,
    y: line.y + (line.h * (1 - STRIKE_SHARE)) / 2,
    w: line.w,
    h: line.h * STRIKE_SHARE,
  };
  const x = Math.max(band.x, frame.x);
  const y = Math.max(band.y, frame.y);
  const { width, height } = intersection(band, frame);
  return width > 0 && height > 0 ? { x, y, w: width, h: height } : null;
}

/**
 * Whether a line runs over an edge of a box: it lies on the box for half its
 * height and sticks out of it sideways, or for half its width and is cut by its
 * top or bottom.
 * @param {Box} line @param {Box} box
 */
export function crossesEdge(line, box) {
  const { width, height } = intersection(line, box);
  if (width <= TOLERANCE_PX || height <= TOLERANCE_PX) return false;
  return (
    (height >= line.h / 2 && line.w - width > TOLERANCE_PX) ||
    (width >= line.w / 2 && line.h - height > TOLERANCE_PX)
  );
}
