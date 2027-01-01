import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {dirname, resolve} from "node:path";
import {fileURLToPath} from "node:url";
import jpeg from "jpeg-js";
import {compare} from "./region-growth.mjs";

const dir = dirname(fileURLToPath(import.meta.url));
const read = file => readFileSync(resolve(dir, file));
const photos = new Map(JSON.parse(read("../real-photo-pilot-20261230/manifest.json")).map(p => [p.id, p]));
const held = read("held.jsonl").toString("utf8").trim().split("\n").map(JSON.parse);
const decode = row => {
  const bytes = read(row.image);
  if (createHash("sha256").update(bytes).digest("hex") !== photos.get(row.source_group).derivative_sha256)
    throw new Error("photo digest mismatch for " + row.id);
  const p = jpeg.decode(bytes, {useTArray:true, formatAsRGBA:false, tolerantDecoding:false, maxResolutionInMP:1, maxMemoryUsageInMB:32});
  if (p.width !== 448 || p.height !== 448) throw new Error("photo dimensions changed");
  return p.data;
};

const output = compare(held, decode);
const recorded = JSON.parse(read("region-growth-result.json"));
const expected = recorded.output;
if (JSON.stringify(output) !== JSON.stringify(expected)) throw new Error("region-growth result differs from checked receipt");
console.log(JSON.stringify(recorded.summary, null, 2));
