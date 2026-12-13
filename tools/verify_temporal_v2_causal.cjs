#!/usr/bin/env node
"use strict";
// Actual public temporal-v2 data/source/target/prefix read-back, no model training.
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const root=path.resolve(__dirname,"..");
const SRC=path.join(__dirname,"reviews/temporal-v2-sidecar-intake-20261213.cjs");
const PINS=path.join(__dirname,"reviews/temporal-v2-sidecar-intake-20261213.json");
const SRC_SHA1="4ed335a4721f2fe72e672f2da191578c74b462c0";
const PINS_SHA1="deb632765bc03e2fe9627f56a8c7be6e768ff315";
const refused=(reason)=>{throw Error(reason)};
function gitBlob(file){
  const bytes=fs.readFileSync(file);
  return crypto.createHash("sha1").update(Buffer.concat([
    Buffer.from("blob "+bytes.length+"\0","utf8"),bytes])).digest("hex");
}
function verify(){
  if(gitBlob(SRC)!==SRC_SHA1||gitBlob(PINS)!==PINS_SHA1)refused("ORIGINAL_REVIEWED_SOURCE_CHANGED");
  const expected=JSON.parse(fs.readFileSync(PINS,"utf8"));
  const js=require("./reviews/temporal-v2-sidecar-intake-20261213.cjs");
  const result=js.run(root); // reads original 8 public JSONL, validates all source pins.
  if(JSON.stringify(result.files)!==JSON.stringify(expected.files))
    refused("PINNED_FILES_MISMATCH");
  // Object key sorting makes the comparison insensitive only to object insertion order.
  const canonical=(v)=>JSON.stringify(v,(k,x)=>{
    if(x&&typeof x==="object"&&!Array.isArray(x))
      return Object.fromEntries(Object.keys(x).sort().map(key=>[key,x[key]]));
    return x;
  });
  if(canonical(result.counts)!==canonical(expected.counts)||canonical(result.total)!==canonical(expected.total))
    refused("CAUSAL_PREFIX_COUNTS_MISMATCH");
  const t=result.total;
  if(t.chat!==1536||t.derived!==768||
     t.strict_nonempty_prefixes!==3116||
     t.strict_prefix_different_from_final!==1645||
     t.strict_prefix_known!==693||t.strict_prefix_unknown!==2423||
     t.known_groups!==512||t.unknown_groups!==256)
    refused("EXPECTED_TOTALS_CHANGED");
  return {schema:"lab.train.temporal-v2-causal-ci.v1",
    status:"verified_public_source_bindings",
    chat_rows:t.chat,derived_groups:t.derived,
    strict_nonempty_prefixes:t.strict_nonempty_prefixes,
    prefix_labels_different_from_final:t.strict_prefix_different_from_final,
    known_groups:t.known_groups,unknown_groups:t.unknown_groups,
    source_pin_git_blob:SRC_SHA1,manifest_pin_git_blob:PINS_SHA1,
    training_admission:"not_granted",private_eval:"not_checked",rights:"not_checked",
    scientific_independent_solver:"not_checked"};
}
if(require.main===module){
  try{console.log(JSON.stringify(verify()));}
  catch(e){console.error(JSON.stringify({schema:"lab.train.temporal-v2-causal-ci.v1",
    status:"refused",reason:String(e.message).slice(0,96),
    training_admission:"not_granted"}));process.exitCode=2;}
}
module.exports={verify,gitBlob};
