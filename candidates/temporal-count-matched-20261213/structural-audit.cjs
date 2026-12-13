#!/usr/bin/env node
// Read-only structural diagnostic on pinned public TRAIN candidate.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
function study(files){
 const ck=(x,m)=>{if(!x)throw Error(m)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),taskNames=["endpoints","first_color","majority","parity"],data=[],groups=new Map(),seen=new Set(),worldkeys=new Set();
 const labelLists={endpoints:["same","different","unknown"],first_color:["red","blue","unknown"],majority:["yes","no","unknown"],parity:["odd","even","unknown"]};
 for(const t of taskNames){let lines=files["train-"+t+".jsonl"].trimEnd().split("\n").map(JSON.parse);ck(lines.length===192,"file row count");for(const r of lines){ck(r.task===t&&!seen.has(r.id),"row identity");seen.add(r.id);let g=groups.get(r.group_id)||[];g.push(r);groups.set(r.group_id,g);}}
 for(const [id,g] of groups){ck(g.length===2&&new Set(g.map(x=>x.language)).size===2&&eq(g[0].evidence,g[1].evidence)&&g[0].messages[1].content===g[1].messages[1].content,"language group");const row=g.find(x=>x.language==="en"),s=row.evidence,n=s.n,t=row.task,label=row.messages[1].content,anchor=s.observed.findIndex(v=>v!==null),v=s.observed[anchor],adj=Array.from({length:n},()=>[]),edgeSet=new Set();ck(n>=7&&n<=10&&s.task===t&&[0,1].includes(v)&&s.observed.filter(x=>x!==null).length===1,"graph shape");
 for(const [i,j,e] of s.relations){ck(Number.isInteger(i)&&Number.isInteger(j)&&i>=0&&i<j&&j<n&&typeof e==="boolean"&&!edgeSet.has(i+","+j),"edge");edgeSet.add(i+","+j);adj[i].push([j,e]);adj[j].push([i,e]);}ck(adj.every(x=>x.length===2),"degree");
 const component=Array(n).fill(-1),offset=Array(n).fill(-1),comps=[];for(let i=0;i<n;i++)if(component[i]<0){let k=comps.length,q=[i];component[i]=k;offset[i]=0;for(let j=0;j<q.length;j++)for(const [l,e] of adj[q[j]]){let x=offset[q[j]]^+!e;if(component[l]<0){component[l]=k;offset[l]=x;q.push(l);}else ck(component[l]===k&&offset[l]===x,"inconsistent cycle");}comps.push(q);}
 ck(comps.length===2,"component count");
 const ac=component[anchor],fc=1-ac,free=comps[fc].length,anch=comps[ac].length,freeMembers=comps[fc].slice().sort((a,b)=>a-b),knownBits=comps[ac].map(i=>v^offset[anchor]^offset[i]),anchRed=knownBits.reduce((a,b)=>a+b,0),freeRed=comps[fc].reduce((a,i)=>a+offset[i],0),low=anchRed+Math.min(freeRed,free-freeRed),high=anchRed+Math.max(freeRed,free-freeRed);
 let worlds=[],answers=new Set();for(let mask=0;mask<2**n;mask++){let bits=Array.from({length:n},(_,i)=>(mask>>i)&1);if(bits[anchor]!==v||!s.relations.every(([i,j,e])=>(bits[i]===bits[j])===e))continue;worlds.push(mask);let sum=bits.reduce((a,b)=>a+b,0);answers.add(t==="first_color"?(bits[s.query]?"red":"blue"):t==="endpoints"?(bits[0]===bits[n-1]?"same":"different"):t==="parity"?(sum%2?"odd":"even"):(sum>n/2?"yes":"no"));}
 let h=JSON.stringify([n,worlds]);ck(worlds.length===2&&!worldkeys.has(h)&&label===(answers.size===1?[...answers][0]:"unknown"),"world/target identity");worldkeys.add(h);
 let signedAnswer=t==="first_color"?(component[s.query]===ac?((v^offset[anchor]^offset[s.query])?"red":"blue"):"unknown"):t==="endpoints"?(component[0]===component[n-1]?(offset[0]===offset[n-1]?"same":"different"):"unknown"):t==="parity"?(free%2?"unknown":((anchRed+freeRed)%2?"odd":"even")):(low>n/2?"yes":high<=n/2?"no":"unknown");ck(signedAnswer===label,"component algebra");
 let unsignedKnown=t==="first_color"?component[s.query]===ac:t==="endpoints"?component[0]===component[n-1]:t==="parity"?free%2===0:null;
 const signCounts=comps.map((q,j)=>q.reduce((a,i)=>a+adj[i].filter(([k,e])=>i<k&&!e).length,0));
 const match=[t,n,s.observed,s.query,s.relations.length,s.relations.filter(e=>e[2]).length,adj.map(a=>a.length),comps.length],size=[anch,free],connect=t==="first_color"?[component[s.query]===ac]:t==="endpoints"?[component[0]===component[n-1],component[0]===ac,component[n-1]===ac]:[],signedSummary=[signCounts[ac],signCounts[fc]],unsignedPartition=freeMembers;
 data.push({id,t,n,contrast:row.contrast_id,label,known:label!=="unknown",match,size,connect,signedSummary,unsignedPartition,unsignedKnown,anchRed,freeRed,low,high,query:s.query,anchor,v,offset});
 }
 ck(data.length===384,"population");
 const features={matched:x=>x.match,component_sizes:x=>[x.match,x.size],unsigned_connectivity:x=>[x.match,x.size,x.connect],unsigned_partition:x=>[x.match,x.unsignedPartition],component_sign_counts:x=>[x.match,x.size,x.connect,x.signedSummary]};
 let triplets=new Map();for(const x of data){let a=triplets.get(x.contrast)||[];a.push(x);triplets.set(x.contrast,a);}ck(triplets.size===128,"contrast count");for(const a of triplets.values())ck(a.length===3&&new Set(a.map(x=>x.label)).size===3&&a.every(x=>eq(x.match,a[0].match)),"contrast match");
 function ceiling(pool,fn){let buckets=new Map();for(const x of pool){let k=JSON.stringify(fn(x)),a=buckets.get(k)||[];a.push(x);buckets.set(k,a);}let known=pool.filter(x=>x.known).length,unknown=pool.length-known;let full=0,ba=0,collision=0;for(const a of buckets.values()){let labels=new Map();for(const x of a)labels.set(x.label,(labels.get(x.label)||0)+1);full+=Math.max(...labels.values());let k=a.filter(x=>x.known).length,u=a.length-k;ba+=Math.max(k/known,u/unknown)/2;collision+=+(labels.size>1);}const ids=new Set(pool.map(x=>x.contrast));let eligible=0;for(const id of ids){let a=pool.filter(x=>x.contrast===id);if(a.length===3&&new Set(a.map(x=>JSON.stringify(fn(x)))).size===3)eligible++;}return {rows:pool.length,keys:buckets.size,mixed_keys:collision,full_correct_ceiling:full,full_accuracy_ceiling:full/pool.length,binary_balanced_ceiling:ba,triplets_with_three_distinct_keys:eligible};}
 // Fixed features do not include the held-out length itself; lookup is trained only on other lengths.
 const transferable={base:x=>[x.t,x.v,x.size[0]/(x.size[0]+x.size[1])>=.5],size_parity:x=>[x.t,x.v,x.size[0]%2,x.size[1]%2,x.size[0]>x.size[1]],connectivity:x=>[x.t,x.v,x.size[0]%2,x.size[1]%2,x.connect],sign_parity:x=>[x.t,x.v,x.size[0]%2,x.size[1]%2,x.connect,(x.signedSummary[0]/2)%2,(x.signedSummary[1]/2)%2]};
 function fitLookup(train,fn){let tab=new Map(),prior=new Map();function add(map,key,x){let a=map.get(key)||[0,0,0];a[labelLists[x.t].indexOf(x.label)]++;map.set(key,a);}for(const x of train){add(tab,JSON.stringify(fn(x)),x);add(prior,x.t,x);}return x=>{let v=tab.get(JSON.stringify(fn(x))),a=v||prior.get(x.t);let best=a.indexOf(Math.max(...a)),knownScore=(a[0]+a[1])/a.reduce((s,z)=>s+z,0);return {label:labelLists[x.t][best],known:knownScore>2/3,hit:!!v};};}
 function metrics(pool,pred){let c={n:0,full:0,known:0,unknown:0,known_correct:0,unknown_correct:0,hits:0},tr=new Map();for(const x of pool){let p=pred(x);c.n++;c.full+=+(p.label===x.label);c[x.known?"known":"unknown"]++;c[x.known?"known_correct":"unknown_correct"]+=+(p.known===x.known);c.hits+=+p.hit;let a=tr.get(x.contrast)||[];a.push(p.label===x.label);tr.set(x.contrast,a);}return {...c,accuracy:c.full/c.n,known_recall:c.known_correct/c.known,unknown_recall:c.unknown_correct/c.unknown,balanced_accuracy:(c.known_correct/c.known+c.unknown_correct/c.unknown)/2,all_three_correct:[...tr.values()].filter(a=>a.length===3&&a.every(Boolean)).length};}
 const output={};for(const t of taskNames){let pool=data.filter(x=>x.t===t);let analytic=t==="majority"?null:metrics(pool,x=>({known:x.unsignedKnown,label:x.unsignedKnown?labelLists[t][0]:"unknown",hit:true}));const folds={};for(const [name,fn] of Object.entries(transferable)){let results=[];for(let n=7;n<=10;n++){let test=pool.filter(x=>x.n===n),train=pool.filter(x=>x.n!==n),predict=fitLookup(train,fn);results.push({n,...metrics(test,predict)});}folds[name]={folds:results,mean_balanced_accuracy:results.reduce((s,x)=>s+x.balanced_accuracy,0)/4,mean_full_accuracy:results.reduce((s,x)=>s+x.accuracy,0)/4,total_triplets_all_correct:results.reduce((s,x)=>s+x.all_three_correct,0)};}
 output[t]={ceiling:Object.fromEntries(Object.entries(features).map(([k,f])=>[k,ceiling(pool,f)])),unsigned_analytic:analytic,transferable:folds};}
 return {groups:data.length,rows:seen.size,triplets:triplets.size,exact_component_formula_checks:data.length,by_task:output,unconditional_signed_component_oracle_correct:data.length};
}
const pins=[
  {
    "path": "train-endpoints.jsonl",
    "git_blob": "53364f6ccb6ffb01892bd38cfacd4af6b0422b6f",
    "rows": 192,
    "bytes": 294269
  },
  {
    "path": "train-first_color.jsonl",
    "git_blob": "26ef3d927cd45b7863fbc85a8b77159307319fed",
    "rows": 192,
    "bytes": 283343
  },
  {
    "path": "train-majority.jsonl",
    "git_blob": "ea775ce266c5ed30c47de54c8279ddc3d8205fd6",
    "rows": 192,
    "bytes": 289830
  },
  {
    "path": "train-parity.jsonl",
    "git_blob": "5406c907aae250c8ce3512f7c38f98c4cbaa7a72",
    "rows": 192,
    "bytes": 287927
  }
],dir="candidates/temporal-count-matched-20261213";
function run(root=process.cwd()){const files={};for(const p of pins){const f=path.join(root,dir,p.path);if(!fs.lstatSync(f).isFile())throw Error('nonregular input');const b=fs.readFileSync(f),git=crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');if(b.length!==p.bytes||git!==p.git_blob)throw Error('source mismatch '+p.path);files[p.path]=b.toString('utf8');}return study(files);}
if(require.main===module){try{console.log(JSON.stringify(run(process.argv[2]),null,2));}catch(e){console.error(e.message);process.exitCode=2;}}
module.exports={study,run};
