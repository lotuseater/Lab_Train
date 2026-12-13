"use strict";
// Validation uses a BigInt affine-coefficient composition, independent of the generator's forward step arithmetic.
function invariant(pass,message){if(!pass)throw Error("INVALID_CANDIDATE: "+message);}
function score(row){
  let a=1n,b=0n,d=1n;
  for(const edge of row.parameters.transitions){
    const h=BigInt(edge.h_tenths),l=BigInt(edge.l_tenths),diff=h-l;
    a=diff*a;b=diff*b+l*d;d*=10n;
  }
  const den=10n*d,num=a*BigInt(row.parameters.start_tenths)+10n*b;
  invariant(num>=0n&&num<=den,"probability outside [0,1]");
  const cents=(200n*num+den)/(2n*den); // rounding nearest .01, ties upward
  return String(cents/100n)+"."+String(cents%100n).padStart(2,"0");
}
function verifyText(text){
  invariant(typeof text==="string"&&text.endsWith("\n"),"missing terminal newline");
  const lines=text.slice(0,-1).split("\n"),rows=lines.map((line,i)=>{
    try{return JSON.parse(line);}catch{throw Error("INVALID_CANDIDATE: JSONL line "+(i+1))}
  });
  invariant(rows.length===384,"unexpected row count "+rows.length);
  const groups=new Map(),ids=new Set(),prompts=new Set(),seqs=new Set(),stats={rows:0,groups:0,byLanguage:{en:0,uk:0},byDepth:{"3":0,"5":0},byContrast:{changed:0,same:0},targets:new Set()};
  for(const r of rows){
    invariant(r&&r.schema==="lab.affine-text-train-candidate.v1","schema");
    invariant(r.split==="train_candidate"&&r.admission==="candidate_not_selected_cross_split_leakage_and_quality_checks_required","inadmissible status change");
    invariant(r.author==="program:exact-integer-affine-v1"&&r.topic==="logic-probability-reasoning","source/topic");
    invariant(typeof r.id==="string"&&!ids.has(r.id),"duplicate id");
    ids.add(r.id);
    invariant(typeof r.prompt==="string"&&!prompts.has(r.prompt),"duplicate prompt");
    prompts.add(r.prompt);
    invariant(typeof r.worked_response==="string"&&r.worked_response.length>100,"missing trace");
    invariant(["en","uk"].includes(r.language)&&[3,5].includes(r.depth)&&[0,1].includes(r.variant)&&["changed","same"].includes(r.contrast),"language/depth/contrast");
    invariant(r.id===r.group+"-"+r.variant+"-"+r.language,"id-group binding");
    const p=r.parameters,start=p?.start_tenths,edges=p?.transitions;
    invariant(Number.isInteger(start)&&start>=1&&start<=9&&Array.isArray(edges)&&edges.length===r.depth,"start/edges");
    for(const edge of edges)
      invariant(Number.isInteger(edge.h_tenths)&&Number.isInteger(edge.l_tenths)&&edge.h_tenths>=0&&edge.h_tenths<=10&&edge.l_tenths>=0&&edge.l_tenths<=10&&Math.abs(edge.h_tenths-edge.l_tenths)>=3,"edge rule");
    invariant(r.prompt.includes((start/10).toFixed(1)),"prompt missing start");
    const edgelines=r.prompt.split("\n").filter(s=>/^[1-9]\) h=/.test(s));
    invariant(edgelines.length===r.depth,"edge count in prompt");
    for(let i=0;i<edges.length;i++){
      const e=edges[i],mark=(i+1)+") h="+(e.h_tenths/10).toFixed(1)+", l="+(e.l_tenths/10).toFixed(1);
      invariant(edgelines[i]===mark,"edge mismatch in prompt");
    }
    invariant(score(r)===r.answer,"wrong arithmetic answer: "+r.id);
    invariant(r.worked_response.endsWith((r.language==="en"?"Answer: ":"Відповідь: ")+r.answer),"response/answer mismatch");
    let n=BigInt(start),d=10n;
    for(let i=0;i<edges.length;i++){
      const {h_tenths:h,l_tenths:l}=edges[i],next=BigInt(l)*d+BigInt(h-l)*n,den=d*10n;
      const expected="p"+(i+1)+" = ("+h+"*"+n+" + "+l+"*("+d+"-"+n+"))/"+den+" = "+next+"/"+den;
      invariant(r.worked_response.includes(expected),"trace mismatch at "+i);
      n=next;d=den;
    }
    if(!groups.has(r.group))groups.set(r.group,[]);
    groups.get(r.group).push(r);
    stats.byLanguage[r.language]++;stats.byDepth[r.depth]++;stats.byContrast[r.contrast]++;
    stats.targets.add(r.answer);
  }
  invariant(groups.size===96,"group count");
  const bin={};
  for(const [group,items] of groups){
    invariant(items.length===4,"group cardinality "+group);
    const first=items[0],key=JSON.stringify(first.parameters.transitions);
    invariant(!seqs.has(key),"links reused between groups");
    seqs.add(key);
    invariant(items.every(x=>x.depth===first.depth&&x.contrast===first.contrast&&JSON.stringify(x.parameters.transitions)===key),"not a true paired group");
    const variants=[0,1].map(v=>items.filter(x=>x.variant===v));
    for(const [v,pair] of variants.entries()){
      invariant(pair.length===2&&new Set(pair.map(x=>x.language)).size===2,"missing bilingual variant "+v);
      invariant(pair[0].answer===pair[1].answer&&pair[0].parameters.start_tenths===pair[1].parameters.start_tenths,"mismatched bilingual semantics");
    }
    invariant(variants[0][0].parameters.start_tenths!==variants[1][0].parameters.start_tenths,"same initial conditions");
    invariant((variants[0][0].answer!==variants[1][0].answer)===(first.contrast==="changed"),"counterfactual label");
    const stratum="n"+first.depth+"-"+first.contrast;bin[stratum]=(bin[stratum]||0)+1;
  }
  for(const name of ["n3-changed","n3-same","n5-changed","n5-same"])invariant(bin[name]===24,"stratum "+name);
  invariant(stats.byLanguage.en===192&&stats.byLanguage.uk===192&&stats.byDepth[3]===192&&stats.byDepth[5]===192,"unbalanced language or length");
  stats.rows=rows.length;stats.groups=groups.size;stats.distinct_targets=stats.targets.size;delete stats.targets;
  return stats;
}
const api={verifyText,score};
if(typeof module==="object"&&module.exports)module.exports=api;
if(typeof require==="function"&&require.main===module){
  const fs=require("node:fs"),path=require("node:path"),name=path.join(__dirname,"train.jsonl");
  const actual=fs.readFileSync(name,"utf8");
  const stats=verifyText(actual);
  const regenerated=require("./generate.cjs").generate().jsonl;
  invariant(actual===regenerated,"data file is not deterministic generator output");
  process.stdout.write(JSON.stringify(stats)+"\n");
}
