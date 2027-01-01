import {parseOutline, rasterOutline, SIDE} from "./outline.mjs";

const BAND = 10;
const TOLERANCE = 24;
const SEED_GRID = 7;

function bounds(points) {
  const xs = points.map(p => p[0]), ys = points.map(p => p[1]);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}

// Four-neighbor distance truncated at limit. The returned value is limit+1 beyond the band.
function distances(mask, from, limit, width, height) {
  const area = width * height;
  const distance = new Uint8Array(area).fill(limit + 1);
  const queue = new Int32Array(area);
  let length = 0;
  for (let i = 0; i < area; i++) {
    if (mask[i] !== from) continue;
    const x = i % width, y = (i / width) | 0;
    if ((x > 0 && mask[i - 1] !== from) || (x + 1 < width && mask[i + 1] !== from) ||
        (y > 0 && mask[i - width] !== from) || (y + 1 < height && mask[i + width] !== from)) {
      distance[i] = 1;
      queue[length++] = i;
    }
  }
  const visit = (i, d) => {
    if (mask[i] === from && distance[i] > d) {
      distance[i] = d;
      queue[length++] = i;
    }
  };
  for (let k = 0; k < length; k++) {
    const i = queue[k], d = distance[i] + 1;
    if (d > limit) continue;
    const x = i % width, y = (i / width) | 0;
    if (x > 0) visit(i - 1, d);
    if (x + 1 < width) visit(i + 1, d);
    if (y > 0) visit(i - width, d);
    if (y + 1 < height) visit(i + width, d);
  }
  return distance;
}

function interiorSeeds(raw, depth, box, width) {
  const [x0,y0,x1,y1] = box;
  const best = new Map();
  for (let y = y0; y <= y1; y++) {
    for (let x = x0; x <= x1; x++) {
      const i = y * width + x;
      if (!raw[i] || depth[i] <= BAND) continue;
      const gx = Math.floor((x - x0) * SEED_GRID / (x1 - x0 + 1));
      const gy = Math.floor((y - y0) * SEED_GRID / (y1 - y0 + 1));
      const g = gy * SEED_GRID + gx;
      if (!best.has(g) || depth[best.get(g)] < depth[i]) best.set(g, i);
    }
  }
  return [...best.values()];
}

function flood(seed, rgb, allowed, union, width, height) {
  const area = width * height;
  const seen = new Uint8Array(area);
  const queue = [seed];
  seen[seed] = 1;
  const k = seed * 3;
  const visit = i => {
    if (seen[i] || !allowed(i)) return;
    seen[i] = 1;
    const j = i * 3;
    for (let c = 0; c < 3; c++) {
      if (Math.abs(rgb[j + c] - rgb[k + c]) > TOLERANCE) return;
    }
    queue.push(i);
  };
  for (let u = 0; u < queue.length; u++) {
    const i = queue[u], x = i % width, y = (i / width) | 0;
    union[i] = 1;
    if (x > 0) visit(i - 1);
    if (x + 1 < width) visit(i + 1);
    if (y > 0) visit(i - width);
    if (y + 1 < height) visit(i + width);
  }
}

function boundary(mask, width, height) {
  const area = width * height;
  const pixels = new Uint8Array(area);
  const indices = [];
  for (let i = 0; i < area; i++) {
    if (!mask[i]) continue;
    const x = i % width, y = (i / width) | 0;
    if (x === 0 || y === 0 || x + 1 === width || y + 1 === height ||
        !mask[i - 1] || !mask[i + 1] || !mask[i - width] || !mask[i + width]) {
      pixels[i] = 1;
      indices.push(i);
    }
  }
  return {pixels, indices};
}

function boundaryF1(gold, predicted, width, height) {
  const reference = boundary(gold, width, height), candidate = boundary(predicted, width, height);
  const matched = (list, other) => list.filter(i => {
    const x = i % width, y = (i / width) | 0;
    for (let dy = -3; dy <= 3; dy++) {
      if (y + dy < 0 || y + dy >= height) continue;
      for (let dx = -3; dx <= 3; dx++) {
        if (dx*dx + dy*dy > 9 || x + dx < 0 || x + dx >= width) continue;
        if (other[i + dy*width + dx]) return true;
      }
    }
    return false;
  }).length;
  const precision = matched(candidate.indices, reference.pixels) / Math.max(1,candidate.indices.length);
  const recall = matched(reference.indices, candidate.pixels) / Math.max(1,reference.indices.length);
  return (precision + recall) > 0 ? (2 * precision * recall)/(precision + recall) : 0;
}

function maskScore(expected, predicted, width = SIDE, height = SIDE) {
  const area = width * height;
  if (expected.length !== area || predicted.length !== area) throw new Error("mask size mismatch");
  let hit = 0, spill = 0, missed = 0;
  for (let i = 0; i < area; i++) {
    if (expected[i] && predicted[i]) hit++;
    else if (predicted[i]) spill++;
    else if (expected[i]) missed++;
  }
  return {iou: hit / Math.max(1,hit + spill + missed), recall: hit / Math.max(1,hit + missed), backgroundPixels: spill, boundaryF1At3px: boundaryF1(expected,predicted,width,height)};
}

function refineOutline(answer, rgb) {
  const a = parseOutline(answer);
  if (a.status !== "outlined") return {status:a.status, seedCount:0, mask:null, applied:false};
  return refineMask(rasterOutline(a.points), rgb, SIDE, SIDE, bounds(a.points));
}

function maskBounds(mask, width) {
  let x0 = width, y0 = mask.length / width, x1 = -1, y1 = -1;
  for (let i = 0; i < mask.length; i++) {
    if (!mask[i]) continue;
    const x = i % width, y = Math.floor(i / width);
    x0 = Math.min(x0,x); x1 = Math.max(x1,x);
    y0 = Math.min(y0,y); y1 = Math.max(y1,y);
  }
  return [x0,y0,x1,y1];
}

function refineMask(raw, rgb, width, height, box = maskBounds(raw, width)) {
  const area = width * height;
  if (!Number.isInteger(width) || !Number.isInteger(height) || width <= 0 || height <= 0 ||
      raw.length !== area || rgb.length !== 3 * area) throw new Error("expected matching mask and RGB");
  const internal = distances(raw, 1, BAND + 1, width, height);
  const external = distances(raw, 0, BAND, width, height);
  const seeds = interiorSeeds(raw, internal, box, width);
  if (seeds.length < 2) return {status:"outlined", seedCount:seeds.length, mask:raw, applied:false, reason:"too_few_interior_seeds"};
  const grown = new Uint8Array(area);
  const permitted = i => raw[i] === 1 || external[i] <= BAND;
  for (const seed of seeds) flood(seed, rgb, permitted, grown, width, height);
  let size = 0, changed = 0;
  for (let i = 0; i < area; i++) {
    if (raw[i] && internal[i] > BAND) grown[i] = 1;
    size += raw[i];
    changed += raw[i] !== grown[i];
  }
  const use = changed > 0 && changed <= .2 * size;
  return {status:"outlined", seedCount:seeds.length, mask:use ? grown : raw, applied:use,
    reason:use ? null : changed === 0 ? "no_change" : "change_budget", changedPixels: use ? changed : 0};
}

export {maskScore, refineMask, refineOutline};
