import fs from "node:fs";
import {performance} from "node:perf_hooks";
import {maskScore, refineMask} from "./multi-seed.mjs";

const GRID = 24;

function decode(text, width, height) {
  let answer;
  try { answer = JSON.parse(text); } catch { return {status:"invalid", mask:null}; }
  if (answer && Object.keys(answer).length === 1 &&
      ["target_absent", "ambiguous_target"].includes(answer.status)) return {...answer,mask:null};
  if (!answer || Object.keys(answer).length !== 2 || answer.status !== "outlined" ||
      !Array.isArray(answer.runs) || answer.runs.length < 2 || answer.runs.length > GRID*GRID + 1) {
    return {status:"invalid",mask:null};
  }
  const grid = new Uint8Array(GRID*GRID);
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
    const gy = Math.floor(((y+.5)*GRID)/height);
    for (let x = 0; x < width; x++) {
      const gx = Math.floor(((x+.5)*GRID)/width);
      mask[y*width+x] = grid[gy*GRID+gx];
    }
  }
  return {status:"outlined",mask};
}

function unpack(text) { return Buffer.from(text,"base64"); }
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
      wrongInstance:positives.filter(r=>r[arm].wrongInstance).length,
      pairs,bothCorrect,
    };
  };
  return {
    rows:records.length,photos:new Set(records.map(r=>r.photo_id)).size,
    positive:positives.length,background:negatives.length,
    raw:summarize("raw"),refined:summarize("refined"),none:summarize("none"),
    refinementApplied:records.filter(r=>r.refinement.applied).length,
    totalRefinementSeconds:records.reduce((seconds,row)=>seconds+row.refinement.seconds,0),
  };
}

const {cases,assets} = JSON.parse(fs.readFileSync(0,"utf8"));
for (const asset of Object.values(assets)) {
  asset.rgb = unpack(asset.rgb);
  asset.masks = Object.fromEntries(Object.entries(asset.masks).map(([id,data])=>[id,unpack(data)]));
}
const rows = cases.map(row => {
  const asset = assets[row.photo_id];
  const [width,height] = asset.size;
  const raw = decode(row.normal,width,height);
  const none = decode(row.none,width,height);
  const start = performance.now();
  const stage = raw.mask ? refineMask(raw.mask,asset.rgb,width,height) : {applied:false,seedCount:0,reason:raw.status};
  const seconds = raw.mask ? (performance.now()-start)/1000 : 0;
  const expected = row.target_id === null ? null : asset.masks[row.target_id];
  if (row.target_id !== null && !expected) throw new Error("unknown target mask: " + row.id);
  const measure = candidate => {
    if (!expected) return {status:candidate.status};
    const mask = candidate.mask ?? new Uint8Array(width*height);
    const metrics = maskScore(expected,mask,width,height);
    const donorIoU = candidate.mask ? Math.max(0,...Object.entries(asset.masks)
      .filter(([id])=>id!==row.target_id).map(([,donor])=>maskScore(donor,mask,width,height).iou)) : 0;
    return {status:candidate.status,...metrics,donorIoU,wrongInstance:donorIoU>metrics.iou,
      pass:metrics.iou>=.5 && metrics.iou>donorIoU};
  };
  const {normal: normalText, none:noneText, ...identity} = row;
  return {...identity,raw:measure(raw),refined:measure({status:raw.status,mask:stage.mask ?? raw.mask}),none:measure(none),
    refinement:{applied:stage.applied,seedCount:stage.seedCount,reason:stage.reason ?? null,seconds}};
});
const cohorts = Object.fromEntries(["en","uk"].map(language=>[language,score(rows.filter(r=>r.language===language))]));
console.log(JSON.stringify({klt:false,all:score(rows),cohorts,rows}));
