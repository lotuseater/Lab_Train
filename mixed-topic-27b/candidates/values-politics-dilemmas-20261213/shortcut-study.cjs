#!/usr/bin/env node
"use strict";
// Diagnostic only. Predict synthetic family-qualified decisions, NOT ethical correctness.
const fs=require("fs"),path=require("path");
const root=process.argv[2]||path.resolve(__dirname,"../values-politics-bilingual-20261213-v3");
const cards=JSON.parse(fs.readFileSync(path.join(root,"cards.json"),"utf8"));
const spec=JSON.parse(fs.readFileSync(path.join(root,"mechanisms.json"),"utf8"));
const rows=require(path.resolve(root,"generate.cjs")).build(cards,spec).all;
const uniq=xs=>[...new Set(xs)],tok=s=>s.normalize("NFKC").toLowerCase().match(/[\p{L}\p{N}]+/gu)||[];
function run(testMode,lang){
 const data=rows.filter(r=>r.language===lang).map(r=>{
  const [_,family,idx]=r.group_id.split("-"),card=cards[family][Number(idx)-1],state=spec.mechanisms[family].find(s=>s.id===r.variant);
  const p=r.paraphrase_id-1,ctx=lang==="en"?card[1]:card[2];
  const test=testMode==="row-split"?p===4:testMode==="context-split"?Number(idx)%5===0:Number(idx)%5===0&&p%2===1;
  const keepTrain=testMode==="row-split"?p!==4:testMode==="context-split"?Number(idx)%5!==0:Number(idx)%5!==0&&p%2===0;
  return {group:r.group_id,decision:r.decision,label:family+":"+r.decision,test,keepTrain,prompt:r.prompt,context:ctx,condition:state[lang][p%2],frame:spec.frames[family][lang][p]};
 });
 const train=data.filter(r=>r.keepTrain),test=data.filter(r=>r.test),results={};
 for(const variant of ["full","context-only","condition-only","question-frame-only"]){
  const view=r=>variant==="full"?r.prompt:variant==="context-only"?r.context:variant==="condition-only"?r.condition:r.frame;
  const labels=uniq(train.map(r=>r.label)),stats=new Map(labels.map(l=>[l,{n:0,total:0,t:new Map()}])),vocab=new Set();
  for(const r of train){const st=stats.get(r.label);st.n++;for(const w of tok(view(r))){vocab.add(w);st.total++;st.t.set(w,(st.t.get(w)||0)+1)}}
  let hit=0,by=new Map();
  for(const r of test){const words=tok(view(r)).filter(w=>vocab.has(w));let best=null,bscore=-Infinity;
   for(const [l,st] of stats){let score=Math.log(st.n/train.length);const den=st.total+vocab.size;for(const w of words)score+=Math.log(((st.t.get(w)||0)+1)/den);if(score>bscore){bscore=score;best=l}}
   let z=by.get(r.label)||[0,0];z[1]++;if(best===r.label){hit++;z[0]++}by.set(r.label,z);
  }
  results[variant]={accuracy:hit/test.length,macro_accuracy:[...by.values()].reduce((a,[h,n])=>a+h/n,0)/by.size,correct:hit,test:test.length,labels:labels.length};
 }
 const cases=new Set(train.map(r=>r.group+"/"+r.decision));
 return {train:train.length,test:test.length,shared_test_case_fraction:test.filter(r=>cases.has(r.group+"/"+r.decision)).length/test.length,results};
}
const results={};for(const l of ["en","uk"])for(const mode of ["row-split","context-split","context-and-wording"])results[l+"/"+mode]=run(mode,l);
console.log(JSON.stringify({data_rows:rows.length,experiment:"Laplace-smoothed multinomial naive Bayes; predicts family-qualified decision from prompt words; no model weights or external inference",results},null,2));
