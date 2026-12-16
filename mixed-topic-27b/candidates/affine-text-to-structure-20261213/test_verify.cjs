"use strict";
// Negative controls for the independent verifier. All mutations stay local to the test.
function run(verify,originalText){
  const original=originalText.trimEnd().split("\n").map(line=>JSON.parse(line));
  const emit=items=>items.map(x=>JSON.stringify(x)).join("\n")+"\n";
  const controls=[];
  function expectRefusal(name,change,pattern){
    const items=JSON.parse(JSON.stringify(original));
    change(items);
    let reason="";
    try{verify(emit(items));}catch(e){reason=String(e.message)}
    if(!reason.includes(pattern))throw Error("BAD_NEGATIVE_CONTROL: "+name+" "+reason);
    controls.push({name,pass:true});
  }
  const positive=verify(originalText);
  if(positive.rows!==384||positive.groups!==96)throw Error("BAD_POSITIVE_CONTROL");
  controls.push({name:"unaltered_training_candidate",pass:true});
  expectRefusal("wrong_answer",items=>{items[0].answer="0.00"},"wrong arithmetic answer");
  expectRefusal("trace_corruption",items=>{items[0].worked_response=items[0].worked_response.replace("p2 =","p2xx =")},"trace mismatch");
  expectRefusal("duplicate_id",items=>{items[1].id=items[0].id},"duplicate id");
  expectRefusal("missing_pair_member",items=>{items.pop()},"unexpected row count");
  expectRefusal("language_binding",items=>{items[0].language="uk"},"id-group binding");
  expectRefusal("invalid_conditional",items=>{items[0].parameters.transitions[0].h_tenths=-1},"edge rule");
  expectRefusal("invalid_split",items=>{items[0].split="eval"},"inadmissible status change");
  expectRefusal("changed_vs_invariant_false",items=>{
    for(const row of items.slice(0,4))row.contrast="same";
  },"counterfactual label");
  expectRefusal("mismatched_prompt",items=>{items[0].prompt=items[0].prompt.replace("h=0.0","h=0.1")},"edge mismatch in prompt");
  let newlineRejected=false;
  try{verify(originalText.trimEnd());}catch(e){newlineRejected=String(e.message).includes("terminal newline")}
  if(!newlineRejected)throw Error("BAD_NEGATIVE_CONTROL: terminal newline");
  controls.push({name:"missing_terminal_newline",pass:true});
  return controls;
}
const api={run};
if(typeof module==="object"&&module.exports)module.exports=api;
if(typeof require==="function"&&require.main===module){
  const fs=require("node:fs"),path=require("node:path");
  const original=fs.readFileSync(path.join(__dirname,"train.jsonl"),"utf8");
  const tests=run(require("./verify.cjs").verifyText,original);
  process.stdout.write("verified "+tests.length+" controls\n");
}
