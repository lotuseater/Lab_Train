"use strict";
// Read-only candidate preflight. The finalized registry performs the authoritative materialization.
const fs=require("fs"),path=require("path"),crypto=require("crypto");
const {extend,verify}=require("../extension-chain/authored-extension.cjs");
const {checks}=require("./checks.cjs");
const p=require("./policy.json");
function blob(s){const b=Buffer.from(s,"utf8");return crypto.createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");}
function readPinned(file,expected){const s=fs.readFileSync(file,"utf8");if(blob(s)!==expected)throw Error("pin mismatch "+file+" "+blob(s));return s;}
const parentDir=process.argv[2];
if(!parentDir)throw Error("usage: node preflight.cjs <materialized-parent-dir>");
const parse=s=>s.trimEnd().split("\n").map(JSON.parse);
const parent=parse(readPinned(path.join(parentDir,"values.jsonl"),p.parent.values_jsonl_git_blob_sha1));
const sources=JSON.parse(readPinned(path.join(parentDir,"sources.json"),p.parent.sources_json_git_blob_sha1));
const add=p.inputs.flatMap(x=>{const a=parse(readPinned(path.join(__dirname,x.path),x.git_blob_sha1));if(a.length!==x.rows)throw Error("row count "+x.path);return a;});
const nodes=new Set([...parent.flatMap(r=>[r.group_id,r.original_group_id]),...add.map(r=>r.group_id)]);
const missing=[...new Set(p.co_split_links.flat().filter(id=>!nodes.has(id)))];
console.log("PREFLIGHT_LINKS "+JSON.stringify({missing,link_count:p.co_split_links.length}));
if(missing.length)throw Error("unknown related groups");
const out=extend(p,parent,sources,add),result=verify(p,parent,sources,add,checks);
const all=[...parent,...add],norm=s=>s.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();
const prev=new Set(parent.map(r=>norm(r.prompt)));
const base=path.resolve(__dirname,"../..");
const vr=path.join(base,"values-politics-bilingual-20261213-v3"),pr=path.join(base,"values-practical-review-20261213");
const gen=require(path.join(vr,"generate.cjs")).build(JSON.parse(fs.readFileSync(path.join(vr,"cards.json"),"utf8")),JSON.parse(fs.readFileSync(path.join(vr,"mechanisms.json"),"utf8"))).all;
const pp=JSON.parse(fs.readFileSync(path.join(pr,"selection-policy.json"),"utf8"));
const src={};for(const x of pp.inputs)src[x.path]=readPinned(path.join(base,x.path),x.blob);
const mixed=require(path.join(pr,"materialize.cjs")).select(pp,src).output;
for(const r of [...gen,...mixed])prev.add(norm(r.prompt));
const overlap=add.filter(r=>prev.has(norm(r.prompt))).map(r=>r.id);
const groups=new Map(out.rows.map(r=>[r.id,r.group_id]));
const stop=new Set("a an the is are was were be been it its in on of for to and or as at by from with that this these those can could should would may must do does did what how why who their they them you your one two not no some if then which also other only each more than have has had about into because when same says say someone person people use give write explain propose".split(" "));
const tok=s=>s.toLowerCase().normalize("NFKC").match(/[\p{L}\p{N}]+/gu)||[];
const en=all.filter(r=>r.language==="en"),terms=en.map(r=>new Set(tok(r.prompt).filter(x=>!stop.has(x)))),freq=new Map();
for(const t of terms)for(const x of t)freq.set(x,(freq.get(x)||0)+1);
const ws=terms.map(t=>new Map([...t].map(x=>[x,Math.log((en.length+1)/(freq.get(x)+1))]))),len=ws.map(m=>Math.sqrt([...m.values()].reduce((s,x)=>s+x*x,0))),near=[];
for(let i=parent.length/2;i<en.length;i++)for(let j=0;j<i;j++){let v=0;for(const [w,k] of ws[i])if(ws[j].has(w))v+=k*ws[j].get(w);v/=len[i]*len[j]||1;if(v>=.26&&groups.get(en[i].id)!==groups.get(en[j].id))near.push({new:en[i].case_id,other:en[j].case_id,other_group:en[j].original_group_id||en[j].group_id,s:+v.toFixed(4)});}
near.sort((a,b)=>b.s-a.s);
const count=(r,k)=>Object.fromEntries([...new Set(r.map(x=>x[k]))].sort().map(s=>[s,r.filter(x=>x[k]===s).length]));
const report={output_blob:blob(out.rows.map(r=>JSON.stringify(r)).join("\n")+"\n"),rows:out.rows.length,cases:new Set(out.rows.map(r=>r.case_id)).size,groups:new Set(out.rows.map(r=>r.group_id)).size,positive:Object.keys(result.checks).length,checks:result.checks,negative:Object.keys(result.negative).length,negative_controls:result.negative,exact_overlap:overlap,prior_reference_rows:parent.length+gen.length+mixed.length,by_subtopic:count(out.rows.filter(r=>r.language==="en"),"subtopic"),new_subtopic:count(add.filter(r=>r.language==="en"),"subtopic"),new_section:count(add.filter(r=>r.language==="en"),"section"),lexical_cross_group_pairs:near.length,lexical_candidates:near.slice(0,60),audit:out.audit};
console.log("PREFLIGHT_REPORT "+JSON.stringify(report));
if(overlap.length)throw Error("exact overlap with earlier public data");
