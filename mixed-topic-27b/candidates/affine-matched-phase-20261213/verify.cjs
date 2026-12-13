"use strict";
// Independent BigInt proof from VISIBLE PROMPT TEXT, not generator's floating,
// row's parameters, answer, group labels or stored construction metadata.
const SCHEMA="lab.affine-matched-phase-train.v1";
function ensure(ok,why){if(!ok)throw Error("AFFINE_MATCHED_PHASE_INVALID: "+why)}
function parse(prompt){
  ensure(typeof prompt==="string","prompt type");
  const m=prompt.match(/\bp0=([01]\.[0-9])\b/u);
  ensure(!!m,"start absent in prompt");
  const regex=/^([1-9])\) h=([01]\.[0-9]), l=([01]\.[0-9])$/gm;
  const links=[...prompt.matchAll(regex)].map(([_,index,h,l])=>({index:Number(index),h:Number(h.replace(".","")),l:Number(l.replace(".",""))}));
  ensure([3,5].includes(links.length),"unexpected depth in visible prompt");
  for(const [i,e] of links.entries())ensure(e.index===i+1&&e.h<=10&&e.l<=10&&Math.abs(e.h-e.l)>=3,"invalid visible conditional link");
  const start=Number(m[1].replace(".",""));
  ensure(start>=1&&start<=9,"invalid visible start");
  return {start,links:links.map(e=>[e.h,e.l])};
}
function coefficients(edges){
  let A=1n,B=0n,D=1n;
  for(const [hh,ll] of edges){
    const h=BigInt(hh),l=BigInt(ll),d=h-l;
    const nextA=d*A,nextB=d*B+l*D;
    A=nextA;B=nextB;D*=10n;
  }
  return {A,B,D};
}
function answer(start,edges){
  const {A,B,D}=coefficients(edges);
  const numerator=A*BigInt(start)+10n*B,denominator=10n*D;
  ensure(numerator>=0n&&numerator<=denominator,"probability outside unit interval");
  const rounded=(200n*numerator+denominator)/(2n*denominator);
  return String(rounded/100n)+"."+String(rounded%100n).padStart(2,"0");
}
function verify(jsonl){
  ensure(typeof jsonl==="string"&&jsonl.endsWith("\n"),"terminal newline");
  let rows;try{rows=jsonl.slice(0,-1).split("\n").map(JSON.parse)}catch{throw Error("AFFINE_MATCHED_PHASE_INVALID: malformed JSONL")}
  ensure(rows.length===512,"expected512rows");
  const grouped=new Map(),seenIds=new Set(),seenPrompt=new Set();
  for(const r of rows){
    ensure(r&&r.schema===SCHEMA&&r.split==="train_candidate"&&r.admission==="candidate_not_selected_group_source_and_private_eval_screen_required","not a train-only candidate");
    ensure(r.topic==="logic-probability-reasoning"&&r.author==="program:exact-integer-phase-matching-v1","untrusted source");
    ensure(["en","uk"].includes(r.language)&&[3,5].includes(r.depth)&&[0,1].includes(r.chain)&&[0,1].includes(r.start_variant),"bad dimension");
    ensure(typeof r.id==="string"&&!seenIds.has(r.id)&&typeof r.prompt==="string"&&!seenPrompt.has(r.prompt),"duplicate row");
    seenIds.add(r.id);seenPrompt.add(r.prompt);
    ensure(r.id===r.group+"-c"+r.chain+"-p"+r.start_variant+"-"+r.language,"ID/group collision");
    ensure(!Object.hasOwn(r,"contrast")&&!Object.hasOwn(r,"label")&&!Object.hasOwn(r,"phase_role"),"label leaked as metadata");
    const p=parse(r.prompt),settings=r.parameters;
    ensure(p.links.length===r.depth&&settings?.start_tenths===p.start&&
      Array.isArray(settings.transitions)&&settings.transitions.length===p.links.length,"prompt/source divergence");
    for(let j=0;j<p.links.length;j++)ensure(settings.transitions[j].h_tenths===p.links[j][0]&&
      settings.transitions[j].l_tenths===p.links[j][1],"conditional parameter differs from visible text");
    ensure(answer(p.start,p.links)===r.answer,"incorrect exact probability: "+r.id);
    let numerator=BigInt(p.start),denominator=10n;
    for(let j=0;j<p.links.length;j++){
      const [hh,ll]=p.links[j],h=BigInt(hh),l=BigInt(ll),next=l*denominator+(h-l)*numerator,D=denominator*10n;
      const exact="p"+(j+1)+" = ("+hh+"*"+numerator+" + "+ll+"*("+denominator+"-"+numerator+"))/"+D+" = "+next+"/"+D;
      ensure(typeof r.worked_response==="string"&&r.worked_response.includes(exact),"wrong worked fraction at step "+j);
      numerator=next;denominator=D;
    }
    ensure(r.worked_response.endsWith((r.language==="en"?"Answer: ":"Відповідь: ")+r.answer),"response/output mismatch");
    const a=grouped.get(r.group)??[];a.push({r,start:p.start,edges:p.links});grouped.set(r.group,a);
  }
  ensure(grouped.size===64,"incorrect matched set population");
  const uniqueMatches=new Set(),stats={schema:"lab.affine-matched-phase-verified.v1",rows:rows.length,matched_sets:grouped.size,
    chain_pairs:128,changed_chains:0,unchanged_chains:0,
    depth3_groups:0,depth5_groups:0,changed_chain0:0,higher_shifted_h_changed:0,
    translations:{"en":256,"uk":256},distinct_slope_start:0,
    min_probability_displacement:null,max_probability_displacement:null,
    correctness:"512/512 independent exact labels and rational traces",training_admitted:false};
  for(const [group,items] of grouped){
    ensure(items.length===8,"unpaired records in "+group);
    const depth=items[0].r.depth;stats["depth"+depth+"_groups"]++;
    const chains=[];
    for(let chain=0;chain<2;chain++){
      const members=items.filter(e=>e.r.chain===chain);
      ensure(members.length===4&&members.every(e=>e.r.depth===depth),"chain cardinality");
      const p0=members.filter(e=>e.r.start_variant===0),p1=members.filter(e=>e.r.start_variant===1);
      ensure(p0.length===2&&p1.length===2&&p0[0].start<p1[0].start,"start variant pair");
      for(const pair of [p0,p1])ensure(new Set(pair.map(v=>v.r.language)).size===2&&
        pair[0].start===pair[1].start&&pair[0].r.answer===pair[1].r.answer&&
        JSON.stringify(pair[0].edges)===JSON.stringify(pair[1].edges),"bilingual duplicate mismatch");
      ensure(JSON.stringify(p0[0].edges)===JSON.stringify(p1[0].edges),"same chain must share transitions");
      chains.push({starts:[p0[0].start,p1[0].start],coeff:coefficients(p0[0].edges),edges:p0[0].edges,
        changed:p0[0].r.answer!==p1[0].r.answer});
    }
    ensure(JSON.stringify(chains[0].starts)===JSON.stringify(chains[1].starts),"start endpoints do not match");
    const A=chains[0].coeff.A,D=chains[0].coeff.D;
    ensure(A===chains[1].coeff.A&&D===chains[1].coeff.D,"slopes not exactly matched");
    ensure(chains[0].coeff.B!==chains[1].coeff.B,"intercepts must differ");
    ensure(chains[0].changed!==chains[1].changed,"opposing changed/invariant pair missing");
    const delta= (A<0n?-A:A)*BigInt(chains[0].starts[1]-chains[0].starts[0])*100n;
    ensure(delta>0n&&delta<10n*D,"must have matched strictly sub-cent displacement");
    const signKey=depth+":"+chains[0].starts.join(":")+":"+A;
    ensure(!uniqueMatches.has(signKey),"matched slope/starts reused across groups");
    uniqueMatches.add(signKey);
    let differing=0,shift=null;
    for(let i=0;i<depth;i++){
      const [h0,l0]=chains[0].edges[i],[h1,l1]=chains[1].edges[i];
      if(h0===h1&&l0===l1)continue;
      ensure(h1-h0===l1-l0&&Math.abs(h1-h0)===1&&i<depth-1,
        "pair differs by more than a pure earlier offset shift");
      differing++;shift=h1-h0;
    }
    ensure(differing===1 && (shift===1||shift===-1),"expected one offset modification");
    stats.changed_chains+=1;stats.unchanged_chains+=1;
    stats.changed_chain0+=chains[0].changed?1:0;
    stats.higher_shifted_h_changed+=chains[shift>0?1:0].changed?1:0;
    const magnitude=Number(delta)/Number(1000n*D); // exact BigInt gate above; this is probability, NOT cents
    stats.min_probability_displacement=stats.min_probability_displacement===null?
      magnitude:Math.min(stats.min_probability_displacement,magnitude);
    stats.max_probability_displacement=stats.max_probability_displacement===null?
      magnitude:Math.max(stats.max_probability_displacement,magnitude);
  }
  ensure(stats.depth3_groups===32&&stats.depth5_groups===32&&stats.changed_chain0===32,
    "depth or index shortcut control not balanced");
  stats.distinct_slope_start=uniqueMatches.size;
  stats.higher_shifted_h_rule={correct:stats.higher_shifted_h_changed,total:64,
    scope:"source-only matched pairs; larger h at the shifted edge predicts changed"};
  stats.slope_start_only_accuracy={correct:64,total:128,
    explanation:"each matched pair has identical start endpoints and signed slope, with exactly one changed and one invariant chain"};
  stats.threshold_at_one_cent={correct:64,total:128,
    explanation:"all 128 chain displacements are strictly below one cent; threshold predicts unchanged every time"};
  return stats;
}
const api={verify,parse,coefficients,answer};
if(typeof module==="object"&&module.exports)module.exports=api;
if(typeof require==="function"&&require.main===module){
  const fs=require("node:fs"),path=require("node:path");
  const text=fs.readFileSync(path.join(__dirname,"train.jsonl"),"utf8");
  const result=verify(text);
  const regenerated=require("./generate.cjs").generate().jsonl;
  ensure(text===regenerated,"generator/data content mismatch");
  process.stdout.write(JSON.stringify(result,null,2)+"\n");
}
