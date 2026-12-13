"use strict";
const read=(rows)=>rows.map(r=>JSON.stringify(r)).join("\n")+"\n";
function testAudit(actual,verifyText,audit,signature){
  let passed=0;
  const check=(name,ok)=>{if(!ok)throw Error("FAIL_AFFINE_LEAKAGE_TEST: "+name);passed++;};
  const reject=(name,text,pattern)=>{
    let reason="";
    try{audit(text,verifyText);}catch(e){reason=String(e.message)}
    check(name,reason.includes(pattern));
  };
  const report=audit(actual,verifyText);
  const r=actual.trimEnd().split("\n").map(JSON.parse);
  check("exact population",report.rows===384&&report.semantic_signatures===192&&report.linked_groups===96);
  check("English→Ukrainian semantic duplication",report.splits.english_train_ukrainian_test.correct===192);
  check("deterministic five-fold row metrics",report.splits.five_fold_row_id.covered===332&&report.splits.five_fold_row_id.correct===332);
  check("visible-prompt exact integer oracle",report.prompt_only_integer_oracle.correct===384);
  check("disjoint group fold no lookup coverage",report.splits.five_fold_group_id.covered===0);
  check("group-fold majority is not skill",report.splits.five_fold_group_id.correct===8);
  check("train-only evidence/no admission",report.safeguards.selected_training_pack==="unchanged"&&
    report.safeguards.heldout_accuracy==="not_measured");
  const en=r.find(x=>x.language==="en"),uk=r.find(x=>x.language==="uk"&&x.group===en.group&&x.variant===en.variant);
  check("prompt-derived bilingual key equality",signature(en.prompt)===signature(uk.prompt));
  check("cannot parse a missing start",(()=>{
    try{signature(en.prompt.replace(/P\(X0=1\)=\d\.\d/,"P(X0=?)-unknown"))}catch{return true}return false
  })());
  reject("dataset truncation refused",read(r.slice(0,-1)),"unexpected row count");
  {
    const copy=JSON.parse(JSON.stringify(r));copy[0].answer="0.00";
    reject("corrupted answer refused",read(copy),"wrong arithmetic answer");
  }
  {
    const copy=JSON.parse(JSON.stringify(r));copy[0].group="wrong-group";
    reject("broken link group refused",read(copy),"id-group binding");
  }
  {
    const copy=JSON.parse(JSON.stringify(r));copy[0].prompt=copy[0].prompt.replace(/h=\d\.\d/,"h=0.9");
    reject("changed numeric prompt refused",read(copy),"edge mismatch in prompt");
  }
  {
    const copy=JSON.parse(JSON.stringify(r));copy[0].split="evaluation";
    reject("eval contamination refused",read(copy),"inadmissible status change");
  }
  let noVerifierReason="";
  try{audit(actual,null)}catch(e){noVerifierReason=String(e.message)}
  check("missing independent verifier refused",noVerifierReason.includes("independent verifier required"));
  check("report does not echo prompts, raw IDs or answers",
    !JSON.stringify(report).includes(en.prompt) && !JSON.stringify(report).includes(en.id) &&
    !Object.hasOwn(report,"rows_raw"));
  return {passed,expected:16};
}
const api={testAudit};
if(typeof module==="object"&&module.exports)module.exports=api;
if(typeof require==="function"&&require.main===module){
  const fs=require("node:fs"),path=require("node:path"),dir=__dirname,
    full=fs.readFileSync(path.join(dir,"train.jsonl"),"utf8"),
    verifier=require("./verify.cjs"),audit=require("./audit_group_leakage.cjs"),
    result=testAudit(full,verifier.verifyText,audit.audit,audit.promptSignature);
  if(result.passed!==result.expected)throw Error("test count mismatch");
  process.stdout.write("affine group leakage audit tests: "+result.passed+"/"+result.expected+" PASS\n");
}
