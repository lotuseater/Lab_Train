"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {spawnSync} = require("node:child_process");
const tool = require("../audit_civic_split_leakage.cjs");
const LABELS = ["A", "B", "TIE", "TIE", "UNKNOWN", "UNKNOWN", "A", "B"];
function fixture() {
  const rows=[];
  for(let g=0;g<5;g++)for(let v=0;v<8;v++){
    const id="civic-e2-g"+String(g).padStart(3,"0");
    let A="service="+(1+g*2+v)+"; reliability="+(2+g)+"; cost="+(3+v);
    if(v===4||v===6)A="service=?; reliability="+(2+g)+"; cost="+(3+v);
    if(v===5||v===7)A="service="+(1+g*2+v)+"; reliability="+(2+g)+"; cost=?";
    const B="service="+(4+g)+"; reliability="+(6+v)+"; cost="+(8+g);
    for(let n=0;n<2;n++)for(const lang of ["en","uk"]){
      rows.push({id:id+"-v"+v+"-n"+n+"-"+lang,group_id:id,language:lang,nuisance:n,
        answer:LABELS[v],prompt:(lang==="en"?"Score":"Бал")+" = "+(1+g)+"*service + 2*reliability - 1*cost.\nA: "+A+".\nB: "+B+".\nUnscored: "+n+"."});
    }
  }
  return rows;
}
let pass=0;
function check(name,fn){fn();pass++;console.log("PASS",name);}
check("baseline reproduces exact feature copies across English/Ukrainian and nuisance",()=>{
  const f=fixture(),a=tool.validate(f,false);
  assert.equal(f.length,160);assert.equal(a.groups.length,5);assert.equal(a.signatures.size,40);
  assert.ok([...a.signatures.values()].every(x=>x.n===4));
});
check("group-disjoint cross validation has zero memorization copies",()=>{
  const v=tool.analyze(fixture(),false);
  assert.equal(v.group_disjoint_split.memo_hits,0);
  assert.equal(v.group_disjoint_split.accuracy,0.5);
  assert.ok(v.row_split.memo_rate>0.90);
  assert.ok(v.row_split.accuracy>v.group_disjoint_split.accuracy);
});
check("deterministic fixed seed and folds",()=>{
  const a=tool.analyze(fixture(),false), b=tool.analyze(fixture(),false);
  assert.deepEqual(a,b);assert.equal(a.seed,123456789);assert.equal(a.fold_count,5);
  assert.equal(a.row_split.folds.length,5);
});
check("duplicate identifier refuses",()=>{
  const f=fixture();f[1].id=f[0].id;
  assert.throws(()=>tool.analyze(f,false),/ROW_SHAPE_OR_DUPLICATE_ID/);
});
check("same numeric prompt with different label refuses",()=>{
  const f=fixture();f[1].answer="B";
  assert.throws(()=>tool.analyze(f,false),/NUMERIC_SIGNATURE_CONFLICT/);
});
check("same numeric prompt assigned to different group refuses",()=>{
  const f=fixture();f[1].group_id="civic-e2-g004";
  assert.throws(()=>tool.analyze(f,false),/NUMERIC_SIGNATURE_CONFLICT/);
});
check("invalid input or missing numeric data refuses",()=>{
  const f=fixture();f[0].prompt="A letter without numbers";
  assert.throws(()=>tool.analyze(f,false),/PROMPT_NUMERIC_SHAPE/);
  f[0].prompt=fixture()[0].prompt;f[0].answer="agree";
  assert.throws(()=>tool.analyze(f,false),/ROW_SHAPE_OR_DUPLICATE_ID/);
});
check("actual public dataset pin is mandatory on CLI",()=>{
  const folder=fs.mkdtempSync(path.join(os.tmpdir(),"civic-split-test-"));
  try {
    const file=path.join(folder,"candidate.jsonl");
    fs.writeFileSync(file,fixture().map(x=>JSON.stringify(x)).join("\n")+"\n");
    const result=spawnSync(process.execPath,[path.join(__dirname,"..","audit_civic_split_leakage.cjs"),file],{encoding:"utf8",timeout:3500});
    assert.equal(result.status,2); assert.match(result.stderr,/PINNED_GIT_BLOB_MISMATCH/);
    const sym=path.join(folder,"symlink.jsonl");fs.symlinkSync(file,sym);
    const denied=spawnSync(process.execPath,[path.join(__dirname,"..","audit_civic_split_leakage.cjs"),sym],{encoding:"utf8",timeout:3500});
    assert.equal(denied.status,2);assert.match(denied.stderr,/INPUT_NOT_REGULAR_OR_TOO_LARGE/);
  } finally {fs.rmSync(folder,{recursive:true,force:true});}
});
console.log(pass+"/"+pass+" isolated tests passed; generated only synthetic fixtures");
