const SIDE = 448;
const AREA = SIDE * SIDE;

const fail = msg => { throw new Error(msg); };

function orientation(a, b, c) {
  return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
}

function intersects(a, b, c, d) {
  const on = (p, q, r) => q.every((v, i) => v >= Math.min(p[i], r[i]) && v <= Math.max(p[i], r[i]));
  const p = orientation(a, b, c), q = orientation(a, b, d);
  const r = orientation(c, d, a), s = orientation(c, d, b);
  return (p === 0 && on(a, c, b)) || (q === 0 && on(a, d, b)) ||
    (r === 0 && on(c, a, d)) || (s === 0 && on(c, b, d)) ||
    (p * q < 0 && r * s < 0);
}

function polygon(points) {
  if (!Array.isArray(points) || points.length < 3 || points.length > 64) fail("expected 3–64 outline points");
  const valid = points.every(p => Array.isArray(p) && p.length === 2 &&
    p.every(v => Number.isInteger(v) && v >= 0 && v < SIDE));
  if (!valid || new Set(points.map(String)).size !== points.length) fail("invalid or repeated point");
  const n = points.length;
  const twiceArea = points.reduce((sum, [x,y], i) => {
    const [u,v] = points[(i + 1) % n];
    return sum + x * v - y * u;
  }, 0);
  if (Math.abs(twiceArea) < 32) fail("outline too small");
  for (let i = 0; i < n; i++) {
    for (let j = i + 2; j < n; j++) {
      if (i === 0 && j === n - 1) continue;
      if (intersects(points[i], points[(i + 1) % n], points[j], points[(j + 1) % n])) fail("self-intersecting outline");
    }
  }
  return points;
}

function parseOutline(answer) {
  const v = typeof answer === "string" ? JSON.parse(answer) : answer;
  if (!v || Array.isArray(v) || typeof v !== "object") fail("expected an answer object");
  switch (v.status) {
    case "outlined":
      if (Object.keys(v).length !== 2 || !Object.hasOwn(v, "points")) fail("expected one points field");
      return {status: v.status, points: polygon(v.points)};
    case "target_absent":
    case "need_image":
      if (Object.keys(v).length !== 1) fail("abstention cannot include an outline");
      return {status: v.status};
    default:
      fail("unknown answer status");
  }
}

function mask(points) {
  const pixels = new Uint8Array(AREA);
  for (let y = 0; y < SIDE; y++) {
    const crossings = [];
    for (let i = 0; i < points.length; i++) {
      const [a, b] = points[i], [c, d] = points[(i + 1) % points.length];
      if ((b > y + .5) !== (d > y + .5)) crossings.push(a + (y + .5 - b) * (c - a) / (d - b));
    }
    crossings.sort((a,b) => a - b);
    for (let j = 0; j < crossings.length; j += 2) {
      const lo = Math.max(0, Math.ceil(crossings[j] - .5));
      const hi = Math.min(SIDE, Math.ceil(crossings[j + 1] - .5));
      pixels.fill(1, y * SIDE + lo, y * SIDE + hi);
    }
  }
  return pixels;
}

function outlineScore(expected, actual) {
  const a = parseOutline(expected);
  let b;
  try { b = parseOutline(actual); } catch { return {valid: false, statusCorrect: false, iou: a.status === "outlined" ? 0 : null, pass: false}; }
  const statusCorrect = a.status === b.status;
  if (a.status !== "outlined") return {valid: true, statusCorrect, iou: null, pass: statusCorrect};
  if (!statusCorrect) return {valid: true, statusCorrect, iou: 0, pass: false};
  const p = mask(a.points), q = mask(b.points);
  let intersection = 0, union = 0;
  for (let i = 0; i < AREA; i++) {
    intersection += p[i] & q[i];
    union += p[i] | q[i];
  }
  const iou = intersection / union;
  return {valid: true, statusCorrect, iou, pass: iou >= .5};
}

function overlaySvg(outline, jpegBase64) {
  const v = parseOutline(outline);
  if (v.status === "need_image") fail("supply the missing image before rendering");
  if (!/^[A-Za-z0-9+/]+={0,2}$/.test(jpegBase64) || jpegBase64.length % 4 !== 0) fail("expected base64 JPEG");
  const original = '<image width="448" height="448" href="data:image/jpeg;base64,' + jpegBase64 + '"/>';
  const shape = v.status === "outlined" ?
    '<polygon points="' + v.points.map(p => p.join(",")).join(" ") +
    '" fill="none" stroke="#ffef45" stroke-width="3" stroke-linejoin="round"/>' : "";
  return '<svg xmlns="http://www.w3.org/2000/svg" width="448" height="448" viewBox="0 0 448 448">' + original + shape + "</svg>\n";
}

function rows(config, manifest) {
  const photos = new Map(manifest.map(p => [p.id, p]));
  const data = {train: [], held: [], controls: []};
  const seen = new Set();
  for (const {photo_id, regions, absent} of config.samples) {
    const p = photos.get(photo_id);
    if (!p || p.rights !== "Public Domain" || !["train", "held"].includes(p.split) || seen.has(photo_id)) fail("invalid photo source");
    seen.add(photo_id);
    const types = [...Object.keys(regions), ...absent];
    if (new Set(types).size !== types.length) fail("duplicate target");
    for (const key of types) {
      const [en, uk] = config.targets[key];
      const positive = Object.hasOwn(regions, key);
      const gold = parseOutline(positive ? {status: "outlined", points: regions[key]} : {status: "target_absent"});
      for (const [language, name] of [["en",en], ["uk",uk]]) {
        const id = photo_id + "-" + key + "-" + language;
        const prompt = language === "en" ? "Mark " + name + " with one closed outline." : "Обведи " + name + " одним замкненим контуром.";
        const instruction = language === "en"
          ? "Return only JSON with status outlined and points [[x,y],...] on the original 448×448 canvas, or status target_absent. If no image is available, return status need_image."
          : "Поверни лише JSON зі status outlined і points [[x,y],...] у координатах полотна 448×448 або зі status target_absent. Якщо зображення немає, поверни status need_image.";
        const row = {id, image: "../real-photo-pilot-20261230/images/" + p.derivative_file,
          source_group: p.id, language, prompt: prompt + " " + instruction, target: key, answer: gold};
        data[p.split].push(row);
        if (p.split === "held" && positive) data.controls.push({...row, id: id + "-no-image", image: null, answer: {status:"need_image"}});
      }
    }
  }
  return data;
}

const rasterOutline = points => mask(polygon(points));

export {SIDE, overlaySvg, outlineScore, parseOutline, rasterOutline, rows};
