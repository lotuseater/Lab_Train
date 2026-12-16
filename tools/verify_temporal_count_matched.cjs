#!/usr/bin/env node
"use strict";
// Run the exact published CLI programs and verify their deterministic results.
// Public source only. No writes, external requests, credentials, native Lab or model calls.
const assert=require("node:assert/strict");
const fs=require("node:fs"), path=require("node:path"), crypto=require("node:crypto");
const {spawnSync}=require("node:child_process");
const root=path.resolve(__dirname,".."), dir=path.join(root,"candidates/temporal-count-matched-20261213");
function blob(name,sha){
  const file=path.join(dir,name);
  assert(fs.lstatSync(file).isFile(),"nonregular input "+name);
  const b=fs.readFileSync(file);
  assert.equal(crypto.createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex"),sha,"Git blob mismatch "+name);
  return b;
}
const m=JSON.parse(blob("manifest.json","0153012499dbf5584175b6e590214e8ab9eefaae"));
assert.equal(m.status,"public_train_candidate_not_admitted");
assert.equal(m.files.length,7);
assert.equal(new Set(m.files.map(x=>x.path)).size,7);
for(const p of m.files){
  assert(/^[a-zA-Z0-9_-]+\.(jsonl|json|cjs|md)$/.test(p.path),"invalid pin path");
  blob(p.path,p.git_blob);
}
blob("structural-audit.cjs","6d89b46ea1fc18b172409104b0998186811fd1af");
const expectedStructure=JSON.parse(blob("structural-audit.json","9330a2d8551a427d58f9d4d377855c0b6e12f521"));
const expectedGeneration=JSON.parse(fs.readFileSync(path.join(dir,"audit.json"),"utf8"));
function cli(name,args=[]){
  const r=spawnSync(process.execPath,[path.join(dir,name),...args],{cwd:root,encoding:"utf8",timeout:30000,maxBuffer:4*1024*1024});
  assert.ifError(r.error);
  assert.equal(r.status,0,name+" exit status: "+r.stderr);
  assert.equal(r.stderr,"",name+" stderr");
  return JSON.parse(r.stdout);
}
const generation=cli("generate.cjs");
for(const [k,v] of Object.entries(generation.result))assert.deepEqual(v,expectedGeneration[k],"generator result "+k);
assert.deepEqual(generation.attempts,expectedGeneration.attempts);
const g=require(path.join(dir,"generate.cjs")), out=g.generate(), regenerated=g.filesOf(out);
for(const p of m.files.filter(p=>p.path.endsWith(".jsonl"))){
  assert(Buffer.from(regenerated[p.path],"utf8").equals(blob(p.path,p.git_blob)),"generator byte replay "+p.path);
}
assert.equal(generation.result.rows,768);
assert.equal(generation.result.semantic_scenarios,384);
assert.equal(generation.result.contrast_triplets,128);
const structure=cli("structural-audit.cjs",[root]);
for(const [k,v] of Object.entries(structure))assert.deepEqual(v,expectedStructure[k],"structural result "+k);
assert.equal(structure.unconditional_signed_component_oracle_correct,384);
assert.equal(structure.exact_component_formula_checks,384);
console.log(JSON.stringify({status:"pass",node:process.version,pinned_candidate_files:7,pinned_structural_files:2,byte_identical_jsonl:4,cli_programs:2,rows:768,semantic_groups:384,matched_triplets:128,structural_oracle_correct:384,candidate_admission:"not_granted"}));
