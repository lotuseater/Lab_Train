// Public candidate preview; does not pack, tokenize or admit data.
import {readFileSync,mkdirSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {join} from "node:path";
function render(rows,target,seed){
  if(!["answer","worked_response"].includes(target))throw Error("explicit target required");
  if(!Number.isInteger(seed)||seed<=0||seed>0xffffffff)throw Error("invalid seed");
  const ids=new Set(),prompts=new Set(),graph=new Map(),orbits=new Map(),groupIds=new Map();
  const edge=(a,b)=>{if(!graph.has(a))graph.set(a,new Set());graph.get(a).add(b)};
  for(const r of rows){
    if(r.schema!=="lab.parity-counterfactual-candidate.v1"||r.admission!=="candidate_not_admitted"||r.split!=="train"||typeof r.id!=="string"||typeof r.group_id!=="string"||ids.has(r.id)||prompts.has(r.prompt)||!["en","uk"].includes(r.lang)||typeof r.bits!=="string"||!/^[01]+$/.test(r.bits))throw Error("invalid source row");
    ids.add(r.id);prompts.add(r.prompt);
    const c=[...r.bits].reduce((a,b)=>a+(b==="1"),0),parity=c%2?"odd":"even";
    const prompt=r.lang==="en"?`Binary string: ${r.bits}\nIs the number of ones even or odd?`:`Двійковий рядок: ${r.bits}\nКількість одиниць парна чи непарна?`;
    const answer=r.lang==="en"?parity:(c%2?"непарна":"парна");
    const worked=r.lang==="en"?`Number of ones: ${c}.\nAnswer: ${answer}`:`Кількість одиниць: ${c}.\nВідповідь: ${answer}`;
    if(r.prompt!==prompt||r.count!==c||r.parity!==parity||r.answer!==answer||r.worked_response!==worked)throw Error("prompt/target mismatch");
    const orbit=`${r.bits.length}:${c}`,g="g:"+r.group_id,o="o:"+orbit;edge(g,o);edge(o,g);
    if(!orbits.has(orbit))orbits.set(orbit,new Set());orbits.get(orbit).add(r.group_id);
    if(!groupIds.has(r.group_id))groupIds.set(r.group_id,[]);groupIds.get(r.group_id).push(r);
  }
  if(rows.length!==768||groupIds.size!==96||[...groupIds.values()].some(x=>x.length!==8))throw Error("unexpected pinned candidate population");
  const seen=new Set(),components=[],componentByGroup=new Map();
  for(const start of [...graph.keys()].sort()){
    if(seen.has(start))continue;const q=[start];seen.add(start);
    for(let i=0;i<q.length;i++)for(const n of graph.get(q[i]))if(!seen.has(n)){seen.add(n);q.push(n)}
    const groups=q.filter(x=>x.startsWith("g:")).map(x=>x.slice(2)).sort(),counts=q.filter(x=>x.startsWith("o:")).map(x=>x.slice(2)).sort();
    const component="orbit-component:"+groups[0];for(const g of groups)componentByGroup.set(g,component);
    components.push({component,groups,orbits:counts});
  }
  let s=seed>>>0;
  const next=()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return s>>>0};
  const ordered=rows.slice().sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);
  for(let i=ordered.length-1;i>0;i--){const j=next()%(i+1);[ordered[i],ordered[j]]=[ordered[j],ordered[i]]}
  const messages=ordered.map(r=>({messages:[{role:"user",content:r.prompt},{role:"assistant",content:r[target]}]}));
  const sidecar=ordered.map((r,i)=>({row:i,id:r.id,group_id:r.group_id,orbit:`${r.bits.length}:${r.count}`,component:componentByGroup.get(r.group_id)}));
  const hist={};for(let i=0;i<ordered.length;i++){const key=i%4;const h=hist[key]||[0,0];h[Number(ordered[i].parity==="odd")]++;hist[key]=h}
  const shared=[...orbits].filter(([,g])=>g.size>1);
  return {messages,sidecar,audit:{rows:rows.length,nominal_groups:groupIds.size,orbit_classes:orbits.size,shared_orbit_classes:shared.length,groups_with_shared_orbits:new Set(shared.flatMap(([,g])=>[...g])).size,rows_in_shared_orbits:rows.filter(r=>orbits.get(`${r.bits.length}:${r.count}`).size>1).length,components:components.length,component_group_sizes:components.map(c=>c.groups.length).sort((a,b)=>b-a),shuffled_mod4_label_counts:hist,shuffled_mod4_in_sample_majority:Object.values(hist).reduce((a,h)=>a+Math.max(...h),0)/rows.length},components};
}
const [input,target,seedText,outDir]=process.argv.slice(2);
if(!input||!target||!seedText||!outDir||process.argv.length!==6)throw Error("usage: node render-preview.mjs train-candidates.jsonl answer|worked_response SEED NEW_OUTPUT_DIR");
const data=readFileSync(input);const sha=createHash("sha256").update(data).digest("hex");
if(sha!=="b15f38fdefccad56b995e46f77f847c8dd0857b9db67dac9f1f4bf0f5e5dc96d")throw Error("pinned candidate SHA256 mismatch");
const result=render(data.toString("utf8").trimEnd().split("\n").map(JSON.parse),target,Number(seedText));
mkdirSync(outDir); // refuses existing directory, no overwrite
writeFileSync(join(outDir,"messages.jsonl"),result.messages.map(x=>JSON.stringify(x)).join("\n")+"\n",{flag:"wx"});
writeFileSync(join(outDir,"index.json"),JSON.stringify({source_sha256:sha,target,seed:Number(seedText),rows:result.sidecar,components:result.components,audit:result.audit},null,2)+"\n",{flag:"wx"});
console.log(JSON.stringify(result.audit,null,2));
