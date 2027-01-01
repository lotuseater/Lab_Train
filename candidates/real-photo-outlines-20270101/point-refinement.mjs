import {spawnSync} from "node:child_process";
import {refineMask} from "./multi-seed.mjs";

// The executable is a local CLI option only, never a field of a model response.
export function refinePointMask(raw, rgb, width, height, grid, anchor, executable) {
  if (!Number.isInteger(anchor) || anchor < 0 || anchor >= raw.length)
    throw new Error("invalid source anchor");
  const fallback = reason => ({mask:raw, applied:false, seedCount:0, reason, changedPixels:0});
  if (!raw[anchor]) return fallback("raw_anchor_miss");
  if (!executable) {
    const result = refineMask(raw, rgb, width, height);
    return result.mask[anchor] ? result : fallback("anchor_veto");
  }
  const run = spawnSync(executable, [width,height,grid,anchor].map(String), {
    input: Buffer.concat([raw,rgb]), maxBuffer:raw.length + 65536, timeout:30000,
  });
  if (run.error || run.status !== 0)
    throw run.error ?? new Error("adaptive filter failed: " + run.stderr.toString());
  const end = run.stdout.indexOf(10);
  if (end < 0 || run.stdout.length !== end + 1 + raw.length)
    throw new Error("bad adaptive filter frame");
  const info = JSON.parse(run.stdout.subarray(0,end).toString());
  const mask = run.stdout.subarray(end+1);
  let changed = 0;
  for (let i = 0; i < mask.length; i++) {
    if (mask[i] > 1) throw new Error("bad adaptive mask");
    changed += Number(mask[i] !== raw[i]);
  }
  const applied = info.reason === "applied";
  if (!mask[anchor] || (applied ? !changed || changed !== info.proposed || changed > info.budget : changed))
    throw new Error("adaptive filter violated mask contract");
  return {mask, applied, seedCount:0, reason:applied ? null : info.reason, changedPixels:changed, info};
}
