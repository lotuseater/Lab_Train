"use strict";
// Descriptive TRAIN-set shortcut probes. They are NOT model scores, independent evaluation or causal evidence.
function analyze(text,score){
  const rows=text.trimEnd().split("\n").map(JSON.parse).filter(r=>r.language==="en");
  const groups=new Map();for(const row of rows){
    const a=groups.get(row.group)||[];a.push(row);groups.set(row.group,a);
  }
  if(rows.length!==192||groups.size!==96)throw Error("wrong group population");
  const methods={
    exact_oracle:r=>r.answer,
    fixed_start_0_5:r=>score({...r,parameters:{...r.parameters,start_tenths:5}}),
    last_two_links_only:r=>score({...r,parameters:{...r.parameters,start_tenths:5,
      transitions:r.parameters.transitions.slice(-2)}}),
    always_0_50:r=>"0.50"
  };
  const totals={schema:"lab.affine-shortcut-diagnostic.v1",
    scope:"training_candidate_only_not_heldout_or_model_accuracy",
    unit:"English copies of two variants per linked group; Ukrainian translations omitted as duplicates",
    total_variants:192,total_groups:96,methods:{}};
  for(const [name,predict] of Object.entries(methods)){
    const result={single_correct:0,single_total:192,both_correct:0,both_total:96,
      by_stratum:{}};
    for(const [group,pair] of groups){
      if(pair.length!==2)throw Error("bad group "+group);
      const key="n"+pair[0].depth+"_"+pair[0].contrast;
      if(!result.by_stratum[key])result.by_stratum[key]={groups:0,single_correct:0,both_correct:0};
      const got=pair.map((r,i)=>predict(r)===r.answer),one=got.filter(Boolean).length,both=got.every(Boolean)?1:0;
      const b=result.by_stratum[key];b.groups++;b.single_correct+=one;b.both_correct+=both;
      result.single_correct+=one;result.both_correct+=both;
    }
    totals.methods[name]=result;
  }
  if(totals.methods.exact_oracle.both_correct!==96 ||
     totals.methods.fixed_start_0_5.by_stratum.n3_changed.both_correct!==0 ||
     totals.methods.fixed_start_0_5.by_stratum.n5_changed.both_correct!==0 ||
     totals.methods.last_two_links_only.by_stratum.n3_changed.both_correct!==0 ||
     totals.methods.last_two_links_only.by_stratum.n5_changed.both_correct!==0)
    throw Error("shortcut control invariant");
  return totals;
}
const api={analyze};
if(typeof module==="object"&&module.exports)module.exports=api;
if(typeof require==="function"&&require.main===module){
  const fs=require("node:fs"),path=require("node:path"),text=fs.readFileSync(path.join(__dirname,"train.jsonl"),"utf8");
  const output=analyze(text,require("./verify.cjs").score);
  process.stdout.write(JSON.stringify(output,null,2)+"\n");
}
