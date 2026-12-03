// Small hex math (12.04): the same formulas as hexmap/hexmath.py, which stays the
// engine's; a test checks the two agree (tests/test_screen_stage12.py).

export const SQRT3 = Math.sqrt(3);
export const DIRECTIONS = [[1, 0], [1, -1], [0, -1], [-1, 0], [-1, 1], [0, 1]];

export function hexToPixel(q, r, size, pointy) {
  if (pointy) return [size * SQRT3 * (q + r / 2), size * 1.5 * r];
  return [size * 1.5 * q, size * SQRT3 * (r + q / 2)];
}

// Python's round() rounds halves to even; so does this, so a point on an edge goes to
// the same hex in both.
function roundHalfEven(x) {
  const f = Math.floor(x);
  const d = x - f;
  if (d > 0.5) return f + 1;
  if (d < 0.5) return f;
  return f % 2 === 0 ? f : f + 1;
}

export function hexRound(fq, fr) {
  const fs = -fq - fr;
  let q = roundHalfEven(fq), r = roundHalfEven(fr);
  const s = roundHalfEven(fs);
  const dq = Math.abs(q - fq), dr = Math.abs(r - fr), ds = Math.abs(s - fs);
  if (dq > dr && dq > ds) q = -r - s;
  else if (dr > ds) r = -q - s;
  return [q + 0, r + 0];   // + 0: no -0
}

export function pixelToHex(x, y, size, pointy) {
  let fq, fr;
  if (pointy) {
    fq = (SQRT3 / 3 * x - y / 3) / size;
    fr = (2 / 3 * y) / size;
  } else {
    fq = (2 / 3 * x) / size;
    fr = (-x / 3 + SQRT3 / 3 * y) / size;
  }
  return hexRound(fq, fr);
}

export function cornerOffsets(size, pointy) {
  const start = pointy ? 30 : 0;
  const out = [];
  for (let i = 0; i < 6; i++) {
    const a = (60 * i - start) * Math.PI / 180;
    out.push([size * Math.cos(a), size * Math.sin(a)]);
  }
  return out;
}

export function axialToOffset(q, r, pointy) {
  if (pointy) return [q + ((r - (r & 1)) >> 1), r];
  return [q, r + ((q - (q & 1)) >> 1)];
}

export function hexKey(q, r) {
  return `${q},${r}`;
}

export function neighbors(q, r) {
  return DIRECTIONS.map(([dq, dr]) => [q + dq, r + dr]);
}

export function hexDistance(a, b) {
  const dq = a[0] - b[0], dr = a[1] - b[1];
  return (Math.abs(dq) + Math.abs(dr) + Math.abs(dq + dr)) / 2;
}

// The hexes from a to b, as hexmath.hex_line draws them.
export function hexLine(a, b) {
  const n = hexDistance(a, b);
  if (n === 0) return [[a[0], a[1]]];
  // A tiny nudge keeps the sample points off hex edges, as hexmath.py's does.
  const aq = a[0] + 1e-6, ar = a[1] + 2e-6, bq = b[0] + 1e-6, br = b[1] + 2e-6;
  const out = [];
  for (let i = 0; i <= n; i++) out.push(hexRound(aq + (bq - aq) * i / n, ar + (br - ar) * i / n));
  return out;
}

// The pixel box of some hexes at size, relative to hex (0, 0) (hexmath.grid_bounds).
export function gridBounds(hexes, size, pointy) {
  if (!hexes.length) return [0, 0, 0, 0];
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [q, r] of hexes) {
    const [x, y] = hexToPixel(q, r, size, pointy);
    if (x < x0) x0 = x;
    if (x > x1) x1 = x;
    if (y < y0) y0 = y;
    if (y > y1) y1 = y;
  }
  const [hw, hh] = pointy ? [SQRT3 / 2 * size, size] : [size, SQRT3 / 2 * size];
  return [x0 - hw, y0 - hh, x1 + hw, y1 + hh];
}
