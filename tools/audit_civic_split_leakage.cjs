"use strict";
// Read-only shortcut diagnostic for the public fictional-civic-v2 candidate.
// It is not model evaluation or an admission gate.
const LABELS=["A","B","TIE","UNKNOWN"];
const VARIANTS=["known-a","known-b","tie","tie-shift","unknown-service","unknown-cost","forced-a","forced-b"];
function requireThat(ok,message){if(!ok)throw Error(message);}
function numeric(prompt){
  requireThat(typeof prompt==="string","invalid prompt");
  const lines=prompt.split("\n");
  requireThat(lines.length===6,"unexpected prompt line count");
  const w=lines[1].match(/^(?:Score|Бал) = ([1-9]\d*)\*service \+ ([1-9]\d*)\*reliability - ([1-9]\d*)\*cost\. /);
  requireThat(w,"invalid scoring rule");
  // The oracle below assumes exactly the published integer domain and decision rule.
  // A changed domain or task must be re-reviewed, not scored using stale assumptions.
  const english=lines[1].startsWith("Score");
  const caveat=english?
    "Values are integers from 0 to 20; ? indicates an unreported value. All missing values may independently take ANY integer in that range.":
    "Значення є цілими від 0 до 20; ? позначає невідоме значення. Кожне невідоме значення може незалежно бути БУДЬ-ЯКИМ цілим у цьому діапазоні.";
  const tail=english?
    "Which option is higher under the rule? Reply exactly A, B, TIE, or UNKNOWN if different permitted values lead to different comparisons. Briefly justify the result.":
    "Який варіант має вищий бал за правилом? Дайте рівно A, B, TIE або UNKNOWN, якщо різні допустимі невідомі значення дають різні порівняння. Коротко поясніть.";
  requireThat(lines[1].slice(w[0].length)===caveat&&lines[5]===tail,"unexpected domain or task");
  const weights=w.slice(1).map(Number);
  requireThat(weights.every((x,i)=>Number.isSafeInteger(x)&&x>=1&&x<=[3,4,3][i]),"weights out of range");
  function option(i,name){
    const m=lines[i].match(new RegExp("^"+name+": service=(\\?|0|[1-9]\\d*); reliability=(0|[1-9]\\d*); cost=(\\?|0|[1-9]\\d*)\\.$"));
    requireThat(m,"invalid numeric option "+name);
    const a=m.slice(1).map(v=>v==="?"?null:Number(v));
    requireThat(a.every(v=>v===null||Number.isInteger(v)&&v>=0&&v<=20),"option out of range");
    return a;
  }
  const a=option(2,"A"),b=option(3,"B");
  requireThat(b.every(v=>v!==null)&&a.filter(v=>v===null).length<=1,"unsupported missing fields");
  const miss=a[0]===null?"service":a[2]===null?"cost":"none";
  const score=x=>weights[0]*x[0]+weights[1]*x[1]-weights[2]*x[2];
  const results=new Set();
  for(let v=0;v<=20;v++){
    const q=score(a.map(x=>x===null?v:x))-score(b);
    results.add(q>0?"A":q<0?"B":"TIE");
  }
  return {key:JSON.stringify([weights,a,b]),miss,label:results.size===1?[...results][0]:"UNKNOWN"};
}
function prepare(rows){
  requireThat(Array.isArray(rows)&&rows.length===1536,"expected 1536 rows of civic-v2");
  const ids=new Set(),prompts=new Set(),groups=new Map(),keys=new Map();
  const out=[];
  for(const r of rows){
    requireThat(r&&r.schema==="lab.fictional-civic-counterfactual-v2.v1"&&r.split==="train_candidate"&&r.admission==="candidate_not_admitted","unexpected schema/status");
    requireThat(typeof r.group_id==="string"&&/^civic-e2-g\d{3}$/.test(r.group_id),"invalid group");
    requireThat(VARIANTS.includes(r.variant)&&["en","uk"].includes(r.language)&&[0,1].includes(r.nuisance),"invalid variant metadata");
    requireThat(r.id===r.group_id+"-"+r.variant+"-n"+r.nuisance+"-"+r.language&&!ids.has(r.id),"invalid or duplicate id");
    ids.add(r.id);
    requireThat(!prompts.has(r.prompt),"duplicate prompt");prompts.add(r.prompt);
    const n=numeric(r.prompt);
    requireThat(LABELS.includes(r.answer)&&n.label===r.answer,"numeric label mismatch");
    if(!groups.has(r.group_id))groups.set(r.group_id,new Map());
    const g=groups.get(r.group_id);
    if(!g.has(r.variant))g.set(r.variant,new Set());
    g.get(r.variant).add(n.key);
    if(!keys.has(n.key))keys.set(n.key,{g:r.group_id,v:r.variant,label:r.answer,count:0});
    const k=keys.get(n.key);
    requireThat(k.g===r.group_id&&k.v===r.variant&&k.label===r.answer,"numeric signature crosses group/variant/label");
    k.count++;
    out.push({id:r.id,group:r.group_id,key:n.key,missing:n.miss,label:r.answer});
  }
  requireThat(groups.size===48&&keys.size===384,"unexpected group/signature census");
  for(const g of groups.values())requireThat(g.size===8&&[...g.values()].every(x=>x.size===1),"incomplete or inconsistent variant group");
  for(const k of keys.values())requireThat(k.count===4,"incomplete numerical quartet");
  return out;
}
function permutation(items,seed){
  const a=[...items].sort();let s=seed>>>0;
  requireThat(s!==0,"seed must be nonzero");
  for(let i=a.length-1;i>0;i--){s^=s<<13;s^=s>>>17;s^=s<<5;const j=(s>>>0)%(i+1);[a[i],a[j]]=[a[j],a[i]];}
  return a;
}
function counts(){return Object.fromEntries(LABELS.map(x=>[x,0]));}
function best(c){return LABELS.reduce((a,b)=>c[b]>c[a]?b:a);}
function evaluate(rows,field,seed){
  // Seeded permutation of unique split units, assigned round-robin to 5 folds.
  // All fallback counts come only from the training portion of each fold.
  const ids=permutation(new Set(rows.map(r=>r[field])),seed);
  const folds=new Map(ids.map((id,i)=>[id,i%5]));
  const totals={correct:0,rows:0,memo_hits:0,memo_correct:0,missing_only_correct:0};
  const per_fold=[];
  for(let f=0;f<5;f++){
    const memo=new Map(),fallback=new Map(),all=counts(),trainGroups=new Set();
    for(const r of rows)if(folds.get(r[field])!==f){
      memo.set(r.key,r.label);trainGroups.add(r.group);all[r.label]++;
      if(!fallback.has(r.missing))fallback.set(r.missing,counts());
      fallback.get(r.missing)[r.label]++;
    }
    const score={fold:f,correct:0,rows:0,memo_hits:0,memo_correct:0,missing_only_correct:0,group_overlap_rows:0};
    for(const r of rows)if(folds.get(r[field])===f){
      const m=best(fallback.get(r.missing)||all);
      const hit=memo.has(r.key);
      const pred=hit?memo.get(r.key):m;
      score.rows++;score.correct+=+(pred===r.label);
      score.memo_hits+=+hit;score.memo_correct+=+(hit&&pred===r.label);
      score.missing_only_correct+=+(m===r.label);score.group_overlap_rows+=+trainGroups.has(r.group);
    }
    for(const k of Object.keys(totals))totals[k]+=score[k];
    per_fold.push(score);
  }
  requireThat(totals.rows===rows.length,"incomplete fold accounting");
  return {...totals,accuracy:totals.correct/totals.rows,per_fold};
}
function audit(rows,seed=0x6e91c4b7){
  const prepared=prepare(rows);
  const row_split=evaluate(prepared,"id",seed),group_split=evaluate(prepared,"group",seed);
  requireThat(group_split.memo_hits===0&&group_split.per_fold.every(f=>f.group_overlap_rows===0),"group split leaked a signature/group");
  return {schema:"lab.civic-split-shortcut-audit.v1",seed:seed>>>0,folds:5,rows:prepared.length,numerical_signatures:new Set(prepared.map(x=>x.key)).size,semantic_groups:new Set(prepared.map(x=>x.group)).size,row_split,group_split,interpretation:"Public source-data lookup diagnostic, not measured LLM accuracy, semantic-disjoint private evaluation, or admission."};
}
module.exports={audit,numeric,prepare};
if(typeof require==="function"&&require.main===module){
  try{
    requireThat(process.argv.length===3,"usage: node audit_civic_split_leakage.cjs TRAIN.jsonl");
    const fs=require("node:fs"),p=process.argv[2];
    const stat=fs.statSync(p);
    requireThat(stat.isFile()&&stat.size>0&&stat.size<=8*1024*1024,"input must be a regular file of at most 8 MiB");
    const raw=fs.readFileSync(p,"utf8");
    requireThat(raw.endsWith("\n"),"missing final newline");
    const rows=raw.slice(0,-1).split("\n").map(s=>JSON.parse(s));
    process.stdout.write(JSON.stringify(audit(rows),null,2)+"\n");
  }catch(e){process.stderr.write("audit refused: "+e.message+"\n");process.exitCode=2;}
}
