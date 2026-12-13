// Original deterministic public training-only synthetic data.
import {writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
function generate(){
 let state=0x5d67e239;
 const rng=()=>{state^=state<<13;state^=state>>>17;state^=state<<5;return state>>>0;};
 const shuffle=a=>{for(let i=a.length-1;i>0;i--){const j=rng()%(i+1);[a[i],a[j]]=[a[j],a[i]]}return a;};
 const used=new Set(),rows=[];
 for(const n of [9,12,15,18,23,28,33,38])for(let g=0;g<12;g++){
   let views,hidden,anchor,flip;
   for(let trial=0;trial<10000;trial++){
     const positions=shuffle(Array.from({length:n},(_,i)=>i));
     hidden=positions.slice(0,2).sort((a,b)=>a-b);anchor=positions[2];flip=positions[3];
     const a=Array.from({length:n},()=>String(rng()&1));for(const i of hidden)a[i]="?";
     const b=a.slice();b[flip]=b[flip]==="1"?"0":"1";
     const strings=[a.join(""),b.join("")];
     if(strings.every(s=>!used.has(s))){views=strings;break}
   }
   if(!views)throw Error("generation exhausted");
   views.forEach(s=>used.add(s));
   const group=`partial-parity-n${n}-g${String(g).padStart(2,"0")}`;
   const anchoredHidden=hidden[rng()%2];
   for(let v=0;v<2;v++)for(let r=0;r<3;r++){
     const observed=views[v],visibleOnes=[...observed].filter(c=>c==="1").length;
     const edge=(r===2?[anchoredHidden,anchor]:hidden).slice().sort((a,b)=>a-b).map(i=>i+1);
     const relation=r===0?"same":r===1?"different":v===0?"same":"different";
     const parity=r===2?"unknown":(visibleOnes+(relation==="different"?1:0))%2?"odd":"even";
     for(const lang of ["en","uk"]){
       const answer=lang==="en"?parity:({even:"парна",odd:"непарна",unknown:"неможливо визначити"})[parity];
       const prompt=lang==="en"?`Bit string (positions start at 1): ${observed}\nThe bits at positions ${edge[0]} and ${edge[1]} are known to be ${relation==="same"?"equal":"different"}.\nIs the number of ones in the complete string even, odd, or impossible to determine? The ? symbols are hidden bits.`:`Двійковий рядок (позиції нумеруються від 1): ${observed}\nВідомо, що біти на позиціях ${edge[0]} та ${edge[1]} ${relation==="same"?"однакові":"різні"}.\nКількість одиниць у повному рядку парна, непарна чи її неможливо визначити? Символи ? позначають приховані біти.`;
       const worked=lang==="en"?(parity==="unknown"?`Visible ones: ${visibleOnes}. One hidden bit is fixed by the relation; the other can be either 0 or 1. Both parities are possible.\nAnswer: unknown`:`Visible ones: ${visibleOnes}. The hidden pair contributes ${relation==="same"?"an even":"an odd"} number of ones.\nAnswer: ${answer}`):(parity==="unknown"?`Видимих одиниць: ${visibleOnes}. Один прихований біт визначається умовою, а інший може бути 0 або 1. Можливі обидві парності.\nВідповідь: неможливо визначити`:`Видимих одиниць: ${visibleOnes}. Пара прихованих бітів додає ${relation==="same"?"парну":"непарну"} кількість одиниць.\nВідповідь: ${answer}`);
       rows.push({schema:"lab.parity-partial-evidence-candidate.v1",id:`${group}-v${v}-r${r}-${lang}`,group_id:group,lang,topic:"logic-probability-reasoning",family:"parity-partial-evidence",split:"train",prompt,answer,worked_response:worked,observed,edge,relation,parity,view:v,case:r,flip_position:flip+1,admission:"candidate_not_admitted"});
     }
   }
 }
 return shuffle(rows);
}
function audit(rows){
 let checks=0;const check=(condition,message)=>{checks++;if(!condition)throw Error(message)};
 const seenId=new Set(),seenPrompt=new Set(),groups=new Map(),observations=new Map(),lengths=new Map();
 function parse(p,lang){
  const e=lang==="en"?/^Bit string \(positions start at 1\): ([01?]+)\nThe bits at positions (\d+) and (\d+) are known to be (equal|different)\.\nIs the number of ones in the complete string even, odd, or impossible to determine\? The \? symbols are hidden bits\.$/:/^Двійковий рядок \(позиції нумеруються від 1\): ([01?]+)\nВідомо, що біти на позиціях (\d+) та (\d+) (однакові|різні)\.\nКількість одиниць у повному рядку парна, непарна чи її неможливо визначити\? Символи \? позначають приховані біти\.$/;
  const m=p.match(e);if(!m)throw Error("prompt format");
  return {observed:m[1],edge:[Number(m[2]),Number(m[3])],relation:["equal","однакові"].includes(m[4])?"same":"different"};
 }
 function enumerate(observed,edge,relation){
  const hidden=[...observed].flatMap((x,i)=>x==="?"?[i]:[]);
  if(hidden.length!==2||edge.length!==2||edge[0]<1||edge[1]>observed.length||edge[0]>=edge[1])throw Error("invalid evidence");
  const labels=new Set(),solutions=[];
  for(let i=0;i<4;i++){
   const full=[...observed];full[hidden[0]]=String(i&1);full[hidden[1]]=String((i>>1)&1);
   const same=full[edge[0]-1]===full[edge[1]-1];
   if(same!==(relation==="same"))continue;
   const parity=full.reduce((acc,b)=>acc^Number(b),0);
   labels.add(parity?"odd":"even");solutions.push(full.join(""));
  }
  if(!solutions.length)throw Error("inconsistent evidence");
  return {label:labels.size===2?"unknown":[...labels][0],solutions:solutions.length};
 }
 const cueRecords={mask:[],relation:[],observed:[],endpoint_type:[],length_relation:[]};
 for(const row of rows){
  check(row.schema==="lab.parity-partial-evidence-candidate.v1"&&row.split==="train"&&row.admission==="candidate_not_admitted"&&["en","uk"].includes(row.lang),"schema");
  check(typeof row.id==="string"&&typeof row.group_id==="string"&&!seenId.has(row.id)&&!seenPrompt.has(row.prompt),"duplicate");
  seenId.add(row.id);seenPrompt.add(row.prompt);
  const p=parse(row.prompt,row.lang);
  check(p.observed===row.observed&&JSON.stringify(p.edge)===JSON.stringify(row.edge)&&p.relation===row.relation,"prompt binding");
  const oracle=enumerate(p.observed,p.edge,p.relation);
  check(oracle.solutions===2&&oracle.label===row.parity,"enumerated label");
  const a=row.lang==="en"?oracle.label:({even:"парна",odd:"непарна",unknown:"неможливо визначити"})[oracle.label];
  check(row.answer===a,"answer");
  const n=p.observed.length,ones=p.observed.replaceAll("0","").replaceAll("?","").length,hiddenEdge=p.edge.filter(i=>p.observed[i-1]==="?").length;
  const independent=hiddenEdge===1?"unknown":((ones+(p.relation==="different"?1:0))%2?"odd":"even");
  check(hiddenEdge===1||hiddenEdge===2,"edge topology");
  check(independent===oracle.label,"analytic crosscheck");
  const expectedWorked=row.lang==="en"?(oracle.label==="unknown"?`Visible ones: ${ones}. One hidden bit is fixed by the relation; the other can be either 0 or 1. Both parities are possible.\nAnswer: unknown`:`Visible ones: ${ones}. The hidden pair contributes ${p.relation==="same"?"an even":"an odd"} number of ones.\nAnswer: ${a}`):(oracle.label==="unknown"?`Видимих одиниць: ${ones}. Один прихований біт визначається умовою, а інший може бути 0 або 1. Можливі обидві парності.\nВідповідь: неможливо визначити`:`Видимих одиниць: ${ones}. Пара прихованих бітів додає ${p.relation==="same"?"парну":"непарну"} кількість одиниць.\nВідповідь: ${a}`);
  check(row.worked_response===expectedWorked,"worked response");
  if(observations.has(p.observed))check(observations.get(p.observed)===row.group_id,"observation group closure");else observations.set(p.observed,row.group_id);
  const group=groups.get(row.group_id)||[];group.push(row);groups.set(row.group_id,group);
  const counts=lengths.get(n)||{even:0,odd:0,unknown:0,en:0,uk:0};counts[oracle.label]++;counts[row.lang]++;lengths.set(n,counts);
  for(const [key,value] of Object.entries({mask:p.observed.replace(/[01]/g,"x"),relation:p.relation,observed:p.observed,endpoint_type:String(hiddenEdge),length_relation:n+":"+p.relation}))cueRecords[key].push([value,oracle.label]);
 }
 for(const [id,g] of groups){
  check(g.length===12,"group size");
  const get=(v,r,l)=>g.find(x=>x.view===v&&x.case===r&&x.lang===l);
  for(let v=0;v<2;v++){
   let labels=[];
   for(let r=0;r<3;r++){
    const a=get(v,r,"en"),b=get(v,r,"uk");check(a&&b&&a.observed===b.observed&&a.parity===b.parity&&a.relation===b.relation&&JSON.stringify(a.edge)===JSON.stringify(b.edge),"translation pair");
    check(a.observed===get(v,0,"en").observed,"matched masked input");labels.push(a.parity);
    check(a.relation===(r===0?"same":r===1?"different":v===0?"same":"different"),"matched relation");
   }
   check(new Set(labels).size===3,"all labels under identical observation");
  }
  const a=get(0,0,"en"),b=get(1,0,"en");const changes=[...a.observed].flatMap((x,i)=>x!==b.observed[i]?[i+1]:[]);
  check(a.observed.length===b.observed.length&&changes.length===1&&changes[0]===a.flip_position&&a.flip_position===b.flip_position&&a.observed[changes[0]-1]!=="?"&&b.observed[changes[0]-1]!=="?","visible counterfactual");
  check(get(0,0,"en").parity!==get(1,0,"en").parity&&get(0,1,"en").parity!==get(1,1,"en").parity,"paired label flip");
  for(const rel of ["same","different"]){const l=g.filter(x=>x.lang==="en"&&x.relation===rel).map(x=>x.parity);check(l.length===3&&new Set(l).size===3,"relation label balance")}
 }
 check(rows.length===1152&&groups.size===96&&observations.size===192&&lengths.size===8,"population");
 for(const c of lengths.values())check(c.even===48&&c.odd===48&&c.unknown===48&&c.en===72&&c.uk===72,"length balance");
 const cues={};
 for(const [name,records] of Object.entries(cueRecords)){
  const map=new Map();
  for(const [key,label] of records){const h=map.get(key)||{even:0,odd:0,unknown:0};h[label]++;map.set(key,h)}
  cues[name]={keys:map.size,in_sample_max_accuracy:[...map.values()].reduce((s,h)=>s+Math.max(h.even,h.odd,h.unknown),0)/records.length};
 }
 for(const key of ["mask","relation","observed","length_relation"])check(Math.abs(cues[key].in_sample_max_accuracy-1/3)<1e-12,"shortcut balance");
 check(Math.abs(cues.endpoint_type.in_sample_max_accuracy-2/3)<1e-12,"topology knowability control");
 return {checks,rows:rows.length,groups:groups.size,distinct_masked_observations:observations.size,distinct_semantic_cases:rows.length/2,counts_by_length:Object.fromEntries([...lengths.entries()].sort((a,b)=>a[0]-b[0])),shortcut_controls:cues};
}
const rows=generate();const data=rows.map(r=>JSON.stringify(r)).join("\n")+"\n";const result=audit(JSON.parse(JSON.stringify(rows)));const sha256=createHash("sha256").update(data,"utf8").digest("hex");if(sha256!=="1457f8b81ed6b5923e88948173a7c4f8ed1e7b71b2108ade9f250e3b41df7892")throw Error("generated bytes differ");if(process.argv[2])writeFileSync(process.argv[2],data,{flag:"wx"});console.log(JSON.stringify({sha256,...result},null,2));
