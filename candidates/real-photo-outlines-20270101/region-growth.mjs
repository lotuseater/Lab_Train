import {SIDE, rasterOutline} from "./outline.mjs";

const clamp = (x, low, high) => Math.max(low, Math.min(high, x));
const SHIFTS = [[0, 0], [-12, 10], [12, -10]];
const TOLERANCE = 24;
const MAX_PIXELS = Math.floor(.25 * SIDE * SIDE);

function coarseBounds(points, dx, dy) {
  const x = points.map(p => p[0]), y = points.map(p => p[1]);
  const floor = v => clamp(Math.floor((v - 8) / 16) * 16, 0, SIDE - 1);
  const ceil = v => clamp(Math.ceil((v + 8) / 16) * 16, 0, SIDE - 1);
  return [floor(Math.min(...x) + dx), floor(Math.min(...y) + dy),
    ceil(Math.max(...x) + dx), ceil(Math.max(...y) + dy)];
}

function center(box) {
  return [Math.floor((box[0] + box[2]) / 2), Math.floor((box[1] + box[3]) / 2)];
}

function cornerSeed(gray, box) {
  const [x0, y0, x1, y1] = box;
  const [xc, yc] = center(box);
  // Search only the central half of the same coarse region, on one fixed grid.
  const rx = Math.floor((x1 - x0) / 4), ry = Math.floor((y1 - y0) / 4);
  let best = [xc, yc], bestScore = -1;
  for (let y = Math.max(3,yc - ry); y <= Math.min(SIDE - 4, yc + ry); y += 4) {
    for (let x = Math.max(3,xc - rx); x <= Math.min(SIDE - 4, xc + rx); x += 4) {
      let xx = 0, xy = 0, yy = 0;
      for (let dy = -2; dy <= 2; dy++) {
        for (let dx = -2; dx <= 2; dx++) {
          const i = (y + dy) * SIDE + x + dx;
          const gx = (gray[i+1] - gray[i-1]) * .5, gy = (gray[i+SIDE] - gray[i-SIDE]) * .5;
          xx += gx * gx;
          xy += gx * gy;
          yy += gy * gy;
        }
      }
      const lambda = (xx + yy - Math.hypot(xx - yy, 2 * xy)) * .5;
      const weighted = lambda / (1 + ((x - xc) / Math.max(1, rx)) ** 2 + ((y - yc) / Math.max(1, ry)) ** 2);
      if (weighted > bestScore) {
        bestScore = weighted;
        best = [x,y];
      }
    }
  }
  return best;
}

function regionGrow(rgb, box, [x, y]) {
  const pixels = new Uint8Array(SIDE * SIDE);
  const index = y * SIDE + x, seed = index * 3;
  const cells = [index];
  const [x0,y0,x1,y1] = box;
  const roiPixels = (x1 - x0 + 1) * (y1 - y0 + 1);
  const test = next => {
    if (pixels[next]) return;
    pixels[next] = 2;
    const i = next * 3;
    for (let channel = 0; channel < 3; channel++) {
      if (Math.abs(rgb[i + channel] - rgb[seed + channel]) > TOLERANCE) return;
    }
    pixels[next] = 1;
    cells.push(next);
  };
  pixels[index] = 1;
  for (let k = 0; k < cells.length; k++) {
    const i = cells[k], x = i % SIDE, y = Math.floor(i / SIDE);
    if (x > x0) test(i - 1);
    if (x < x1) test(i + 1);
    if (y > y0) test(i - SIDE);
    if (y < y1) test(i + SIDE);
    if (cells.length > MAX_PIXELS) return {pixels, count: cells.length, refusal: "over_25_percent_frame"};
  }
  const refusal = cells.length < .05 * roiPixels ? "under_5_percent_roi" :
    cells.length > .9 * roiPixels ? "over_90_percent_roi" : null;
  return {pixels, count: cells.length, refusal};
}

function boxMask([x0,y0,x1,y1]) {
  const p = new Uint8Array(SIDE * SIDE);
  for (let y = y0; y <= y1; y++) p.fill(1, y * SIDE + x0, y * SIDE + x1 + 1);
  return p;
}

function score(gold, predicted) {
  let tp = 0, fp = 0, fn = 0;
  for (let i = 0; i < gold.length; i++) {
    if (gold[i]) {
      if (predicted[i] === 1) tp++;
      else fn++;
    } else if (predicted[i] === 1) fp++;
  }
  return {iou: tp / (tp + fp + fn), recall: tp / (tp + fn), backgroundPixels: fp,
    foregroundPixels: tp + fp};
}

function compare(rows, getRgb) {
  return rows.filter(row => row.language === "en" && row.answer.status === "outlined").flatMap(row => {
    const rgb = getRgb(row);
    if (rgb.length !== SIDE * SIDE * 3) throw new Error("expected RGB for the pinned original canvas");
    const gray = Float32Array.from({length: SIDE * SIDE}, (_, i) => .299*rgb[i*3] + .587*rgb[i*3+1] + .114*rgb[i*3+2]);
    const mask = rasterOutline(row.answer.points);
    return SHIFTS.map(([dx,dy]) => {
      const box = coarseBounds(row.answer.points, dx, dy);
      const region = boxMask(box);
      const plain = center(box);
      const corner = cornerSeed(gray, box);
      const grow = seed => {
        const m = regionGrow(rgb, box, seed);
        return {seed, seedOnTarget: mask[seed[1]*SIDE+seed[0]] === 1, pixelsGrown:m.count, refusal:m.refusal,
          raw: m.refusal === "over_25_percent_frame" ? null : score(mask, m.pixels),
          final: score(mask, m.refusal ? region : m.pixels)};
      };
      return {id:row.id, source:row.source_group, shift:[dx,dy], proposal:box, boxOnly:score(mask,region),
        centerGrow:grow(plain), cornerGrow:grow(corner)};
    });
  });
}

export {compare};
