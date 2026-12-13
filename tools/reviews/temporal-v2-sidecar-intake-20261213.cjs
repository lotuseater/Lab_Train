#!/usr/bin/env node
// Read-only source-bound audit; run from Lab_Train root. No admission or dataset writes.
const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto');
function audit(files,pins,hashText,bytes){const ck=(x,msg)=>{if(!x)throw Error(msg);},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);let tasks=["endpoints","first_color","majority","parity"], expected=tasks.flatMap(t=>["evidence-"+t+".jsonl","train-"+t+".jsonl"]).sort();ck(eq(Object.keys(files).sort(),expected),"inventory");ck(eq(pins.map(p=>p.name).sort(),expected),"pin inventory");const rows={};for(const p of pins){let s=files[p.name];ck(typeof s==="string"&&s.endsWith("\n"),"newline "+p.name);ck(bytes(s)===p.bytes&&hashText("sha1","blob "+p.bytes+"\0"+s)===p.git_blob&&hashText("sha256",s)===p.sha256,"digest "+p.name);rows[p.name]=s.slice(0,-1).split("\n").map(JSON.parse);}
let seenIds=new Set(),seenGroups=new Set(),counts={},total={chat:0,derived:0,strict_nonempty_prefixes:0,strict_prefix_different_from_final:0,strict_prefix_known:0,strict_prefix_unknown:0,known_groups:0,unknown_groups:0};for(const task of tasks){const chat=rows["train-"+task+".jsonl"],evidence=rows["evidence-"+task+".jsonl"],byId=new Map(),used=new Set();const c={chat:chat.length,derived:evidence.length,strict_nonempty_prefixes:0,strict_prefix_different_from_final:0,strict_prefix_known:0,strict_prefix_unknown:0,known_groups:0,unknown_groups:0};ck(chat.length===384&&evidence.length===192,"row count");for(const row of chat){ck(row.task===task&&!seenIds.has(row.id),"chat id/task");seenIds.add(row.id);byId.set(row.id,row);}
for(const ev of evidence){ck(ev.task===task&&!seenGroups.has(ev.group_id)&&ev.source_ids.length===2&&new Set(ev.source_ids).size===2,"derived identity");seenGroups.add(ev.group_id);ck(!["id","source_id","prompt","messages"].some(k=>k in ev),"derived shape");let members=ev.source_ids.map(id=>{ck(byId.has(id)&&!used.has(id),"dangling or repeated source id");used.add(id);return byId.get(id)});ck(eq(members.map(x=>x.language).sort(),["en","uk"]),"language");ck(eq(members[0].evidence,members[1].evidence),"bilingual evidence mismatch");for(const row of members){ck(row.group_id===ev.group_id&&row.contrast_id===ev.contrast_id&&row.pair_count===ev.pair_count,"group binding");ck(row.messages.length===2&&row.messages[0].role==="user"&&row.messages[1].role==="assistant"&&row.messages[1].content===ev.final.answer,"target binding");let e=row.evidence,clauses=e.observed.flatMap((v,i)=>v===null?[]:[["observed",i,v]]).concat(e.relations.map(r=>["relation",...r]));ck(eq(clauses,ev.clauses),"clause binding");}
ck(ev.prefix.length===ev.clauses.length+1&&eq(ev.prefix.at(-1),ev.final),"prefix final");let prev=Infinity;for(const p of ev.prefix){const a=Object.entries(p.answer_counts);ck(Number.isInteger(p.worlds)&&p.worlds>0&&p.worlds<=prev&&a.every(([_,n])=>Number.isInteger(n)&&n>=0)&&a.reduce((s,[_,n])=>s+n,0)===p.worlds,"world counts");let support=a.filter(([_,n])=>n>0);ck(p.answer===(support.length===1?support[0][0]:"unknown"),"support answer");prev=p.worlds;}for(const p of ev.prefix.slice(1,-1)){c.strict_nonempty_prefixes++;if(p.answer!==ev.final.answer)c.strict_prefix_different_from_final++;if(p.answer==="unknown")c.strict_prefix_unknown++;else c.strict_prefix_known++;}if(ev.final.answer==="unknown")c.unknown_groups++;else c.known_groups++;}
ck(used.size===chat.length,"unused chat source");counts[task]=c;for(const k of Object.keys(total))total[k]+=c[k];}return {files:pins,counts,total};}
const dir="candidates/temporal-evidence-constraints-v2-20261213", pins=[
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
];
function run(root=process.cwd()){const folder=path.join(root,dir);const files={};for(const name of fs.readdirSync(folder).filter(n=>n.endsWith('.jsonl'))){const file=path.join(folder,name);if(!fs.lstatSync(file).isFile())throw Error('nonregular '+name);const raw=fs.readFileSync(file);const s=raw.toString('utf8');if(!Buffer.from(s,'utf8').equals(raw))throw Error('invalid UTF8 '+name);files[name]=s;}return audit(files,pins,(kind,s)=>crypto.createHash(kind).update(s,'utf8').digest('hex'),s=>Buffer.byteLength(s,'utf8'));}
if(require.main===module){try{console.log(JSON.stringify(run(process.argv[2]),null,2));}catch(e){console.error(e.message);process.exitCode=2;}}
module.exports={audit,run,pins};
