#!/usr/bin/env node
// Read-only public training candidate shortcut diagnostic. No model/pack mutation.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
function study(files){
 const ck=(v,m)=>{if(!v)throw Error(m)},tasks=["endpoints","first_color","majority","parity"],rows=[],ids=new Set();let nChecks=0;
 for(const t of tasks){let a=files["evidence-"+t+".jsonl"].trimEnd().split("\n").map(JSON.parse);ck(a.length===192,"task count");for(const g of a){const n=g.pair_count,m=g.clauses.length;ck(g.task===t&&!ids.has(g.group_id)&&n>=3&&n<=6&&m>=2&&g.prefix.length===m+1,"group shape");ids.add(g.group_id);let d=g.prefix.findIndex(p=>p.answer!=="unknown"),i=Math.max(1,Math.min(m-2,d<0?1:d-1)),selected=new Set(m===2?[1,m]:[i,i+1,m]),o=0,r=0,seen=new Set(),known=false;
 for(let k=1;k<=m;k++){const c=g.clauses[k-1],p=g.prefix[k];if(c[0]==="observed"){ck(Number.isInteger(c[1])&&c[1]>=0&&c[1]<n&&[0,1].includes(c[2])&&!seen.has("o"+c[1]),"observation");seen.add("o"+c[1]);o++;}else{ck(c[0]==="relation"&&Number.isInteger(c[1])&&Number.isInteger(c[2])&&c[1]>=0&&c[1]<c[2]&&c[2]<n&&typeof c[3]==="boolean"&&!seen.has("r"+c[1]+","+c[2]),"relation");seen.add("r"+c[1]+","+c[2]);r++;}
 const v=Object.values(p.answer_counts),support=Object.keys(p.answer_counts).filter(x=>p.answer_counts[x]>0);ck(v.every(x=>Number.isInteger(x)&&x>=0)&&v.reduce((x,y)=>x+y,0)===p.worlds&&p.worlds>0&&p.answer===(support.length===1?support[0]:"unknown")&&(!known||p.answer===g.final.answer),"prefix label support");known=p.answer!=="unknown";nChecks++;
 rows.push({group:g.group_id,t,n,o,r,y:+known,final:k===m,sparse:selected.has(k)});
 }ck(g.prefix[m].answer===g.final.answer,"final target");}}
 ck(ids.size===768&&rows.length===3884,"population");
 const panel={dense:rows,target_sparse:rows.filter(x=>x.sparse),final_only:rows.filter(x=>x.final)},features={
 raw:x=>[1,...tasks.slice(1).map(t=>+(t===x.t)),x.o,x.r],
 normalized:x=>[1,...tasks.slice(1).map(t=>+(t===x.t)),x.o/x.n,x.r/x.n,x.r/(x.n*(x.n-1)/2)],
 interactions:x=>[1,...tasks.flatMap(t=>{const b=+(t===x.t);return [b,b*x.o/x.n,b*x.r/x.n,b*x.r/(x.n*(x.n-1)/2),b*(x.o+x.r)/x.n];})]};
 const sigmoid=z=>1/(1+Math.exp(-Math.max(-35,Math.min(35,z))));
 function fit(train,fn,weighting){const cnt=new Map();for(const x of train)cnt.set(x.group,(cnt.get(x.group)||0)+1);let data=train.map(x=>({y:x.y,f:fn(x),w:weighting==="group"?1/cnt.get(x.group):1})),mass=[0,0];for(const a of data)mass[a.y]+=a.w;for(const a of data)a.w/=2*mass[a.y];let w=Array(data[0].f.length).fill(0),grad=Array(w.length);for(let it=0;it<450;it++){grad.fill(0);for(const a of data){let z=0;for(let j=0;j<w.length;j++)z+=w[j]*a.f[j];let e=(sigmoid(z)-a.y)*a.w;for(let j=0;j<w.length;j++)grad[j]+=e*a.f[j];}for(let j=0;j<w.length;j++)w[j]-=.65*(grad[j]+(j===0?0:.003*w[j]));}ck(w.every(Number.isFinite),"nonfinite fit");return x=>sigmoid(fn(x).reduce((s,v,j)=>s+v*w[j],0));}
 function evaluate(test,predict){let c={n:0,known:0,unknown:0,known_correct:0,unknown_correct:0,brier:0};for(const x of test){let p=predict(x),z=+(p>=.5);ck(Number.isFinite(p)&&p>=0&&p<=1,"invalid prediction");c.n++;c[x.y?"known":"unknown"]++;c[x.y?"known_correct":"unknown_correct"]+=+(z===x.y);c.brier+=(p-x.y)**2;}return c;}
 function metrics(c){return {...c,accuracy:(c.known_correct+c.unknown_correct)/c.n,known_recall:c.known_correct/c.known,unknown_recall:c.unknown_correct/c.unknown,balanced_accuracy:(c.known_correct/c.known+c.unknown_correct/c.unknown)/2,brier:c.brier/c.n};}
 const methods=["always_unknown","clause_count_ge_n",...Object.keys(features).flatMap(x=>[x+"_row",x+"_group"])],out={};
 for(const [name,pool] of Object.entries(panel)){out[name]={};for(const method of methods){let sum={n:0,known:0,unknown:0,known_correct:0,unknown_correct:0,brier:0},folds=[];for(let n=3;n<=6;n++){let train=pool.filter(x=>x.n!==n),test=pool.filter(x=>x.n===n),tr=new Set(train.map(x=>x.group));ck(test.every(x=>!tr.has(x.group)),"split leak");let pred=method==="always_unknown"?()=>0:method==="clause_count_ge_n"?x=>+(x.o+x.r>=x.n):fit(train,features[method.slice(0,method.lastIndexOf("_"))],method.endsWith("_group")?"group":"row");const z=evaluate(test,pred);for(const k in sum)sum[k]+=z[k];folds.push({heldout_intervals:n,...metrics(z)});}out[name][method]={...metrics(sum),folds};}
 // Label collision: same count-only feature vector has both known and unknown examples even when n and task fixed.
 let buckets=new Map();for(const x of pool){let k=JSON.stringify([x.t,x.n,x.o,x.r]),a=buckets.get(k)||[0,0];a[x.y]++;buckets.set(k,a);}out[name].count_collision={keys:buckets.size,mixed_keys:[...buckets.values()].filter(x=>x.every(v=>v>0)).length,rows_in_mixed_keys:[...buckets.values()].filter(x=>x.every(v=>v>0)).reduce((s,x)=>s+x[0]+x[1],0),unavoidable_in_sample_errors:[...buckets.values()].reduce((s,x)=>s+Math.min(...x),0)};}
 return {groups:ids.size,rows:rows.length,validated_prefixes:nChecks,panels:out};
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
function run(root=process.cwd()){const files={};for(const p of pins){const f=path.join(root,dir,p.name);if(!fs.lstatSync(f).isFile())throw Error('nonregular input');const b=fs.readFileSync(f);if(b.length!==p.bytes||crypto.createHash('sha256').update(b).digest('hex')!==p.sha256)throw Error('source mismatch '+p.name);files[p.name]=b.toString('utf8');}return study(files);}
if(require.main===module){try{console.log(JSON.stringify(run(process.argv[2]),null,2));}catch(e){console.error(e.message);process.exitCode=2;}}
module.exports={study,run};
