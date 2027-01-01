import {parseOutline, rasterOutline, SIDE} from "./outline.mjs";

const AREA = SIDE * SIDE;
const BAND = 10;
const TOLERANCE = 24;
const SEED_GRID = 7;

function bounds(points) {
  const xs = points.map(p => p[0]), ys = points.map(p => p[1]);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}

// Four-neighbor distance truncated at limit. The returned value is limit+1 beyond the band.
function distances(mask, from, limit) {
  const distance = new Uint8Array(AREA).fill(limit + 1);
  const queue = new Int32Array(AREA);
  let length = 0;
  for (let i = 0; i < AREA; i++) {
    if (mask[i] !== from) continue;
    const x = i % SIDE, y = (i / SIDE) | 0;
    if ((x > 0 && mask[i - 1] !== from) || (x + 1 < SIDE && mask[i + 1] !== from) ||
        (y > 0 && mask[i - SIDE] !== from) || (y + 1 < SIDE && mask[i + SIDE] !== from)) {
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
    const x = i % SIDE, y = (i / SIDE) | 0;
    if (x > 0) visit(i - 1, d);
    if (x + 1 < SIDE) visit(i + 1, d);
    if (y > 0) visit(i - SIDE, d);
    if (y + 1 < SIDE) visit(i + SIDE, d);
  }
  return distance;
}

function interiorSeeds(raw, depth, box) {
  const [x0,y0,x1,y1] = box;
  const best = new Map();
  for (let y = y0; y <= y1; y++) {
    for (let x = x0; x <= x1; x++) {
      const i = y * SIDE + x;
      if (!raw[i] || depth[i] <= BAND) continue;
      const gx = Math.floor((x - x0) * SEED_GRID / (x1 - x0 + 1));
      const gy = Math.floor((y - y0) * SEED_GRID / (y1 - y0 + 1));
      const g = gy * SEED_GRID + gx;
      if (!best.has(g) || depth[best.get(g)] < depth[i]) best.set(g, i);
    }
  }
  return [...best.values()];
}

function flood(seed, rgb, allowed, union) {
  const seen = new Uint8Array(AREA);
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
    const i = queue[u], x = i % SIDE, y = (i / SIDE) | 0;
    union[i] = 1;
    if (x > 0) visit(i - 1);
    if (x + 1 < SIDE) visit(i + 1);
    if (y > 0) visit(i - SIDE);
    if (y + 1 < SIDE) visit(i + SIDE);
  }
}

function boundary(mask) {
  const pixels = new Uint8Array(AREA);
  const indices = [];
  for (let i = 0; i < AREA; i++) {
    if (!mask[i]) continue;
    const x = i % SIDE, y = (i / SIDE) | 0;
    if (x === 0 || y === 0 || x + 1 === SIDE || y + 1 === SIDE ||
        !mask[i - 1] || !mask[i + 1] || !mask[i - SIDE] || !mask[i + SIDE]) {
      pixels[i] = 1;
      indices.push(i);
    }
  }
  return {pixels, indices};
}

function boundaryF1(gold, predicted) {
  const reference = boundary(gold), candidate = boundary(predicted);
  const matched = (list, other) => list.filter(i => {
    const x = i % SIDE, y = (i / SIDE) | 0;
    for (let dy = -3; dy <= 3; dy++) {
      if (y + dy < 0 || y + dy >= SIDE) continue;
      for (let dx = -3; dx <= 3; dx++) {
        if (dx*dx + dy*dy > 9 || x + dx < 0 || x + dx >= SIDE) continue;
        if (other[i + dy*SIDE + dx]) return true;
      }
    }
    return false;
  }).length;
  const precision = matched(candidate.indices, reference.pixels) / Math.max(1,candidate.indices.length);
  const recall = matched(reference.indices, candidate.pixels) / Math.max(1,reference.indices.length);
  return (precision + recall) > 0 ? (2 * precision * recall)/(precision + recall) : 0;
}

function maskScore(expected, predicted) {
  let hit = 0, spill = 0, missed = 0;
  for (let i = 0; i < AREA; i++) {
    if (expected[i] && predicted[i]) hit++;
    else if (predicted[i]) spill++;
    else if (expected[i]) missed++;
  }
  return {iou: hit / (hit + spill + missed), recall: hit / (hit + missed), backgroundPixels: spill, boundaryF1At3px: boundaryF1(expected,predicted)};
}

function refineOutline(answer, rgb) {
  const a = parseOutline(answer);
  if (a.status !== "outlined") return {status:a.status, seedCount:0, mask:null, applied:false};
  if (rgb.length !== AREA * 3) throw new Error("expected pinned 448x448 RGB");
  const raw = rasterOutline(a.points);
  const internal = distances(raw, 1, BAND + 1), external = distances(raw, 0, BAND);
  const seeds = interiorSeeds(raw, internal, bounds(a.points));
  if (seeds.length < 2) return {status:a.status, seedCount:seeds.length, mask:raw, applied:false, reason:"too_few_interior_seeds"};
  const grown = new Uint8Array(AREA);
  const permitted = i => raw[i] === 1 || external[i] <= BAND;
  for (const seed of seeds) flood(seed, rgb, permitted, grown);
  let size = 0, changed = 0;
  for (let i = 0; i < AREA; i++) {
    if (raw[i] && internal[i] > BAND) grown[i] = 1;
    size += raw[i];
    changed += raw[i] !== grown[i];
  }
  const use = changed > 0 && changed <= .2 * size;
  return {status:a.status, seedCount:seeds.length, mask:use ? grown : raw, applied:use,
    reason:use ? null : changed === 0 ? "no_change" : "change_budget", changedPixels: use ? changed : 0};
}

export {maskScore, refineOutline};
