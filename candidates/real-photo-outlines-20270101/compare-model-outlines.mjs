import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {dirname, resolve} from "node:path";
import {fileURLToPath} from "node:url";
import jpeg from "jpeg-js";
import {parseOutline, rasterOutline, outlineScore, SIDE} from "./outline.mjs";
import {maskScore, refineOutline} from "./multi-seed.mjs";
import {nativeProposal} from "./native-proposal.mjs";

const dir = dirname(fileURLToPath(import.meta.url));
const read = file => readFileSync(resolve(dir, file));
const jsonl = text => text.trim().split("\n").filter(Boolean).map(line => JSON.parse(line));
const held = jsonl(read("held.jsonl").toString("utf8"));
const controls = jsonl(read("controls.jsonl").toString("utf8"));
const expected = [...held, ...controls];
const photos = new Map(JSON.parse(read("../real-photo-pilot-20261230/manifest.json")).map(p => [p.id, p]));
const all = jsonl(readFileSync(process.argv[2], "utf8"));
const predicted = new Map(all.map(p => [p.id,p]));
if (predicted.size !== all.length) throw new Error("duplicate prediction id");
const ids = new Set(expected.map(r => r.id));
if ([...predicted.keys()].some(id => !ids.has(id))) throw new Error("prediction id outside the held panel");
const checkpoint = new Set(all.map(p => JSON.stringify([p.model,p.revision,p.device,p.cap,p.smoke,p.proposal_box === true])));
if (checkpoint.size !== 1) throw new Error("expected one explicitly labelled model run");
const [model, revision, device, cap, smoke, proposalBox] = JSON.parse([...checkpoint][0]);
if (!model || !Number.isInteger(cap) || !["cpu","cuda"].includes(device) || typeof smoke !== "boolean")
  throw new Error("model, token cap, device and smoke flag must be recorded");
if (!smoke && predicted.size !== expected.length) throw new Error("full evaluation must cover all held and control IDs");
const cache = new Map();
const rgb = row => {
  if (!cache.has(row.image)) {
    const bytes = read(row.image);
    const sha = createHash("sha256").update(bytes).digest("hex");
    if (sha !== photos.get(row.source_group)?.derivative_sha256) throw new Error("photo digest mismatch: " + row.id);
    const photo = jpeg.decode(bytes,{useTArray:true,formatAsRGBA:false,tolerantDecoding:false,maxResolutionInMP:1,maxMemoryUsageInMB:32});
    if (photo.width !== SIDE || photo.height !== SIDE) throw new Error("wrong photo size");
    cache.set(row.image, photo.data);
  }
  return cache.get(row.image);
};

const results = expected.filter(row => !smoke || predicted.has(row.id)).map(row => {
  const p = predicted.get(row.id);
  const proposal = nativeProposal(p.answer);
  const pointHit = row.answer.status === "outlined" && proposal?.kind === "point"
    ? rasterOutline(row.answer.points)[proposal.xy[1] * SIDE + proposal.xy[0]] === 1 : null;
  const effective = proposalBox && proposal?.kind === "box" ? proposal.outline : p.answer;
  const raw = outlineScore(row.answer,effective);
  const result = {id:row.id, status:row.answer.status, raw, refined:{...raw}, applied:false,
    generationSeconds:p.seconds, generatedTokens:p.new_tokens, proposalKind:proposal?.kind ?? null, pointHit};
  if (!row.image || row.answer.status !== "outlined" || !raw.valid || !raw.statusCorrect) return result;
  const answer = parseOutline(effective);
  const gold = rasterOutline(row.answer.points);
  const r0 = maskScore(gold,rasterOutline(answer.points));
  const begin = performance.now();
  const m = refineOutline(answer,rgb(row));
  const elapsed = performance.now() - begin;
  const r1 = maskScore(gold,m.mask);
  return {...result, raw:{...raw,...r0}, refined:{...raw,...r1,pass:r1.iou >= .5},
    applied:m.applied, refusal:m.reason, seeds:m.seedCount, refinementMs:elapsed};
});

function mean(items) {return items.length ? items.reduce((a,b) => a+b,0)/items.length : null;}
const summary = {};
for (const status of ["outlined","target_absent","need_image"]) {
  const rows = results.filter(r => r.status === status);
  summary[status] = {n:rows.length, rawPassed:rows.filter(r => r.raw.pass).length,
    refinedPassed:rows.filter(r => r.refined.pass).length, validResponses:rows.filter(r => r.raw.valid).length};
  if (status === "outlined") {
    const selected = rows.filter(r => r.raw.valid && r.raw.statusCorrect);
    Object.assign(summary[status],{
      rawMeanIoU:mean(rows.map(r=>r.raw.iou)), refinedMeanIoU:mean(rows.map(r=>r.refined.iou)),
      rawMeanBoundaryF1At3px:mean(rows.map(r=>r.raw.boundaryF1At3px ?? 0)),
      refinedMeanBoundaryF1At3px:mean(rows.map(r=>r.refined.boundaryF1At3px ?? 0)),
      selected: selected.length, refined:rows.filter(r=>r.applied).length,
      rawMeanSpillOnSelected:mean(selected.map(r=>r.raw.backgroundPixels)),
      refinedMeanSpillOnSelected:mean(selected.map(r=>r.refined.backgroundPixels)),
      meanRefinementMs:mean(selected.map(r=>r.refinementMs)),
    });
  }
}

const scored = new Map(results.map(r=>[r.id,r]));
const pairs = {samePromptChangedPhoto:[],samePhotoChangedTarget:[]};
for (let i=0;i<held.length;i++) {
  const a=held[i];
  for (const b of held.slice(i+1)) {
    if (a.language!==b.language || !scored.has(a.id) || !scored.has(b.id)) continue;
    if (a.prompt===b.prompt && a.image!==b.image && a.answer.status!==b.answer.status)
      pairs.samePromptChangedPhoto.push([a.id,b.id]);
    if (a.image===b.image && a.target!==b.target &&
        a.answer.status==="outlined" && b.answer.status==="outlined" && outlineScore(a.answer,b.answer).iou < .1)
      pairs.samePhotoChangedTarget.push([a.id,b.id]);
  }
}
for (const name of Object.keys(pairs)) {
  const items=pairs[name];
  pairs[name]={n:items.length,rawBoth:items.filter(pair=>pair.every(id=>scored.get(id).raw.pass)).length,
    refinedBoth:items.filter(pair=>pair.every(id=>scored.get(id).refined.pass)).length};
}
console.log(JSON.stringify({model,revision,device,maxNewTokens:cap,smoke,proposalBox,actualRows:results.length,
  expectedRows:expected.length,meanGenerationSeconds:mean(results.map(r=>r.generationSeconds)),summary,pairs,results},null,2));
