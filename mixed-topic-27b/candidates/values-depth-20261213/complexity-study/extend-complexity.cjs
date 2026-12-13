"use strict";
const norm=s=>s.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();
const parse=s=>s.trimEnd().split("\n").map(JSON.parse);
const jsonl=a=>a.map(r=>JSON.stringify(r)).join("\n")+"\n";
function extend(policy,parent,sources,addition){
 const fail=m=>{throw Error(m)};
 if(parent.length!==policy.parent.rows||new Set(parent.map(r=>r.case_id)).size!==policy.parent.cases)fail("parent cardinality");
 if(addition.length!==policy.input.rows||new Set(addition.map(r=>r.case_id)).size!==policy.input.cases||new Set(addition.map(r=>r.group_id)).size!==policy.input.groups)fail("addition cardinality");
 const all=[...parent,...addition];
 for(const r of all){
  if(r.topic!=="values"||!["en","uk"].includes(r.language)||typeof r.prompt!=="string"||!r.prompt.trim()||typeof r.answer!=="string"||!r.answer.trim()||!r.id||!r.case_id||!r.group_id||r.admission!=="candidate_not_admitted"||r.origin==="generated_condition"||!Array.isArray(r.source_refs))fail("invalid row "+r.id);
  if(r.kind==="factual"&&!r.source_refs.length)fail("unsourced fact "+r.id);
  for(const id of r.source_refs)if(!sources[id])fail("unresolved source "+id);
 }
 const oldCases=new Set(parent.map(r=>r.case_id)),oldGroups=new Set(parent.flatMap(r=>[r.group_id,r.original_group_id]));
 for(const r of addition)if(r.schema!=="lab.values-complexity.v1"||r.kind!=="scenario"||r.origin!=="independently_authored"||r.paraphrase_id!==1||r.source_refs.length||oldCases.has(r.case_id)||oldGroups.has(r.group_id)||r.original_group_id)fail("invalid added row "+r.id);
 const nodes=new Set(), uf=new Map();
 function find(x){if(!uf.has(x))uf.set(x,x);if(uf.get(x)!==x)uf.set(x,find(uf.get(x)));return uf.get(x);}
 function join(a,b){a=find(a);b=find(b);if(a!==b)uf.set(a<b?b:a,a<b?a:b);}
 for(const r of parent){if(!r.original_group_id)fail("missing parent lineage");nodes.add(r.group_id);nodes.add(r.original_group_id);join(r.group_id,r.original_group_id);}
 for(const r of addition){nodes.add(r.group_id);find(r.group_id);}
 for(const l of policy.co_split_links){if(!Array.isArray(l)||l.length<2||l.some(x=>!nodes.has(x)))fail("invalid co-split link "+JSON.stringify(l));for(const x of l.slice(1))join(l[0],x);}
 for(const g of policy.contrast_groups){const a=addition.filter(r=>r.group_id===g);if(new Set(a.map(r=>r.case_id)).size<2)fail("missing contrast group "+g);}
 const rows=all.map(r=>({...r,original_group_id:r.original_group_id||r.group_id,group_id:find(r.original_group_id||r.group_id),selection_revision:"values-complexity-20261213"}));
 const pairs=new Map();
 for(const r of rows){if(!pairs.has(r.case_id))pairs.set(r.case_id,[]);pairs.get(r.case_id).push(r);}
 for(const [id,rs] of pairs)if(rs.length!==2||new Set(rs.map(r=>r.language)).size!==2||new Set(rs.map(r=>r.group_id)).size!==1||new Set(rs.map(r=>r.subtopic)).size!==1)fail("bad pair "+id);
 if(rows.length!==policy.expected.rows||pairs.size!==policy.expected.cases||new Set(rows.map(r=>r.id)).size!==rows.length||new Set(rows.map(r=>norm(r.prompt))).size!==rows.length)fail("output count or duplicate");
 const word=s=>s.toLowerCase().normalize("NFKC").match(/[\p{L}\p{N}]+/gu)||[];
 const grams=s=>{const a=word(s);return new Set(a.slice(0,-2).map((_,i)=>a.slice(i,i+3).join(" ")));};
 const sim=(a,b)=>{let n=0;for(const x of a)if(b.has(x))n++;return n/(a.size+b.size-n||1);};
 const near={};
 for(const l of ["en","uk"]){const a=parent.filter(r=>r.language===l).map(r=>({id:r.case_id,g:grams(r.prompt)})),b=addition.filter(r=>r.language===l).map(r=>({id:r.case_id,g:grams(r.prompt)}));let best={similarity:-1};for(const r of b)for(const q of a){const s=sim(r.g,q.g);if(s>best.similarity)best={similarity:s,new_case:r.id,prior_case:q.id};}near[l]=best;}
 const count=(a,k)=>Object.fromEntries([...new Set(a.map(r=>r[k]))].sort().map(x=>[x,a.filter(r=>r[k]===x).length]));
 return {rows,sources,audit:{parent_rows:parent.length,new_rows:addition.length,output_rows:rows.length,output_cases:pairs.size,output_groups:new Set(rows.map(r=>r.group_id)).size,new_cases:policy.input.cases,local_new_groups:policy.input.groups,contrast_groups:policy.contrast_groups.length,normalized_unique_prompts:rows.length,generated_rows:0,factual_cases:new Set(rows.filter(r=>r.kind==="factual").map(r=>r.case_id)).size,source_refs_resolved:true,nearest_word_trigram_jaccard:near,output_cases_by_subtopic:count(rows.filter(r=>r.language==="en"),"subtopic"),new_cases_by_section:count(addition.filter(r=>r.language==="en"),"section"),admission:"candidate_not_admitted"}};
}
function routeCheck(answer,end){
 const positions=[...answer.matchAll(/\(([1-3]),([1-3])\)/g)].map(m=>[+m[1],+m[2]]);
 return positions.length===9&&positions[0].join(",")==="1,1"&&positions[8].join(",")===end&&new Set(positions.map(p=>p.join(","))).size===9&&positions.slice(1).every((p,i)=>Math.abs(p[0]-positions[i][0])+Math.abs(p[1]-positions[i][1])===1);
}
function hamiltonianCounts(){
 const neighbors=i=>[i-3,i+3,i-1,i+1].filter(j=>j>=0&&j<9&&(Math.abs(j-i)===3||Math.floor(j/3)===Math.floor(i/3)));
 const counts=Array(9).fill(0);
 function visit(i,mask){if(mask===511){counts[i]++;return;}for(const j of neighbors(i))if(!(mask&(1<<j)))visit(j,mask|(1<<j));}
 visit(0,1);return counts;
}
function verify(policy,parent,sources,additions){
 const a=extend(policy,parent,sources,additions),b=extend(policy,parent,sources,additions);
 if(JSON.stringify(a)!==JSON.stringify(b))throw Error("nondeterministic");
 const row=(id,l="en")=>a.rows.find(r=>r.case_id==="vp26z-"+id&&r.language===l);
 const checks={},check=(k,v)=>checks[k]=Boolean(v),counts=hamiltonianCounts();
 for(const l of ["en","uk"]){
  check("northeast_route_"+l,routeCheck(row("creative-grid-route",l).answer,"3,3"));
  check("southeast_route_"+l,routeCheck(row("creative-grid-impossible",l).answer,"1,3"));
  const s=row("creative-microfiction",l).answer;
  check("three_sentence_story_"+l,(s.match(/[.!?](?=\s|$)/g)||[]).length===3);
  const ac=row("creative-poem-form",l).answer.split("\n");
  check("four_line_acrostic_"+l,ac.length===4&&ac.map(x=>x[0]).join("")===(l==="en"?"FREE":"ВОЛЯ"));
  check("six_symbol_sequence_"+l,row("creative-combinatorial",l).answer.includes("○ △ △ ○ ▽ ○"));
 }
 check("exhaustive_grid_feasible_and_impossible",counts[8]>0&&counts[2]>0&&counts[5]===0);
 check("grid_parity_answer",row("creative-grid-parity").answer.startsWith("No.")&&row("creative-grid-parity","uk").answer.startsWith("Ні."));
 check("two_repairs_budget",90+310===400&&row("bridge-deadline").answer.includes("€400"));
 check("unverified_ramp_not_installed",row("bridge-deadline-unknown").answer.startsWith("Do not install"));
 check("receipt_denominators",40/50===0.8&&8/50===0.16&&8/40===0.2&&40-8===32&&row("repair-measure-consequence").answer.includes("32 sent corrections"));
 check("flagged_posterior",Math.round(1000*80/(80+90))/10===47.1&&row("truth-bayesian").answer.includes("47.1%"));
 check("micro_vs_macro",Math.round(10000*69/110)/100===62.73&&(0.9+0.6)/2===0.75&&row("truth-replication-weights").answer.includes("62.73%"));
 check("repair_threshold",12/20===0.6&&row("priority-benefit-threshold").answer.includes("60%"));
 check("seven_hours",4+3===7&&row("priority-choice-multiple").answer.includes("4 + 3 = 7"));
 check("four_groups_unique",1+2+3+4===10&&row("creative-constrained-solution").answer.includes("only multiset"));
 check("priced_consent_contrast",row("corporate-profit-contrast").answer.startsWith("No.")&&row("corporate-profit-contrast").group_id===row("corporate-profit-coercive").group_id);
 check("restriction_contrast",row("freedom-coercion-emergency").group_id===row("freedom-coercion-pretext").group_id);
 check("preserve_prior_text",parent.every(r=>a.rows.some(q=>q.id===r.id&&q.prompt===r.prompt&&q.answer===r.answer&&JSON.stringify(q.source_refs)===JSON.stringify(r.source_refs))));
 const neg={},clone=x=>JSON.parse(JSON.stringify(x));
 const tests=[
  ["missing_pair",()=>extend(policy,parent,sources,additions.slice(2))],
  ["repeated_language",()=>{const x=clone(additions);x[1].language=x[0].language;return extend(policy,parent,sources,x);}],
  ["duplicate_prompt",()=>{const x=clone(additions);x[0].prompt=parent[0].prompt;return extend(policy,parent,sources,x);}],
  ["bad_link",()=>{const p=clone(policy);p.co_split_links.push(["unknown","vp26z-ramp-immediate-action"]);return extend(p,parent,sources,additions);}],
  ["missing_contrast",()=>{const p=clone(policy);p.contrast_groups.push("unknown");return extend(p,parent,sources,additions);}],
  ["generated_row",()=>{const x=clone(additions);x[0].origin="generated_condition";return extend(policy,parent,sources,x);}],
  ["foreign_topic",()=>{const x=clone(additions);x[0].topic="politics";return extend(policy,parent,sources,x);}],
  ["unknown_source",()=>{const x=clone(parent);x[0].source_refs=["unknown"];return extend(policy,x,sources,additions);}],
  ["wrong_parent_size",()=>extend(policy,parent.slice(2),sources,additions)]
 ];
 for(const [k,f] of tests){try{f();neg[k]="FAIL accepted";}catch(e){neg[k]="PASS rejected: "+e.message;}}
 if(Object.values(checks).some(x=>!x)||Object.values(neg).some(x=>!x.startsWith("PASS")))throw Error("verification failure "+JSON.stringify({checks,neg}));
 return {audit:a.audit,checks,negative:neg,hamiltonian_paths_by_endpoint:counts,deterministic:true};
}
if(typeof module!=="undefined")module.exports={extend,verify,parse,jsonl,routeCheck,hamiltonianCounts};
if(typeof require!=="undefined"&&require.main===module){
 const fs=require("fs"),path=require("path"),crypto=require("crypto");
 const policy=JSON.parse(fs.readFileSync(path.join(__dirname,"complexity-policy.json"),"utf8"));
 const verifyOnly=process.argv[2]==="--verify",parentDir=process.argv[verifyOnly?3:2],out=process.argv[3];
 if(!parentDir||(!verifyOnly&&(!out||fs.existsSync(out))))throw Error("Usage: node extend-complexity.cjs --verify PARENT_DIR | PARENT_DIR NEW_OUTPUT_DIR");
 function read(p,sha){const b=fs.readFileSync(p);const h=crypto.createHash("sha1").update(Buffer.from("blob "+b.length+"\0")).update(b).digest("hex");if(h!==sha)throw Error("pin mismatch "+p);return b.toString("utf8");}
 const parent=parse(read(path.join(parentDir,"values.jsonl"),policy.parent.values_jsonl_git_blob_sha1));
 const sources=JSON.parse(read(path.join(parentDir,"sources.json"),policy.parent.sources_json_git_blob_sha1));
 const additions=parse(read(path.join(__dirname,policy.input.path),policy.input.git_blob_sha1));
 const evidence=verify(policy,parent,sources,additions);
 if(!verifyOnly){
  const a=extend(policy,parent,sources,additions),data=jsonl(a.rows),src=JSON.stringify(a.sources,null,2)+"\n",hash=s=>crypto.createHash("sha256").update(s).digest("hex");
  fs.mkdirSync(out);
  fs.writeFileSync(path.join(out,"values.jsonl"),data,{flag:"wx"});
  fs.writeFileSync(path.join(out,"sources.json"),src,{flag:"wx"});
  fs.writeFileSync(path.join(out,"audit.json"),JSON.stringify({...evidence,values_sha256:hash(data),sources_sha256:hash(src)},null,2)+"\n",{flag:"wx"});
 }
 console.log(JSON.stringify(evidence,null,2));
}
