function generate() {
  const colors=["amber","cyan","violet","green","white","orange","blue","red"],rows=[];
  for(let g=0;g<56;g++){
    const a=colors[g%8],b=colors[(g%8+1+Math.floor(g/8))%8];
    const targets=g%2===0?[a,b]:[b,a];
    for(const variant of ["left","right","unknown"])for(const language of ["en","uk"])for(let t=0;t<2;t++){
      const target=targets[t],left=variant==="left"?a:variant==="right"?b:null,right=variant==="left"?b:variant==="right"?a:null;
      const label=left===null?"unknown":left===target?"left":"right";
      const p=language==="en"?`Two objects have stable distinct markers ${a} and ${b}. Frame 1: ${a} is left, ${b} is right. Frame 2: both are fully hidden; either may cross. Frame 3: left marker ${left??"unreadable"}, right marker ${right??"unreadable"}. Where is the object originally marked ${target} in frame 3? Answer left, right, or unknown if the evidence does not determine it.`:`Два об'єкти мають сталі різні мітки ${a} та ${b}. Кадр 1: ${a} ліворуч, ${b} праворуч. Кадр 2: обидва повністю приховані; можуть помінятися місцями. Кадр 3: ліва мітка ${left??"нерозбірлива"}, права мітка ${right??"нерозбірлива"}. Де в кадрі 3 об'єкт із початковою міткою ${target}? Відповідай left, right або unknown, якщо даних недостатньо.`;
      rows.push({id:`continuity-${g}-${variant}-${language}${t?"-other":""}`,group:`continuity-${g}`,language,variant,observations:{initial:[a,b],final:[left,right],target},messages:[{role:"user",content:p},{role:"assistant",content:label}]});
    }
  }
  return rows;
}

function audit(rows){
 const groups=new Map(),pairs=new Map(),ids=new Set(),prompts=new Set(),scores=[new Map(),new Map(),new Map()],counts={};
 function tally(map,key,label){if(!map.has(key))map.set(key,{});const a=map.get(key);a[label]=(a[label]??0)+1}
 for(let i=0;i<rows.length;i++){
  const r=rows[i],{initial,final,target}=r.observations,label=r.messages[1].content;
  const possible=[initial,[...initial].reverse()].filter(p=>p.every((v,j)=>final[j]===null||v===final[j]));
  const pos=new Set(possible.map(p=>p.indexOf(target)));
  if(initial.length!==2||new Set(initial).size!==2||!initial.includes(target)||!pos.size||label!==(pos.size!==1?"unknown":pos.has(0)?"left":"right")||ids.has(r.id)||prompts.has(r.messages[0].content))throw Error("bad row "+r.id);
  ids.add(r.id);prompts.add(r.messages[0].content);
  counts[label]=(counts[label]??0)+1;
  if(!groups.has(r.group))groups.set(r.group,[]);groups.get(r.group).push(r);
  const k=JSON.stringify(initial.slice().sort());if(!pairs.has(k))pairs.set(k,new Set());pairs.get(k).add(r.group);
  tally(scores[0],i%12,label);tally(scores[1],JSON.stringify(final),label);tally(scores[2],JSON.stringify([final,target]),label);
 }
 if(rows.length!==672||groups.size!==56||[...groups.values()].some(g=>g.length!==12)||pairs.size!==28||[...pairs.values()].some(g=>g.size!==2)||Object.keys(counts).length!==3||Object.values(counts).some(n=>n!==224))throw Error("coverage");
 return {rows:rows.length,counts,groups:groups.size,unordered_pair_components:pairs.size,component_members:[...pairs].map(([key,v])=>({pair:JSON.parse(key),groups:[...v].sort()})),oracle_correct:scores.map(m=>[...m.values()].reduce((s,v)=>s+Math.max(...Object.values(v)),0))};
}

// Node CLI: checks immutable PR3 data without rewriting it.
import {readFileSync} from "node:fs";
const original=readFileSync(new URL("./train.jsonl", import.meta.url),"utf8");
const generated=generate().map(r=>JSON.stringify(r)).join("\n")+"\n";
if(original!==generated)throw Error("regeneration mismatch");
console.log(JSON.stringify(audit(JSON.parse("["+original.trim().split("\n").join(",")+"]")),null,2));
