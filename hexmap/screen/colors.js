// Colors (12.04): the few color formulas the screen needs, as hexmap/colors.py has them.

export const CELL = "#262b35";            // the empty hex in the dark themes
export const LABEL_ON_CELL = "#7f8899";
// The map's own marks keep their colors in every theme (colors.py).
export const HOVER_OUTLINE = "#ffffff";   // colors.HOVER
export const SELECT = "#ffc940";          // colors.SELECT
export const LINE = "#ff7a7a";            // colors.LINE (the line from the selected hex)

export function rgb(c) {
  return [parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16)];
}

export function hex(r, g, b) {
  return "#" + [r, g, b].map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0")).join("");
}

// Mix two colors; t = 0 gives a, t = 1 gives b (colors.blend).
export function blend(a, b, t) {
  const x = rgb(a), y = rgb(b);
  return hex(...x.map((v, i) => v + (y[i] - v) * t));
}

const labels = new Map();

// A readable label color on a hex showing `fill` (colors.label_color_for).
export function labelColorFor(fill) {
  let got = labels.get(fill);
  if (got === undefined) {
    if (fill === CELL) got = LABEL_ON_CELL;
    else {
      const [r, g, b] = rgb(fill);
      const lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
      got = lum > 0.55 ? "#15171c" : "#f4f6fa";
    }
    labels.set(fill, got);
  }
  return got;
}
