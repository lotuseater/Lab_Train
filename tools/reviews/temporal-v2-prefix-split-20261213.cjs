#!/usr/bin/env node
// Read-only public data diagnostic. Run at Lab_Train checkout root.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
function study(files){
const ck=(x,m)=>{if(!x)throw Error(m)},parse=s=>s.trimEnd().split("\n").map(JSON.parse),eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b), groups=[],ids=new Set(),rows=[];
for(const t of ["endpoints","first_color","majority","parity"]){
 const chat=parse(files["train-"+t+".jsonl"]),ev=parse(files["evidence-"+t+".jsonl"]),byId=new Map(chat.map(r=>[r.id,r]));ck(byId.size===384&&ev.length===192,"source count");
 for(const r of ev){ck(!ids.has(r.group_id),"duplicate group");ids.add(r.group_id);let q=byId.get(r.source_ids[0]),u=byId.get(r.source_ids[1]);ck(q&&u&&q.group_id===r.group_id&&u.group_id===r.group_id&&q.contrast_id===r.contrast_id&&u.contrast_id===r.contrast_id&&q.task===t&&u.task===t&&eq(q.evidence,u.evidence),"source join");
 const n=q.pair_count,m=r.clauses.length;ck(n>=3&&n<=6&&m>=2&&r.prefix.length===m+1,"shape");
 const g={id:r.group_id,contrast:r.contrast_id,n,task:t,rows:[]};groups.push(g);
 const obs=Array(n).fill(null),rel=[];let d=r.prefix.findIndex(p=>p.answer!=="unknown"),a=Math.max(1,Math.min(m-2,d<0?1:d-1)),selected=new Set(m===2?[1,m]:[a,a+1,m]);
 for(let k=1;k<=m;k++){const c=r.clauses[k-1];if(c[0]==="observed"){ck(obs[c[1]]===null&&[0,1].includes(c[2]),"obs");obs[c[1]]=c[2];}else{ck(c[0]==="relation","clause");rel.push(c.slice(1));}
  const worlds=[];for(let w=0;w<2**n;w++){let b=Array.from({length:n},(_,i)=>(w>>i)&1);if(obs.every((x,i)=>x===null||x===b[i])&&rel.every(([i,j,e])=>(b[i]===b[j])===e))worlds.push(w);}
  const answers=worlds.map(w=>{let b=Array.from({length:n},(_,i)=>(w>>i)&1),s=b.reduce((x,y)=>x+y,0);return t==="first_color"?(b[q.evidence.query_index]?"red":"blue"):t==="parity"?(s%2?"odd":"even"):t==="endpoints"?(b[0]===b[n-1]?"same":"different"):(s>n/2?"yes":"no");});
  const support=[...new Set(answers)],label=support.length===1?support[0]:"unknown";ck(worlds.length===r.prefix[k].worlds&&label===r.prefix[k].answer,"prefix solver mismatch");
  const row={group:g.id,contrast:g.contrast,task:t,n,k,final:k===m,sparse:selected.has(k),label,observed:obs.filter(x=>x!==null).length,relations:rel.length,canon:JSON.stringify([t,n,obs,rel,q.evidence.query_index]),history:JSON.stringify([n,worlds]),taskHistory:JSON.stringify([t,n,q.evidence.query_index,worlds])};g.rows.push(row);rows.push(row);
 }ck(g.rows.at(-1).label===q.messages[1].content&&g.rows.at(-1).label===u.messages[1].content,"final target");
}}
ck(groups.length===768&&rows.length===3884,"total");
const policies=["group","contrast","original","plus_canonical","plus_task_history","all_history"];
function components(policy){const parent=new Map(groups.map(g=>[g.id,g.id])),first=new Map();function root(g){while(parent.get(g)!==g){parent.set(g,parent.get(parent.get(g)));g=parent.get(g);}return g;}function add(key,id){if(first.has(key))parent.set(root(id),root(first.get(key)));else first.set(key,id);}
for(const g of groups){if(policy!=="group")add("contrast:"+g.contrast,g.id);if(!["group","contrast"].includes(policy))add("history:"+g.rows.at(-1).history,g.id);for(const r of g.rows){if(["plus_canonical","plus_task_history","all_history"].includes(policy))add("canon:"+r.canon,g.id);if(["plus_task_history","all_history"].includes(policy))add("taskHistory:"+r.taskHistory,g.id);if(policy==="all_history")add("history:"+r.history,g.id);}}
const cs=new Map();for(const g of groups){const key=root(g.id),a=cs.get(key)||[];a.push(g);cs.set(key,a);}const list=[...cs.values()].sort((a,b)=>b.length-a.length||a[0].id.localeCompare(b[0].id));return list;}
function cvAssign(cs){const fold=Array.from({length:5},()=>({groups:0,components:0})),m=new Map();for(const c of cs){let i=fold.reduce((best,v,j)=>v.groups<fold[best].groups?j:best,0);fold[i].groups+=c.length;fold[i].components++;for(const g of c)m.set(g.id,i);}return {m,fold};}
const features={task:r=>[r.task],counts:r=>[r.task,r.n,r.observed,r.relations],clause_count:r=>[r.task,r.n,r.k]};
function assess(pool,foldMap,K){let result={};for(const [name,keyFn] of Object.entries(features)){let right=0,total=0,known=0,unknown=0,knownRight=0,unknownRight=0,hit=0;const byFold=[];for(let f=0;f<K;f++){let table=new Map(),fallback=new Map();const tally=(map,k,y)=>{let v=map.get(k)||[0,0];v[y]++;map.set(k,v);};for(const r of pool)if(foldMap.get(r.group)!==f){let y=+(r.label==="unknown");tally(table,JSON.stringify(keyFn(r)),y);tally(fallback,r.task,y);}let a={n:0,correct:0,unknown:0,unknown_correct:0,known:0,known_correct:0,hits:0};for(const r of pool)if(foldMap.get(r.group)===f){let k=JSON.stringify(keyFn(r)),v=table.get(k),y=+(r.label==="unknown");if(v)a.hits++;v=v||fallback.get(r.task)||[1,0];let pred=+(v[1]>v[0]);a.n++;a.correct+=+(pred===y);a[y?"unknown":"known"]++;a[y?"unknown_correct":"known_correct"]+=+(pred===y);}byFold.push(a);right+=a.correct;total+=a.n;known+=a.known;unknown+=a.unknown;knownRight+=a.known_correct;unknownRight+=a.unknown_correct;hit+=a.hits;}result[name]={right,total,accuracy:right/total,known,unknown,known_recall:knownRight/known,unknown_recall:unknownRight/unknown,balanced_accuracy:(knownRight/known+unknownRight/unknown)/2,covered:hit,folds:byFold};}return result;}
function overlap(pool,map,key){let keys=new Map();for(const r of pool){const k=key(r),f=map.get(r.group);if(!keys.has(k))keys.set(k,new Set());keys.get(k).add(f);}return [...keys.values()].filter(s=>s.size>1).length;}
let splits={};for(const p of policies){const cs=components(p),{m,fold}=cvAssign(cs);splits[p]={components:cs.length,sizes:cs.map(c=>c.length),largest:cs[0].length,folds:fold,overlap:{contrast:overlap(rows,m,r=>r.contrast),canonical_prefix:overlap(rows,m,r=>r.canon),task_history_prefix:overlap(rows,m,r=>r.taskHistory),all_history_prefix:overlap(rows,m,r=>r.history),final_history:overlap(rows.filter(r=>r.final),m,r=>r.history)},dense:assess(rows,m,5),target_sparse:assess(rows.filter(r=>r.sparse),m,5)};}
ck(splits.original.components===19&&splits.original.largest===192,"original split reproduction");
for(const [p,k] of [["contrast","contrast"],["original","final_history"],["plus_canonical","canonical_prefix"],["plus_task_history","task_history_prefix"],["all_history","all_history_prefix"]])ck(splits[p].overlap[k]===0,"closure "+p);
const depth=new Map(groups.map(g=>[g.id,g.n-3]));return {groups:groups.length,semantic_rows:rows.length,target_sparse_rows:rows.filter(r=>r.sparse).length,splits,leave_depth_out:{folds:[3,4,5,6].map(n=>groups.filter(g=>g.n===n).length),overlap:{contrast:overlap(rows,depth,r=>r.contrast),canonical_prefix:overlap(rows,depth,r=>r.canon),all_history_prefix:overlap(rows,depth,r=>r.history)},dense:assess(rows,depth,4),target_sparse:assess(rows.filter(r=>r.sparse),depth,4)}};}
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
  },
  {
    "name": "train-endpoints.jsonl",
    "git_blob": "bce8797c57a5b2be4a0616a447691423ae953d14",
    "bytes": 573936,
    "sha256": "6afd926e842c9028e362b59b4657b7a2759c272d50cad70ffeeef0c6863ef77e"
  },
  {
    "name": "train-first_color.jsonl",
    "git_blob": "44d1fc0d1e0e46f7256868f59495cdaea38b00e0",
    "bytes": 550235,
    "sha256": "fa5b3fe44c83098fce6d9d253558d1bcd1fb0da67fc4427e3d25c989c8fa6aad"
  },
  {
    "name": "train-majority.jsonl",
    "git_blob": "175969d0a6fc87db24fdd61edb01f363a35b6e58",
    "bytes": 559123,
    "sha256": "8d61794dd94d77597857801df3f3171323a741b17492cb2d50e7d8b96054f6f2"
  },
  {
    "name": "train-parity.jsonl",
    "git_blob": "d2d578b4768885453712b11192aeed24df93a081",
    "bytes": 568857,
    "sha256": "821171041210d49187aab77e71a89159230875433879a32f67c8e5f738d9c441"
  }
],dir="candidates/temporal-evidence-constraints-v2-20261213";
function run(root=process.cwd()){const files={};for(const p of pins){const f=path.join(root,dir,p.name);if(!fs.lstatSync(f).isFile())throw Error('nonregular input');const b=fs.readFileSync(f);if(b.length!==p.bytes||crypto.createHash('sha256').update(b).digest('hex')!==p.sha256)throw Error('source mismatch '+p.name);files[p.name]=b.toString('utf8');}return study(files);}
if(require.main===module){try{console.log(JSON.stringify(run(process.argv[2]),null,2));}catch(e){console.error(e.message);process.exitCode=2;}}
module.exports={study,run};
