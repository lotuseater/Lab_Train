"use strict";
function auditRelevant(data){
  const names=["conditional","polynomial","limit"],groupRows=new Map(),ids=new Set();
  const exact=new Map(),scaled=new Map(),cross=new Map();
  function requireTrue(b,m){if(!b)throw Error(m)}
  function register(map,key,group){if(!map.has(key))map.set(key,new Set());map.get(key).add(group)}
  function gcd(a,b){while(b)[a,b]=[b,a%b];return Math.abs(a)}
  requireTrue(Object.keys(data).sort().join(",")===names.slice().sort().join(","),"unexpected families");
  for(const family of names){
    requireTrue(Array.isArray(data[family])&&data[family].length===512,"family count");
    for(const row of data[family]){
      const {id,group_id:g,lang,variant,prompt}=row;
      requireTrue(row.family===family&&row.split==="train_candidate"&&["en","uk"].includes(lang)&&typeof variant==="string"&&typeof prompt==="string","identity");
      requireTrue(new RegExp("^opsel-1213-"+family+"-\\d{3}$").test(g)&&id===g+"-"+variant+"-"+lang&&!ids.has(id),"group/id");
      ids.add(id);
      const parts=prompt.split("\n");requireTrue(parts.length===2,"prompt lines");const [s,q]=parts;
      let signature,ratio=null,derivative=null,full;
      if(family==="conditional"){
        const m=/^N\(H ∩ E\)=(\d+); N\(¬H ∩ E\)=(\d+); N\(H ∩ ¬E\)=(\d+); N\(¬H ∩ ¬E\)=(\d+)\.$/.exec(s);
        requireTrue(!!m,"conditional parse");const n=m.slice(1).map(Number);
        requireTrue(n.every(x=>Number.isSafeInteger(x)&&x>0&&x<=40),"count bound");
        const e=q.includes("P(H|E)"),not=q.includes("P(H|¬E)");requireTrue(e!==not,"conditioning selector");
        const [u,v]=e?n.slice(0,2):n.slice(2),h=gcd(u,v);
        signature=`conditional:${u},${v}`;ratio=`conditional:${u/h},${v/h}`;full=JSON.stringify([n,e]);
      }else if(family==="polynomial"){
        const m=/^f\(x\) = \((-?\d+)\)\*x\^2 \+ \((-?\d+)\)\*x \+ \((-?\d+)\); x0 = (-?\d+)\.$/.exec(s);
        requireTrue(!!m,"polynomial parse");const [a,b,c,t]=m.slice(1).map(Number);
        requireTrue([a,b,c,t].every(x=>Number.isSafeInteger(x)&&Math.abs(x)<=100)&&a!==0,"coefficient bound");
        const d=q.includes("f'(x0)"),v=q.includes("f(x0)");requireTrue(d!==v,"polynomial selector");
        signature=d?`derivative:${a},${b},${t}`:`value:${a},${b},${c},${t}`;
        if(d)derivative=`quadratic-derivative:${a},${b},${t}`;full=JSON.stringify([a,b,c,t,d]);
      }else{
        const m=/^lim\(x -> (-?\d+)\) \[\(\((-?\d+)\)\*x\^2 \+ \((-?\d+)\)\*x \+ \((-?\d+)\)\)\/\(x - \((-?\d+)\)\)\]\.$/.exec(s);
        requireTrue(!!m,"limit parse");const [t,a,b,c,t2]=m.slice(1).map(Number);
        requireTrue([a,b,c,t,t2].every(x=>Number.isSafeInteger(x)&&Math.abs(x)<=5000)&&t===t2&&a!==0,"limit bound");
        requireTrue(q.includes(lang==="en"?"finite two-sided limit":"скінченну двосторонню границю"),"limit selector");
        signature=`limit:${a},${b},${c},${t}`;if((a*t+b)*t+c===0)derivative=`quadratic-derivative:${a},${b},${t}`;full=JSON.stringify([a,b,c,t]);
      }
      if(!groupRows.has(g))groupRows.set(g,new Map());const group=groupRows.get(g),key=variant+"/"+lang;requireTrue(!group.has(key),"duplicate variant");group.set(key,full);
      if(lang==="en"){register(exact,signature,g);if(ratio!==null)register(scaled,ratio,g);if(derivative!==null)register(cross,derivative,g)}
    }
  }
  requireTrue(ids.size===1536&&groupRows.size===192,"total");
  for(const [g,rows] of groupRows){
    const family=g.split("-")[2],vs={conditional:["condition-E","condition-E-nuisance","condition-not-E","condition-not-E-nuisance"],polynomial:["derivative","derivative-nuisance","value","value-changed"],limit:["removable","pole-positive","removable-changed","pole-negative"]}[family];
    requireTrue(rows.size===8&&vs.every(v=>rows.has(v+"/en")&&rows.has(v+"/uk")&&rows.get(v+"/en")===rows.get(v+"/uk")),"bilingual group mismatch "+g);
  }
  function collisions(map){return [...map].filter(([,v])=>v.size>1).map(([signature,gs])=>({signature,groups:[...gs].sort()})).sort((a,b)=>a.signature.localeCompare(b.signature,"en"))}
  const ce=collisions(exact),cs=collisions(scaled),cc=collisions(cross);
  function components(edges){
    const p=new Map([...groupRows.keys()].map(g=>[g,g]));
    function root(g){while(p.get(g)!==g)g=p.get(g);return g}
    for(const edge of edges)for(const g of edge.groups.slice(1))p.set(root(g),root(edge.groups[0]));
    const c=new Map();for(const g of p.keys()){const r=root(g);if(!c.has(r))c.set(r,[]);c.get(r).push(g)}
    return [...c.values()].map(a=>a.sort()).sort((a,b)=>a[0].localeCompare(b[0],"en"))
  }
  return {schema:"lab.operation-selection-relevant-groups.v1",rows:ids.size,original_groups:groupRows.size,exact:{unique_signatures:exact.size,collisions:ce,cross_family_derivative_signatures:cross.size,cross_family_derivative_collisions:cc,components:components([...ce,...cc])},conservative_ratio:{unique_ratio_signatures:scaled.size,collisions:cs,components:components([...ce,...cc,...cs])}};
}

function checkSplit(report,assignment,mode="exact"){
  if(!["exact","conservative_ratio"].includes(mode)||!assignment||typeof assignment!=="object"||Array.isArray(assignment))throw Error("split mode/assignment");
  const groups=report[mode].components,all=groups.flat();
  if(Object.keys(assignment).length!==all.length||all.some(g=>!Object.prototype.hasOwnProperty.call(assignment,g)||!["train","dev","test"].includes(assignment[g])))throw Error("incomplete or invalid split mapping");
  const violations=groups.filter(c=>new Set(c.map(g=>assignment[g])).size>1);
  return {mode,valid:violations.length===0,violations};
}
module.exports={auditRelevant,checkSplit};
if(require.main===module){
 const fs=require("node:fs"),path=require("node:path");
 const data=Object.fromEntries(["conditional","polynomial","limit"].map(f=>[f,fs.readFileSync(path.join(__dirname,f+".jsonl"),"utf8").trimEnd().split("\n").map(JSON.parse)]));
 const report=auditRelevant(data);
 if(process.argv[2]){
  const result=checkSplit(report,JSON.parse(fs.readFileSync(process.argv[2],"utf8")),process.argv[3]||"exact");
  console.log(JSON.stringify(result,null,2));if(!result.valid)process.exitCode=2;
 }else console.log(JSON.stringify(report,null,2));
}
