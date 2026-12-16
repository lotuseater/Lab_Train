"use strict";
/* Read-only group-split / row-split memorization control for one pinned PUBLIC civic-v2 candidate.
 * Not an LLM evaluation, training gate or private-panel reader. No prompt text leaves the CLI.
 */
const fs = require("node:fs");
const crypto = require("node:crypto");
const LABELS = ["A", "B", "TIE", "UNKNOWN"];
const PINNED_BLOB = "82a013a56d118676e2faa3f8ad1211533cb30b85";
const SEED = 123456789;
const FOLDS = 5;
const MAX_FILE = 4 * 1024 * 1024;

function fail(code) { throw new Error(code); }
function numericSignature(prompt) {
  if (typeof prompt !== "string" || !prompt.length) fail("PROMPT_INVALID");
  const score = prompt.match(/^(?:Score|Бал)\s*=\s*([0-9]+)\*service\s*\+\s*([0-9]+)\*reliability\s*-\s*([0-9]+)\*cost\./m);
  const A = prompt.match(/^A:\s*service=(\?|[0-9]+);\s*reliability=(\?|[0-9]+);\s*cost=(\?|[0-9]+)\./m);
  const B = prompt.match(/^B:\s*service=(\?|[0-9]+);\s*reliability=(\?|[0-9]+);\s*cost=(\?|[0-9]+)\./m);
  if (!score || !A || !B) fail("PROMPT_NUMERIC_SHAPE");
  return [score.slice(1), A.slice(1), B.slice(1)].map(x => x.join(",")).join("|");
}
function missingPattern(signature) {
  return signature.split("|").slice(1).map(part => part.split(",").map(n => n === "?" ? "?" : ".").join("")).join("|");
}
function shuffled(n, seed) {
  const list = Array.from({length:n}, (_,i)=>i);
  let state = seed >>> 0;
  for (let i=n-1; i>0; i--) {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    const j = state % (i+1);
    [list[i],list[j]] = [list[j],list[i]];
  }
  return list;
}
function validate(rows, strict=true) {
  if (!Array.isArray(rows) || rows.length === 0 || rows.length > 5000) fail("ROW_COUNT");
  const seenIds = new Set(), groups = new Map(), signatures = new Map(), labels = Object.fromEntries(LABELS.map(x=>[x,0]));
  const features = [];
  for (const row of rows) {
    if (!row || typeof row !== "object" || Array.isArray(row) ||
        typeof row.id !== "string" || !/^[A-Za-z0-9._-]{1,130}$/.test(row.id) || seenIds.has(row.id) ||
        typeof row.group_id !== "string" || !/^civic-e2-g[0-9]{3}$/.test(row.group_id) ||
        !LABELS.includes(row.answer) || !["en", "uk"].includes(row.language) || ![0,1].includes(row.nuisance)) fail("ROW_SHAPE_OR_DUPLICATE_ID");
    seenIds.add(row.id); labels[row.answer]++;
    groups.set(row.group_id, (groups.get(row.group_id)||0)+1);
    const signature = numericSignature(row.prompt);
    const existing = signatures.get(signature);
    if (existing && (existing.group !== row.group_id || existing.label !== row.answer)) fail("NUMERIC_SIGNATURE_CONFLICT");
    if (!existing) signatures.set(signature,{group:row.group_id,label:row.answer,n:0});
    signatures.get(signature).n++;
    features.push({group:row.group_id,label:row.answer,signature,pattern:missingPattern(signature)});
  }
  if (strict && (rows.length !== 1536 || groups.size !== 48 || signatures.size !== 384 ||
      [...groups.values()].some(n=>n!==32) || [...signatures.values()].some(x=>x.n!==4) ||
      LABELS.some(y=>labels[y]!==384))) fail("PINNED_POPULATION_MISMATCH");
  return {features, groups:[...groups.keys()].sort(), signatures, labels};
}
function assignedRowFolds(n) {
  const folds = new Array(n);
  shuffled(n, SEED).forEach((row,position)=>folds[row]=position%FOLDS);
  return folds;
}
function assignedGroupFolds(features, groups) {
  const byGroup = new Map();
  shuffled(groups.length, SEED).forEach((groupIndex,position)=>byGroup.set(groups[groupIndex],position%FOLDS));
  return features.map(x=>byGroup.get(x.group));
}
function evaluate(features,folds) {
  const samples=[];
  for(let fold=0;fold<FOLDS;fold++) {
    const memory = new Map(), patterns = new Map();
    for(let i=0;i<features.length;i++) {
      if(folds[i]===fold)continue;
      const r=features[i];
      if(memory.has(r.signature) && memory.get(r.signature)!==r.label)fail("MEMO_CONFLICT");
      memory.set(r.signature,r.label);
      if(!patterns.has(r.pattern))patterns.set(r.pattern,Object.fromEntries(LABELS.map(l=>[l,0])));
      patterns.get(r.pattern)[r.label]++;
    }
    let total=0,correct=0,memoHits=0;
    for(let i=0;i<features.length;i++) {
      if(folds[i]!==fold)continue;
      const r=features[i];
      const matched=memory.has(r.signature);
      const vote=patterns.get(r.pattern)||{};
      const fallback=LABELS.slice().sort((x,y)=>(vote[y]||0)-(vote[x]||0)||LABELS.indexOf(x)-LABELS.indexOf(y))[0];
      const prediction=matched?memory.get(r.signature):fallback;
      total++;
      if(matched)memoHits++;
      if(prediction===r.label)correct++;
    }
    samples.push({fold, rows:total, correct, memo_hits:memoHits});
  }
  const total=samples.reduce((s,x)=>s+x.rows,0), correct=samples.reduce((s,x)=>s+x.correct,0), memo=samples.reduce((s,x)=>s+x.memo_hits,0);
  return {rows:total,correct,accuracy:correct/total,memo_hits:memo,memo_rate:memo/total,folds:samples};
}
function analyze(rows, strict=true) {
  const v=validate(rows,strict);
  const row=evaluate(v.features,assignedRowFolds(rows.length));
  const group=evaluate(v.features,assignedGroupFolds(v.features,v.groups));
  return {schema:"lab.civic-split-baseline.v1",source:"public_civic_v2_prompt_numeric_only",seed:SEED,fold_count:FOLDS,
    population:{rows:rows.length,scenario_groups:v.groups.length,numeric_signatures:v.signatures.size,label_counts:v.labels},
    row_split:row,group_disjoint_split:group,
    interpretation:"Exact numerical-input lookup with missingness-majority fallback; no arithmetic or model was trained. The row split leaks repeated numeric questions; compare real models on group-disjoint withheld scenarios.",
    admission:"none"};
}
function main(argv) {
  if(argv.length!==3)fail("USAGE: node audit_civic_split_leakage.cjs path/to/public/train-candidates.jsonl");
  const path=argv[2],st=fs.lstatSync(path);
  if(!st.isFile()||st.isSymbolicLink()||st.size>MAX_FILE)fail("INPUT_NOT_REGULAR_OR_TOO_LARGE");
  const raw=fs.readFileSync(path);
  const blob=crypto.createHash("sha1").update(Buffer.from("blob "+raw.length+"\0")).update(raw).digest("hex");
  if(blob!==PINNED_BLOB)fail("PINNED_GIT_BLOB_MISMATCH");
  const text=raw.toString("utf8");
  if(!text.endsWith("\n"))fail("MISSING_FINAL_NEWLINE");
  const lines=text.trimEnd().split("\n");
  if(lines.length!==1536)fail("ROW_COUNT");
  const rows=lines.map(s=>JSON.parse(s));
  const result=analyze(rows,true);
  result.source_git_blob=blob;
  console.log(JSON.stringify(result));
}
if(require.main===module){try{main(process.argv);}catch(e){console.error("audit_civic_split_leakage: "+e.message);process.exitCode=2;}}
module.exports={numericSignature,missingPattern,shuffled,validate,assignedRowFolds,assignedGroupFolds,evaluate,analyze};
