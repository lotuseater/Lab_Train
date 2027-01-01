import {photoOutcomes} from "./photo-outcomes.mjs";
import fs from "node:fs";
import {performance} from "node:perf_hooks";
import {deflateRawSync} from "node:zlib";
import {maskScore} from "./multi-seed.mjs";
import {refinePointMask} from "./point-refinement.mjs";

const adaptive = process.argv[2];

function decode(text, stop, width, height, gridSize) {
  if (stop !== "eos") return {status:"incomplete",mask:null};
  let answer;
  try { answer = JSON.parse(text); } catch { return {status:"invalid", mask:null}; }
  if (answer && Object.keys(answer).length === 1 &&
      ["target_absent", "ambiguous_target"].includes(answer.status)) return {...answer,mask:null};
  if (!answer || Object.keys(answer).length !== 2 || answer.status !== "outlined" ||
      !Array.isArray(answer.runs) || answer.runs.length < 2 || answer.runs.length > gridSize*gridSize + 1) {
    return {status:"invalid",mask:null};
  }
  const grid = new Uint8Array(gridSize*gridSize);
  let offset = 0;
  for (const [index,length] of answer.runs.entries()) {
    if (!Number.isInteger(length) || length < (index ? 1 : 0) || offset + length > grid.length)
      return {status:"invalid",mask:null};
    if (index % 2) grid.fill(1,offset,offset+length);
    offset += length;
  }
  if (offset !== grid.length) return {status:"invalid",mask:null};
  const mask = new Uint8Array(width*height);
  for (let y = 0; y < height; y++) {
    const gy = Math.floor(((y+.5)*gridSize)/height);
    for (let x = 0; x < width; x++) {
      const gx = Math.floor(((x+.5)*gridSize)/width);
      mask[y*width+x] = grid[gy*gridSize+gx];
    }
  }
  return {status:"outlined",mask};
}

function unpack(text) { return Buffer.from(text,"base64"); }
function sourcePixel(anchor, side) {
  const scaled = anchor * (side - 1);
  const whole = Math.floor(scaled / 1000), rest = scaled % 1000;
  return whole + Number(rest > 500 || (rest === 500 && whole % 2 === 1));
}
function average(values) { return values.length ? values.reduce((a,b)=>a+b,0)/values.length : null; }

function score(records) {
  const positives = records.filter(row=>row.target_id !== null);
  const negatives = records.filter(row=>row.target_id === null);
  const groups = new Map();
  for (const row of positives) {
    if (!groups.has(row.group)) groups.set(row.group,[]);
    groups.get(row.group).push(row);
  }
  const summarize = arm => {
    let pairs = 0, bothCorrect = 0;
    for (const group of groups.values()) {
      for (let i = 0; i < group.length; i++) {
        for (let j = i+1; j < group.length; j++) {
          if (group[i].target_id === group[j].target_id) continue;
          pairs++;
          bothCorrect += Number(group[i][arm].pass && group[j][arm].pass);
        }
      }
    }
    return {
      meanIoU:average(positives.map(r=>r[arm].iou)),
      meanBoundaryF1At3px:average(positives.map(r=>r[arm].boundaryF1At3px)),
      meanRecall:average(positives.map(r=>r[arm].recall)),
      meanSpillPixels:average(positives.map(r=>r[arm].backgroundPixels)),
      positiveCorrect:positives.filter(r=>r[arm].pass).length,
      backgroundCorrect:negatives.filter(r=>r[arm].status === "target_absent").length,
      backgroundFalseOutlines:negatives.filter(r=>r[arm].status === "outlined").length,
      invalid:records.filter(r=>r[arm].status === "invalid").length,
      incomplete:records.filter(r=>r[arm].status === "incomplete").length,
      wrongInstance:positives.filter(r=>r[arm].wrongInstance).length,
      positiveAnchorHits:positives.filter(r=>r[arm].anchorHit).length,
      pairs,bothCorrect,
    };
  };
  return {
    photoMacro:photoOutcomes(records),
    rows:records.length,photos:new Set(records.map(r=>r.photo_id)).size,
    positive:positives.length,background:negatives.length,
    raw:summarize("raw"),refined:summarize("refined"),none:summarize("none"),
    refinementApplied:records.filter(r=>r.refinement.applied).length,
    totalRefinementSeconds:records.reduce((seconds,row)=>seconds+row.refinement.seconds,0),
  };
}

