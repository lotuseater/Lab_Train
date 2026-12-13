#!/usr/bin/env node
// Read-only diagnostic; run from the Lab_Train root. Source-pinned via PR50.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
function study(rows){
 const check=(v,m)=>{if(!v)throw Error(m)}, keys=["groups","extra_labels","unknown_labels","known_labels","wrong_if_final_repeated","known_group_unknown_covered","both_strict_labels_covered","immediate_transition_covered"],zero=()=>Object.fromEntries(keys.map(k=>[k,0])),add=(a,b,w=1)=>{for(const k of keys)a[k]+=b[k]*w;},allNames=["first","middle","last","uniform_one","oracle_predecision_one","spread_two","uniform_two","uniform_adjacent_two","clause_type_boundary_two","oracle_adjacent_two","dense"],total=Object.fromEntries(allNames.map(n=>[n,zero()])),by_task={},hist={},facts={groups:0,known_final:0,unknown_final:0,known_first_at_final:0,known_first_at_first:0,known_first_interior:0,strict_both_labels_possible:0,groups_no_strict:0,groups_one_strict:0,known_label_regressions:0};let seen=new Set();
 for(const r of rows){check(!seen.has(r.group_id),"duplicate group");seen.add(r.group_id);check(Array.isArray(r.clauses)&&r.prefix.length===r.clauses.length+1,"prefix length");let ps=r.prefix.map(p=>p.answer),last=ps.length-1,m=last-1,final=ps[last],d=ps.findIndex(x=>x!=="unknown"),known=final!=="unknown";check(ps[0]==="unknown","unexpected prefix0");check(known?d>=1&&ps.slice(d).every(x=>x===final):d===-1,"nonmonotone answer");facts.groups++;facts[known?"known_final":"unknown_final"]++;if(known)facts[d===last?"known_first_at_final":d===1?"known_first_at_first":"known_first_interior"]++;if(m===0)facts.groups_no_strict++;if(m===1)facts.groups_one_strict++;if(known&&d>=2&&d<=m)facts.strict_both_labels_possible++;hist[String(m)]=(hist[String(m)]||0)+1;
 let all=Array.from({length:m},(_,i)=>i+1), choose2=Math.min(2,m),task=by_task[r.task]??(by_task[r.task]=Object.fromEntries(allNames.map(n=>[n,zero()])));
 const evaluate=idx=>{check(new Set(idx).size===idx.length&&idx.every(i=>Number.isInteger(i)&&i>0&&i<last),"invalid index");let u=idx.filter(i=>ps[i]==="unknown").length,k=idx.length-u;return {groups:1,extra_labels:idx.length,unknown_labels:u,known_labels:k,wrong_if_final_repeated:idx.filter(i=>ps[i]!==final).length,known_group_unknown_covered:+(known&&u>0),both_strict_labels_covered:+(u>0&&k>0),immediate_transition_covered:+(known&&idx.includes(d-1)&&(d===last||idx.includes(d)))};};
 const record=(name,choices)=>{check(choices.length>0,"empty choices");for(const idx of choices){let e=evaluate(idx),w=1/choices.length;add(total[name],e,w);add(task[name],e,w);}};
 const one=i=>m?[i]:[],adj=i=>choose2===2?[i,i+1]:all, clamp=(i,lo,hi)=>Math.max(lo,Math.min(hi,i));
 record("first",[one(1)]);record("middle",[one(Math.ceil(m/2))]);record("last",[one(m)]);record("uniform_one",m?all.map(i=>[i]):[[]]);record("oracle_predecision_one",[one(known&&d>1?d-1:m?1:0)]);
 let pairs=[];for(let i=1;i<=m;i++)for(let j=i+1;j<=m;j++)pairs.push([i,j]);record("uniform_two",pairs.length?pairs:[all]);record("uniform_adjacent_two",choose2===2?all.slice(0,-1).map(adj):[all]);record("spread_two",[choose2===2?[1,m]:all]);let firstRelation=r.clauses.findIndex(c=>c[0]==="relation");record("clause_type_boundary_two",[choose2===2?adj(clamp(firstRelation,1,m-1)):all]);record("oracle_adjacent_two",[choose2===2?adj(clamp(known?d-1:1,1,m-1)):all]);record("dense",[all]);
 }
 const tidy=o=>{for(const [name,c] of Object.entries(o)){for(const k of keys)c[k]=Math.round(c[k]*1e6)/1e6;check(Math.abs(c.unknown_labels+c.known_labels-c.extra_labels)<1e-5,"label accounting");}return o;};
 for(const n of ["first","middle","last","uniform_one","oracle_predecision_one"])check(Math.abs(total[n].extra_labels-total.first.extra_labels)<1e-6,"one budget");
 for(const n of ["spread_two","uniform_two","uniform_adjacent_two","clause_type_boundary_two","oracle_adjacent_two"])check(Math.abs(total[n].extra_labels-total.spread_two.extra_labels)<1e-6,"two budget");
 return {facts,strict_prefix_count_histogram:hist,total:tidy(total),by_task:Object.fromEntries(Object.entries(by_task).map(([k,v])=>[k,tidy(v)]))};
}
const pins=[
  {
    "name": "evidence-endpoints.jsonl",
    "git_blob": "7c70058b4fbead747ae3fb4ec03ad52479adf50c",
    "bytes": 188420,
    "sha256": "008233dc707c2e2cca1eb5a86b9eff73f00ba413727ad4033cffa4351ffae8a9"
  },
  {
    "name": "evidence-first_color.jsonl",
    "git_blob": "5769f78d831e147423173ea1d97d5415899b4ef4",
    "bytes": 178740,
    "sha256": "d707af1937d0e88a8927f9392e2f6eb8879ec0456b1ec1d23c7b3b32709ae2a7"
  },
  {
    "name": "evidence-majority.jsonl",
    "git_blob": "bced8695cd44620aea11781988bc1832502c52d8",
    "bytes": 173370,
    "sha256": "e056ea9e1854f2ca5363121d9f61bb3818e17f39247af8ff161f455b98d343ed"
  },
  {
    "name": "evidence-parity.jsonl",
    "git_blob": "ba88c392c2d9b1e96d75760151cfeeb8daaae100",
    "bytes": 181811,
    "sha256": "9c44a6b0c023232848ab80c7a767a94a8f32c882815e429b3c0755e409d64d64"
  }
],dir="candidates/temporal-evidence-constraints-v2-20261213";
function run(root=process.cwd()){let rows=[];for(const p of pins){const f=path.join(root,dir,p.name);if(!fs.lstatSync(f).isFile())throw Error('nonregular input');const b=fs.readFileSync(f);if(b.length!==p.bytes||crypto.createHash('sha256').update(b).digest('hex')!==p.sha256)throw Error('source mismatch '+p.name);rows.push(...b.toString('utf8').trimEnd().split('\n').map(JSON.parse));}return study(rows);}
if(require.main===module){try{console.log(JSON.stringify(run(process.argv[2]),null,2));}catch(e){console.error(e.message);process.exitCode=2;}}
module.exports={study,run};
