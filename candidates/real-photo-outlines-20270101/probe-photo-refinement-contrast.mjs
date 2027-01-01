import fs from "node:fs";
import {maskScore, refineMask} from "./multi-seed.mjs";

function contrastingEdges(mask, rgb, width, height) {
  let hits = 0, contrast = 0;
  const edge = (left, right) => {
    if (mask[left] === mask[right]) return;
    hits++;
    for (let channel = 0; channel < 3; channel++) {
      contrast += Math.abs(rgb[left*3+channel] - rgb[right*3+channel]);
    }
  };
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const at = y*width+x;
      if (x+1 < width) edge(at,at+1);
      if (y+1 < height) edge(at,at+width);
    }
  }
  return hits ? contrast/(3*hits) : 0;
}

function sourceMask(encoded, grid, width, height) {
  const packed = Buffer.from(encoded,"base64");
  if (packed.length !== grid*grid) throw new Error("bad compact mask size");
  const out = new Uint8Array(width*height);
  for (let y=0; y<height; y++) {
    const yp = Math.floor((y+.5)*grid/height);
    for (let x=0; x<width; x++) {
      const xp = Math.floor((x+.5)*grid/width);
      out[y*width+x] = packed[yp*grid+xp];
    }
  }
  return out;
}

function mean(values) { return values.reduce((a,b)=>a+b,0)/values.length; }
const {cases,assets} = JSON.parse(fs.readFileSync(0,"utf8"));
const records = cases.flatMap(row => [24,48].map(grid => {
  const asset = assets[row.photo];
  const [width,height] = asset.size;
  const rgb = Buffer.from(asset.rgb,"base64");
  const raw = sourceMask(row[String(grid)],grid,width,height);
  const base = refineMask(raw,rgb,width,height);
  const anchor = row.anchor[1]*width+row.anchor[0];
  const initial = contrastingEdges(raw,rgb,width,height);
  const candidate = contrastingEdges(base.mask,rgb,width,height);
  const gate = base.applied && raw[anchor] && base.mask[anchor] &&
    candidate >= initial*1.10 && candidate-initial >= 3;
  const expected = Buffer.from(row.gold,"base64");
  return {
    photo:row.photo, target:row.id, grid, gate:Boolean(gate), applied:base.applied,
    rawContrast:initial, refinedContrast:candidate,
    raw:maskScore(expected,raw,width,height),
    refined:maskScore(expected,base.mask,width,height),
    gated:maskScore(expected,gate?base.mask:raw,width,height),
  };
}));
const averages = (rows, arm) => ({
  iou:mean(rows.map(row=>row[arm].iou)),
  boundaryF1At3px:mean(rows.map(row=>row[arm].boundaryF1At3px)),
  spill:mean(rows.map(row=>row[arm].backgroundPixels)),
  belowRaw:rows.filter(row=>row[arm].iou<row.raw.iou).length,
  aboveRaw:rows.filter(row=>row[arm].iou>row.raw.iou).length,
});
const summary = Object.fromEntries([24,48].map(grid => {
  const rows = records.filter(row=>row.grid===grid);
  const photos = [...new Set(rows.map(row=>row.photo))];
  const clusters = Object.fromEntries(["refined","gated"].map(arm => {
    const shifts = photos.map(photo=>mean(rows.filter(row=>row.photo===photo).map(row=>row[arm].iou-row.raw.iou)));
    return [arm,{wins:shifts.filter(v=>v>1e-12).length,losses:shifts.filter(v=>v< -1e-12).length}];
  }));
  return [grid,{rows:rows.length,photos:photos.length,
    raw:averages(rows,"raw"),refined:averages(rows,"refined"),gated:averages(rows,"gated"),
    existingApplied:rows.filter(row=>row.applied).length,gateAccepted:rows.filter(row=>row.gate).length,
    clusters}];
}));
console.log(JSON.stringify({summary,records}));