const {cases,assets,grid,exportEdits = false} = JSON.parse(fs.readFileSync(0,"utf8"));
if (![24,48,64].includes(grid)) throw new Error("unsupported mask grid");
for (const asset of Object.values(assets)) {
  asset.rgb = unpack(asset.rgb);
  asset.masks = Object.fromEntries(Object.entries(asset.masks).map(([id,data])=>[id,unpack(data)]));
}
const edits = [];
const rows = cases.map(row => {
  const asset = assets[row.photo_id];
  const [width,height] = asset.size;
  const raw = decode(row.normal,row.normal_stop,width,height,grid);
  const none = decode(row.none,row.none_stop,width,height,grid);
  if (!Array.isArray(row.anchor) || row.anchor.length !== 2 ||
      row.anchor.some(v => !Number.isInteger(v) || v < 0 || v > 1000)) throw new Error("bad anchor");
  const selectedPixel = sourcePixel(row.anchor[1],height)*width + sourcePixel(row.anchor[0],width);
  const start = performance.now();
  const stage = raw.mask ? refinePointMask(raw.mask,asset.rgb,width,height,grid,selectedPixel,adaptive) : {applied:false,seedCount:0,reason:raw.status};
  const seconds = raw.mask ? (performance.now()-start)/1000 : 0;
  const expected = row.target_id === null ? null : asset.masks[row.target_id];
  if (row.target_id !== null && !expected) throw new Error("unknown target mask: " + row.id);
  const measure = candidate => {
    const anchorHit = Boolean(candidate.mask?.[selectedPixel]);
    if (!expected) return {status:candidate.status,anchorHit,
      selectedPixels:candidate.mask?.reduce((n,p) => n+p, 0) ?? 0};
    const mask = candidate.mask ?? new Uint8Array(width*height);
    const metrics = maskScore(expected,mask,width,height);
    const donorIoU = candidate.mask ? Math.max(0,...Object.entries(asset.masks)
      .filter(([id])=>id!==row.target_id).map(([,donor])=>maskScore(donor,mask,width,height).iou)) : 0;
    return {status:candidate.status,anchorHit,...metrics,donorIoU,wrongInstance:donorIoU>metrics.iou,
      pass:metrics.iou>=.5 && metrics.iou>donorIoU};
  };
  const refined = {status:raw.status,mask:stage.mask ?? raw.mask};
  if (exportEdits && raw.mask?.[selectedPixel]) {
    const compact = mask => deflateRawSync(mask).toString("base64");
    edits.push({id:row.id,photo_id:row.photo_id,raw:compact(raw.mask),refined:compact(refined.mask)});
  }
  const {normal, none: noPhoto, ...identity} = row;
  return {...identity,sourcePixels:width*height,targetPixels:expected?.reduce((n,p) => n+p, 0) ?? null,
    raw:measure(raw),refined:measure(refined),none:measure(none),
    refinement:{applied:stage.applied,seedCount:stage.seedCount,reason:stage.reason ?? null,seconds,info:stage.info}};
});
const cohorts = Object.fromEntries(["en","uk"].map(language=>[language,score(rows.filter(r=>r.language===language))]));
console.log(JSON.stringify({klt:false,grid,refiner:adaptive ? "adaptive-v1" : "multi-seed-anchor-guard",all:score(rows),cohorts,rows,...(exportEdits ? {edits} : {})}));
