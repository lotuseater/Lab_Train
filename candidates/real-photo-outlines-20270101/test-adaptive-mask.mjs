// node test-adaptive-mask.mjs /path/to/adaptive-mask
import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {refineMask, maskScore} from "./multi-seed.mjs";
import {refinePointMask} from "./point-refinement.mjs";

const exe = process.argv[2];
assert.ok(exe);
const raw = new Uint8Array(10000), rgb = Buffer.alloc(30000);
for (let y = 25; y < 75; y++) {
  raw.fill(1, 100*y+25, 100*y+75);
  rgb.fill(240, 3*(100*y+27), 3*(100*y+75));
}
const point = 5025, center = 5050;
const legacy = refineMask(raw,rgb,100,100);
assert.equal(legacy.changedPixels,100);
assert.equal(legacy.mask[point],0);
assert.equal(maskScore(raw,legacy.mask,100,100).iou,.96);
const run = (a,grid=24,input=rgb) => refinePointMask(raw,input,100,100,grid,a,exe);
for (const result of [refinePointMask(raw,rgb,100,100,24,point),run(point)]) {
  assert.equal(result.reason,"anchor_veto");
  assert.deepEqual(Buffer.from(result.mask),Buffer.from(raw));
}
assert.equal(run(0).reason,"raw_anchor_miss");
assert.throws(()=>run(-1));
assert.equal(run(center).reason,"change_budget");
// A one-pixel displacement is below the budget. The anchor still has veto power.
const step = Buffer.from(rgb);
for (let y=25; y<75; y++) step.fill(240,3*(100*y+26),3*(100*y+27));
assert.equal(run(point,24,step).reason,"anchor_veto");
const corrected = run(center,24,step);
assert.ok(corrected.applied);
assert.equal(corrected.changedPixels,46);
assert.equal(corrected.mask[center],1);
assert.ok(maskScore(raw.map((p,i)=>Number(p && i%100>=26)),corrected.mask,100,100).iou>.99);
assert.equal(run(center,48).reason,"no_supported_shift");
assert.equal(run(center,64).reason,"insufficient_scale");
assert.equal(run(center,24,Buffer.alloc(30000)).reason,"no_supported_shift");
// Two competing transitions of equal strength inside the search interval.
const stripe = Buffer.alloc(30000);
for (let y=0; y<100; y++) stripe.fill(255,3*(100*y+24),3*(100*y+26));
assert.equal(run(center,24,stripe).reason,"no_supported_shift");
const shrunken = Buffer.alloc(30000);
for (let y=27; y<73; y++) shrunken.fill(255,3*(100*y+27),3*(100*y+73));
assert.equal(run(center,24,shrunken).reason,"change_budget");

for (const [args,input] of [
  [[100,100,24,center],raw], [[100,100,24,10000],Buffer.concat([raw,rgb])],
  [[100,100,48,center],Buffer.concat([Buffer.alloc(raw.length,2),rgb])],
  [[100,100,64,center],Buffer.concat([raw,rgb,Buffer.alloc(1)])],
  [[2147483647,2147483647,24,0],raw],
]) assert.equal(spawnSync(exe,args.map(String),{input}).status,2);

// Frame edges, aspect ratios, tiny masks and disconnected islands.
let state=23;
function random(n) {
  state = (Math.imul(1664525,state)+1013904223)>>>0;
  return state%n;
}
for (let k=0; k<96; k++) {
  const w=1+random(240), h=1+random(200), grid=[24,48,64][k%3];
  const mask=new Uint8Array(w*h), pixels=Buffer.alloc(3*w*h);
  const a=random(w*h);
  for (let i=0; i<w*h; i++) {
    mask[i]=Number(i%w < .65*w || i%w > .90*w);
    pixels.fill(i%w < .65*w-1 ? 210 : random(20),3*i,3*i+3);
  }
  mask[a]=1;
  const original=mask.slice();
  const r=refinePointMask(mask,pixels,w,h,grid,a,exe);
  assert.deepEqual(mask,original);
  assert.equal(r.mask[a],1);
  if (!r.applied) assert.deepEqual(Buffer.from(r.mask),Buffer.from(original));
  assert.ok(r.changedPixels <= .08*mask.reduce((s,v)=>s+v,0));
}
console.log("anchor, uncertainty, budget, malformed frames and 96 deterministic cases passed");
