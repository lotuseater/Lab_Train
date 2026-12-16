#!/usr/bin/env node
// Read-only prospective prefix rendering and cost diagnostic; run from checkout root.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
function prefixScene(row,clauses,k){if(!Number.isInteger(k)||k<0||k>clauses.length)throw Error("prefix range");let n=row.pair_count,observed=Array(n).fill(null),relations=[];for(const c of clauses.slice(0,k)){if(c[0]==="observed"){if(!Number.isInteger(c[1])||c[1]<0||c[1]>=n||![0,1].includes(c[2])||observed[c[1]]!==null)throw Error("invalid revealed observation");observed[c[1]]=c[2];}else if(c[0]==="relation"){if(!Number.isInteger(c[1])||!Number.isInteger(c[2])||c[1]<0||c[2]>=n||c[1]>=c[2]||typeof c[3]!=="boolean"||relations.some(x=>x[0]===c[1]&&x[1]===c[2]))throw Error("invalid revealed relation");relations.push(c.slice(1));}else throw Error("invalid clause");}return {task:row.task,pairs:n,observed,relations,query_index:row.evidence.query_index,background:row.evidence.background};}
function solveScene(s){let labels={first_color:["red","blue"],parity:["odd","even"],endpoints:["same","different"],majority:["yes","no"]}[s.task], counts=Object.fromEntries(labels.map(x=>[x,0]));let worlds=0;for(let m=0;m<2**s.pairs;m++){const a=Array.from({length:s.pairs},(_,i)=>(m>>i)&1);if(!s.observed.every((v,i)=>v===null||v===a[i])||!s.relations.every(([i,j,e])=>(a[i]===a[j])===e))continue;worlds++;let n=a.reduce((x,y)=>x+y,0),v=s.task==="first_color"?(a[s.query_index]?"red":"blue"):s.task==="parity"?(n%2?"odd":"even"):s.task==="endpoints"?(a[0]===a.at(-1)?"same":"different"):(n>s.pairs/2?"yes":"no");counts[v]++;}if(!worlds)throw Error("contradiction");let support=labels.filter(x=>counts[x]>0);return {worlds,answer:support.length===1?support[0]:"unknown",answer_counts:counts};}
function audit(files,render,byteLen){const check=(ok,m)=>{if(!ok)throw Error(m)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),names=["final_only","dense","spread_two","target_transition_two","uniform_two_expectation"],keys=["examples","input_utf8_bytes","input_unicode_codepoints","input_whitespace_fields","target_utf8_bytes","target_whitespace_fields","unknown_targets"],blank=()=>Object.fromEntries(keys.map(k=>[k,0])),cost=Object.fromEntries(names.map(n=>[n,{en:blank(),uk:blank()}])),byTask={}, prompts=new Map(),semantic=new Map(),groups=new Set();let prefixes=0,full=0,suffixChecks=0;const tally=(obj,p,a,w)=>{obj.examples+=w;obj.input_utf8_bytes+=w*byteLen(p);obj.input_unicode_codepoints+=w*[...p].length;obj.input_whitespace_fields+=w*p.trim().split(/\s+/u).length;obj.target_utf8_bytes+=w*byteLen(a);obj.target_whitespace_fields+=w*a.trim().split(/\s+/u).length;obj.unknown_targets+=w*(a==="unknown");};
const addKey=(map,key,answer,g,contrast,final)=>{let r=map.get(key);if(!r){r={answer,groups:new Set(),contrasts:new Set(),rows:0,final:0};map.set(key,r);}check(r.answer===answer,"conflicting rendered target");r.groups.add(g);r.contrasts.add(contrast);r.rows++;r.final+=+final;};
for(const task of ["endpoints","first_color","majority","parity"]){const parse=s=>s.trimEnd().split("\n").map(JSON.parse),chat=parse(files["train-"+task+".jsonl"]),evs=parse(files["evidence-"+task+".jsonl"]),id=new Map(chat.map(r=>[r.id,r])),used=new Set();check(id.size===384&&evs.length===192,"population");let taskCost=byTask[task]=Object.fromEntries(names.map(n=>[n,{en:blank(),uk:blank()}]));
for(const ev of evs){check(!groups.has(ev.group_id),"duplicate group");groups.add(ev.group_id);let end=ev.clauses.length,m=end-1,d=ev.prefix.findIndex(p=>p.answer!=="unknown"),strict=Array.from({length:m},(_,i)=>i+1),clamp=(x,lo,hi)=>Math.max(lo,Math.min(hi,x)),adj=m>1?clamp(d<0?1:d-1,1,m-1):1,spread=m>1?[1,m]:strict,target=m>1?[adj,adj+1]:strict;check(ev.prefix.length===end+1&&m>=1,"prefix length");for(const rid of ev.source_ids){const r=id.get(rid);check(r&&!used.has(rid)&&r.group_id===ev.group_id&&r.contrast_id===ev.contrast_id&&r.task===task,"source binding");used.add(rid);let lang=r.language;check(lang==="en"||lang==="uk","language");for(let k=1;k<=end;k++){let s=prefixScene(r,ev.clauses,k),q=render(s,lang),ans=solveScene(s);check(eq(ans,ev.prefix[k]),"independent solver mismatch "+rid+" "+k);prefixes++;if(k===end){check(q===r.messages[0].content&&ans.answer===r.messages[1].content,"full prompt mismatch "+rid);full++;}else{let changed=ev.clauses.map((c,i)=>i<k?c:["unused",999,999]);check(render(prefixScene(r,changed,k),lang)===q,"suffix leaks");suffixChecks++;}
addKey(prompts,lang+"\0"+q,ans.answer,ev.group_id,ev.contrast_id,k===end);addKey(semantic,JSON.stringify([s.task,s.pairs,s.observed,s.relations,s.query_index]),ans.answer,ev.group_id,ev.contrast_id,k===end);
const weights={final_only:+(k===end),dense:1,spread_two:+(k===end||spread.includes(k)),target_transition_two:+(k===end||target.includes(k)),uniform_two_expectation:k===end?1:Math.min(2,m)/m};for(const [n,w] of Object.entries(weights)){if(w){tally(cost[n][lang],q,ans.answer,w);tally(taskCost[n][lang],q,ans.answer,w);}}}}check(used.size<=chat.length,"used bound");}check(used.size===chat.length,"unused source");}
function collision(map){let result={distinct:map.size,total_rows:0,duplicate_rows_beyond_first:0,cross_group_keys:0,cross_contrast_keys:0,cross_group_prefix_final_keys:0,groups_in_cross_contrast_keys:0,max_group_count:0},parent=new Map([...groups].map(g=>[g,g])),affected=new Set();const find=g=>{while(parent.get(g)!==g){g=parent.get(g);}return g;};for(const r of map.values()){result.total_rows+=r.rows;result.duplicate_rows_beyond_first+=r.rows-1;result.max_group_count=Math.max(result.max_group_count,r.groups.size);if(r.groups.size>1){result.cross_group_keys++;if(r.final>0&&r.final<r.rows)result.cross_group_prefix_final_keys++;let gs=[...r.groups],f=find(gs[0]);for(const g of gs.slice(1)){parent.set(find(g),f);}}if(r.contrasts.size>1){result.cross_contrast_keys++;for(const g of r.groups)affected.add(g);}}
result.groups_in_cross_contrast_keys=affected.size;let counts=new Map();for(const g of groups){let f=find(g);counts.set(f,(counts.get(f)||0)+1);}result.group_components=counts.size;result.largest_component=Math.max(...counts.values());return result;}
const tidy=x=>{for(const v of Object.values(x))for(const lang of ["en","uk"])for(const k of keys)v[lang][k]=Math.round(v[lang][k]*1e6)/1e6;return x;};return {groups:groups.size,rendered_prefix_rows:prefixes,full_prompt_byte_equal:full,strict_suffix_mutation_checks:suffixChecks,cost:tidy(cost),by_task:Object.fromEntries(Object.entries(byTask).map(([k,v])=>[k,tidy(v)])),exact_prompt_collisions:collision(prompts),canonical_evidence_collisions:collision(semantic)};}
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
],dir="candidates/temporal-evidence-constraints-v2-20261213",generatorGitBlob="61fbef70dd20a57854f3ec359bcc64e8847425c0";
function run(root=process.cwd()){let folder=path.resolve(root,dir),gp=path.join(folder,'generate.cjs');if(!fs.lstatSync(gp).isFile())throw Error('nonregular generator');const raw=fs.readFileSync(gp),git=crypto.createHash('sha1').update('blob '+raw.length+'\0').update(raw).digest('hex');if(git!==generatorGitBlob)throw Error('generator mismatch');const files={};for(const p of pins){const f=path.join(folder,p.name);if(!fs.lstatSync(f).isFile())throw Error('nonregular input');const b=fs.readFileSync(f);if(b.length!==p.bytes||crypto.createHash('sha256').update(b).digest('hex')!==p.sha256)throw Error('source mismatch '+p.name);files[p.name]=b.toString('utf8');}return audit(files,require(gp).render,s=>Buffer.byteLength(s,'utf8'));}
if(require.main===module){try{console.log(JSON.stringify(run(process.argv[2]),null,2));}catch(e){console.error(e.message);process.exitCode=2;}}
module.exports={prefixScene,solveScene,audit,run};
