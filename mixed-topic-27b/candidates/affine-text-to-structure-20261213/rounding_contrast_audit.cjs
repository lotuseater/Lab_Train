"use strict";
// Source-bound TRAIN candidate contrast diagnostic. Not model accuracy.
const UNIT=1000000n, CENT=10000n;
const abs=x=>x<0n?-x:x;
function check(ok,message){if(!ok)throw Error("AFFINE_CONTRAST_INVALID: "+message);}
function parseLaw(signature){
  const [initial,...links]=signature.split("/");
  const tenth=v=>{
    check(/^[01]\.[0-9]$/.test(v),"fraction format");
    const n=BigInt(v.replace(".",""));
    check(n>=0n&&n<=10n,"fraction range");
    return n;
  };
  check(links.length===3||links.length===5,"depth");
  let a=1n,b=0n,d=1n;
  for(const link of links){
    const pair=link.split(":");check(pair.length===2,"transition pair");
    const [h,l]=pair.map(tenth),diff=h-l;
    a=diff*a;b=diff*b+l*d;d*=10n;
  }
  // All source inputs are tenths, with 3 or 5 transitions. Exact 10^-6 grid.
  const start=tenth(initial);
  check(UNIT%(10n*d)===0n,"grid");
  const value=(a*start+10n*b)*(UNIT/(10n*d));
  check(value>=0n&&value<=UNIT,"terminal probability");
  return {start,depth:links.length,a:a*(UNIT/d),b:b*(UNIT/d),value};
}
function audit(text,verifyText,promptSignature){
  check(typeof verifyText==="function"&&typeof promptSignature==="function","missing source verifier/parser");
  verifyText(text);
  const rows=text.trimEnd().split("\n").map(JSON.parse);
  const groups=new Map();
  const rounded=x=>(x+CENT/2n)/CENT;
  for(const row of rows){
    const law=parseLaw(promptSignature(row.prompt));
    const cents=rounded(law.value);
    check(String(cents/100n)+"."+String(cents%100n).padStart(2,"0")===row.answer,"prompt-derived exact label");
    if(!groups.has(row.group))groups.set(row.group,[]);
    groups.get(row.group).push({row,law});
  }
  check(rows.length===384&&groups.size===96,"population");
  const records=[],laws=new Map(),displacements=new Map();
  for(const [group,members] of groups){
    const en=members.filter(x=>x.row.language==="en").sort((a,b)=>a.row.variant-b.row.variant);
    check(members.length===4&&en.length===2,"group shape");
    const [x,y]=en.map(x=>x.law);
    check(x.a===y.a&&x.b===y.b&&x.depth===y.depth,"paired function");
    for(const m of members){
      const counterpart=en.find(e=>e.row.variant===m.row.variant);
      check(counterpart&&["a","b","depth","start","value"].every(k=>m.law[k]===counterpart.law[k]),"bilingual numeric identity");
    }
    const delta=abs(y.value-x.value);
    check(delta===abs(x.a*(y.start-x.start)/10n),"displacement identity");
    const changed=rounded(x.value)!==rounded(y.value);
    check(changed===(en[0].row.contrast==="changed"),"contrast label");
    const guaranteed=delta>=CENT;
    check(!guaranteed||changed,"one-cent theorem violated");
    const lawKey=x.a.toString()+"/"+x.b.toString();
    if(!laws.has(lawKey))laws.set(lawKey,[]);
    laws.get(lawKey).push(group);
    const r={group,depth:x.depth,changed,delta_units:Number(delta),
      lower_units:Number(x.value<y.value?x.value:y.value),
      upper_units:Number(x.value<y.value?y.value:x.value),
      guaranteed};
    records.push(r);
    const key=r.delta_units;
    if(!displacements.has(key))displacements.set(key,[]);
    displacements.get(key).push(r);
  }
  const by_stratum={};
  for(const r of records){
    const key="n"+r.depth+"_"+(r.changed?"changed":"same");
    const s=by_stratum[key]??={groups:0,guaranteed:0,correct:0,min_delta_units:r.delta_units,max_delta_units:r.delta_units};
    s.groups++;s.guaranteed+=+r.guaranteed;s.correct+=+(r.guaranteed===r.changed);
    s.min_delta_units=Math.min(s.min_delta_units,r.delta_units);
    s.max_delta_units=Math.max(s.max_delta_units,r.delta_units);
  }
  const ambiguous=records.filter(r=>!r.guaranteed);
  const changed=records.filter(r=>r.changed),same=records.filter(r=>!r.changed);
  const exactDeltaOpposite=[...displacements.entries()].filter(([,v])=>v.some(r=>r.changed)&&v.some(r=>!r.changed)).map(([delta,v])=>({delta_units:delta,groups:v.map(({group,depth,changed,lower_units,upper_units})=>({group,depth,changed,lower_units,upper_units}))}));
  // AUC is descriptive on these deliberately effect-stratified public groups.
  let auc2=0;
  for(const p of changed)for(const n of same)auc2+=p.delta_units>n.delta_units?2:p.delta_units===n.delta_units?1:0;
  const minChanged=Math.min(...changed.map(r=>r.delta_units)),maxSame=Math.max(...same.map(r=>r.delta_units));
  const overlap=records.filter(r=>r.delta_units>=minChanged&&r.delta_units<=maxSame);
  // Concrete sub-cent witnesses closest in displacement, chosen deterministically.
  let witness=null;
  for(const p of ambiguous.filter(r=>r.changed))for(const n of ambiguous.filter(r=>!r.changed&&r.depth===p.depth)){
    const gap=Math.abs(p.delta_units-n.delta_units);
    if(!witness||gap<witness.gap_units)witness={gap_units:gap,changed:p,same:n};
  }
  return {schema:"lab.affine-rounding-contrast-audit.v1",source_scope:"public_train_candidate_only",unit_probability:0.000001,
    groups:records.length,unique_composed_affine_laws:laws.size,duplicate_law_groups:[...laws.values()].filter(v=>v.length>1),
    threshold:{delta_units:10000,correct:records.filter(r=>r.guaranteed===r.changed).length,
      true_changed:records.filter(r=>r.guaranteed).length,false_changed:records.filter(r=>r.guaranteed&&!r.changed).length,
      missed_changed:ambiguous.filter(r=>r.changed).length,true_same:ambiguous.filter(r=>!r.changed).length},
    by_stratum,sub_cent:{groups:ambiguous.length,changed:ambiguous.filter(r=>r.changed).length,same:ambiguous.filter(r=>!r.changed).length},
    delta_score_auc:auc2/(2*changed.length*same.length),overlap_band:{min_delta_units:minChanged,max_delta_units:maxSame,groups:overlap.length,changed:overlap.filter(r=>r.changed).length,same:overlap.filter(r=>!r.changed).length},
    exact_delta_opposite_labels:exactDeltaOpposite,closest_same_depth_subcent_witness:witness,
    interpretation:"The rule classifies pair-level rounded-answer change, not individual answers. Magnitude >= .01 is sufficient for change; below .01, rounding phase can matter. Not an LLM, natural-frequency estimate, or held-out accuracy."};
}
function test(text,verifyText,promptSignature){
  const r=audit(text,verifyText,promptSignature);
  let passed=0;const t=(ok,msg)=>{check(ok,msg);passed++};
  t(r.groups===96&&r.unique_composed_affine_laws===96,"population/law census");
  t(r.threshold.correct===91&&r.threshold.true_changed===43&&r.threshold.true_same===48&&r.threshold.missed_changed===5,"threshold result");
  t(r.sub_cent.groups===53&&r.sub_cent.changed===5,"sub-cent result");
  t(r.by_stratum.n3_changed.guaranteed===24&&r.by_stratum.n5_changed.guaranteed===19,"depth result");
  t(r.closest_same_depth_subcent_witness!==null,"opposite witnesses");
  const w=r.closest_same_depth_subcent_witness;
  t(w.changed.delta_units<10000&&w.same.delta_units<10000&&w.changed.depth===w.same.depth,"witness binding");
  // Equal .004 displacement: different alignment with .005 half-up boundary.
  const c=x=>(BigInt(x)+5000n)/10000n;
  t(c(501000)===c(505000)-1n&&c(500000)===c(504000),"phase counterexample");
  t(parseLaw("0.2/0.9:0.1/0.9:0.1/0.9:0.1").value===346400n,"known exact forward recurrence");
  let refused=false;try{parseLaw("0.2/1.1:0.1/0.9:0.1/0.9:0.1")}catch{refused=true}
  t(refused,"invalid conditional refused");
  refused=false;try{audit(text.trimEnd()+"\n{}\n",verifyText,promptSignature)}catch{refused=true}
  t(refused,"mutated corpus refused");
  return {passed,report:r};
}
module.exports={parseLaw,audit,test};
if(typeof require==="function"&&require.main===module){
  const fs=require("node:fs"),path=require("node:path");
  const text=fs.readFileSync(path.join(__dirname,"train.jsonl"),"utf8");
  const {verifyText}=require("./verify.cjs"),{promptSignature}=require("./audit_group_leakage.cjs");
  const result=test(text,verifyText,promptSignature);
  process.stdout.write(JSON.stringify(result,null,2)+"\n");
}
