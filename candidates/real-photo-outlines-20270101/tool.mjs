import {createHash} from "node:crypto";
import {readFileSync, writeFileSync} from "node:fs";
import {dirname, resolve} from "node:path";
import {fileURLToPath} from "node:url";
import {outlineScore, overlaySvg, rows} from "./outline.mjs";
import {scorePairs, trainingLocationPrior} from "./panel.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const readText = file => readFileSync(file, "utf8");
const parse = file => JSON.parse(readText(file));
const ndjson = items => items.map(row => JSON.stringify(row)).join("\n") + "\n";
const photoManifest = parse(resolve(here, "../real-photo-pilot-20261230/manifest.json"));
const data = rows(parse(resolve(here, "regions.json")), photoManifest);
const photoById = new Map(photoManifest.map(photo => [photo.id, photo]));
const digest = bytes => createHash("sha256").update(bytes).digest("hex");

function verifiedJpeg(row) {
  if (!row.image) throw new Error("this control has no image");
  const bytes = readFileSync(resolve(here, row.image));
  const expected = photoById.get(row.source_group)?.derivative_sha256;
  if (digest(bytes) !== expected) throw new Error("photo digest mismatch: " + row.id);
  return bytes;
}

function verify() {
  for (const [split, items] of Object.entries(data)) {
    if (ndjson(items) !== readText(resolve(here, split + ".jsonl"))) throw new Error("row file changed: " + split);
    for (const row of items) {
      if (row.image) verifiedJpeg(row);
      if (!outlineScore(row.answer, JSON.stringify(row.answer)).pass) throw new Error("invalid gold: " + row.id);
    }
  }
  const left = data.held.find(row => row.id === "photo-07-tree_trunk_left-en");
  const right = data.held.find(row => row.id === "photo-07-tree_trunk_right-en");
  if (left.image !== right.image || outlineScore(left.answer, right.answer).iou !== 0) throw new Error("invalid same-photo target control");
  const bird = data.held.find(row => row.id === "photo-03-animal-en");
  const empty = data.held.find(row => row.id === "photo-11-animal-en");
  if (bird.prompt !== empty.prompt || bird.image === empty.image || outlineScore(bird.answer, empty.answer).pass) throw new Error("invalid photo-swap control");
  return Object.fromEntries(Object.entries(data).map(([key, points]) => [key, points.length]));
}

function evaluate(lookup) {
  const scored = [...data.held, ...data.controls].map(row => {
    const answer = lookup(row);
    return {id: row.id, sourceGroup: row.source_group, language: row.language, referenceStatus: row.answer.status,
      ...outlineScore(row.answer, answer), hasPrediction: answer !== undefined};
  });
  const byStatus = {};
  for (const status of ["outlined", "target_absent", "need_image"]) {
    const cohort = scored.filter(row => row.referenceStatus === status);
    byStatus[status] = {rows: cohort.length, supplied: cohort.filter(row => row.hasPrediction).length,
      passed: cohort.filter(row => row.pass).length, wellFormed: cohort.filter(row => row.valid).length};
    if (status === "outlined") byStatus[status].meanIou = cohort.reduce((sum, row) => sum + row.iou, 0) / cohort.length;
  }
  return {byStatus, pairs: scorePairs(data.held, lookup), rows: scored};
}

function readPredictions(predictionFile) {
  const rows = readText(predictionFile).trim().split("\n").filter(Boolean).map(line => JSON.parse(line));
  const predictions = new Map(rows.map(row => [row.id, row.answer]));
  if (predictions.size !== rows.length) throw new Error("duplicate prediction id");
  const allowed = new Set([...data.held, ...data.controls].map(row => row.id));
  for (const id of predictions.keys()) {
    if (!allowed.has(id)) throw new Error("unexpected evaluation id: " + id);
  }
  return row => predictions.get(row.id);
}

const [command, arg, out, prediction] = process.argv.slice(2);
switch (command) {
  case "verify":
    console.log(JSON.stringify(verify()));
    break;
  case "score":
    console.log(JSON.stringify(evaluate(readPredictions(arg)), null, 2));
    break;
  case "baseline":
    console.log(JSON.stringify(evaluate(trainingLocationPrior(data.train)), null, 2));
    break;
  case "render": {
    const row = [...data.train, ...data.held].find(item => item.id === arg);
    if (!row || !out) throw new Error("render ROW_ID OUT.svg [PREDICTION.json]");
    const answer = prediction ? parse(prediction) : row.answer;
    writeFileSync(out, overlaySvg(answer, verifiedJpeg(row).toString("base64")));
    break;
  }
  default: throw new Error("use verify, baseline, score PREDICTIONS.jsonl, or render ROW_ID OUT.svg [PREDICTION.json]");
}
