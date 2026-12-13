"use strict";
const norm=s=>s.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();
const parse=s=>s.trimEnd().split("\n").map(JSON.parse);
const jsonl=rs=>rs.map(r=>JSON.stringify(r)).join("\n")+"\n";
function extend(p,parent,sources,add){
 const fail=m=>{throw Error(m)};
 const e=p.expected;
 if(parent.length!==p.parent.rows||new Set(parent.map(r=>r.case_id)).size!==p.parent.cases)fail("parent cardinality");
 if(add.length!==e.new_rows||new Set(add.map(r=>r.case_id)).size!==e.new_cases||new Set(add.map(r=>r.group_id)).size!==e.new_local_groups)fail("addition cardinality");
 const all=[...parent,...add],oldCases=new Set(parent.map(r=>r.case_id)),oldGroups=new Set(parent.flatMap(r=>[r.group_id,r.original_group_id]));
 for(const r of all){
  if(r.topic!=="values"||!["en","uk"].includes(r.language)||typeof r.prompt!=="string"||!r.prompt.trim()||typeof r.answer!=="string"||!r.answer.trim()||!r.id||!r.case_id||!r.group_id||r.admission!=="candidate_not_admitted"||r.origin==="generated_condition"||!Array.isArray(r.source_refs))fail("invalid row "+r.id);
  if(r.kind==="factual"&&!r.source_refs.length)fail("unsourced fact "+r.id);
  for(const s of r.source_refs)if(!sources[s])fail("unresolved source "+s);
 }
 for(const r of add)if(r.schema!=="lab.values-judgment.v1"||r.kind!=="scenario"||r.origin!=="independently_authored"||r.paraphrase_id!==1||r.source_refs.length||oldCases.has(r.case_id)||oldGroups.has(r.group_id)||r.original_group_id)fail("invalid addition "+r.id);
 const uf=new Map(),nodes=new Set();
 function find(s){if(!uf.has(s))uf.set(s,s);if(uf.get(s)!==s)uf.set(s,find(uf.get(s)));return uf.get(s);}
 function join(a,b){a=find(a);b=find(b);if(a!==b)uf.set(a<b?b:a,a<b?a:b);}
 for(const r of parent){if(!r.original_group_id)fail("missing parent lineage");nodes.add(r.group_id);nodes.add(r.original_group_id);join(r.group_id,r.original_group_id);}
 for(const r of add){nodes.add(r.group_id);find(r.group_id);}
 for(const l of p.co_split_links){if(!Array.isArray(l)||l.length<2||l.some(s=>!nodes.has(s)))fail("bad link "+JSON.stringify(l));for(const s of l.slice(1))join(l[0],s);}
 for(const g of p.contrast_groups)if(new Set(add.filter(r=>r.group_id===g).map(r=>r.case_id)).size!==2)fail("bad contrast "+g);
 const rows=all.map(r=>({...r,original_group_id:r.original_group_id||r.group_id,group_id:find(r.original_group_id||r.group_id),selection_revision:"values-judgment-20261213"}));
 const pairs=new Map();
 for(const r of rows){if(!pairs.has(r.case_id))pairs.set(r.case_id,[]);pairs.get(r.case_id).push(r);}
 for(const [id,rs] of pairs)if(rs.length!==2||new Set(rs.map(r=>r.language)).size!==2||new Set(rs.map(r=>r.group_id)).size!==1||new Set(rs.map(r=>r.subtopic)).size!==1)fail("bad pair "+id);
 if(rows.length!==e.output_rows||pairs.size!==e.output_cases||new Set(rows.map(r=>r.id)).size!==rows.length||new Set(rows.map(r=>norm(r.prompt))).size!==rows.length)fail("output count or duplicate");
 const grams=s=>{const a=s.toLowerCase().normalize("NFKC").match(/[\p{L}\p{N}]+/gu)||[];return new Set(a.slice(0,-2).map((_,i)=>a.slice(i,i+3).join(" ")));};
 const near={};for(const l of ["en","uk"]){
  const x=parent.filter(r=>r.language===l).map(r=>[r.case_id,grams(r.prompt)]),y=add.filter(r=>r.language===l).map(r=>[r.case_id,grams(r.prompt)]);let best={similarity:-1};
  for(const [id,a] of y)for(const [qid,b] of x){let n=0;for(const g of a)if(b.has(g))n++;const s=n/(a.size+b.size-n||1);if(s>best.similarity)best={similarity:s,new_case:id,prior_case:qid};}near[l]=best;
 }
 const count=(a,k)=>Object.fromEntries([...new Set(a.map(r=>r[k]))].sort().map(s=>[s,a.filter(r=>r[k]===s).length]));
 return {rows,sources,audit:{parent_rows:parent.length,new_rows:add.length,new_cases:e.new_cases,new_local_groups:e.new_local_groups,output_rows:rows.length,output_cases:pairs.size,output_groups:new Set(rows.map(r=>r.group_id)).size,generated_rows:0,normalized_unique_prompts:rows.length,factual_cases:new Set(rows.filter(r=>r.kind==="factual").map(r=>r.case_id)).size,contrast_groups:p.contrast_groups.length,source_refs_resolved:true,nearest_word_trigram_jaccard:near,new_cases_by_section:count(add.filter(r=>r.language==="en"),"section"),output_cases_by_subtopic:count(rows.filter(r=>r.language==="en"),"subtopic"),admission:"candidate_not_admitted"}};
}
function triples(n){const out=[];for(let a=1;a<n;a++)for(let b=a+1;b<n;b++){const c=n-a-b;if(c>b)out.push([a,b,c]);}return out;}
function verify(p,parent,sources,add){
 const a=extend(p,parent,sources,add),b=extend(p,parent,sources,add);if(JSON.stringify(a)!==JSON.stringify(b))throw Error("nondeterministic");
 const row=(id,l)=>a.rows.find(r=>r.case_id==="vp26j-"+id&&r.language===l), checks={},ck=(k,v)=>checks[k]=Boolean(v);
 const t=triples(9), impossible=triples(5);
 ck("exhaustive_number_constraints",JSON.stringify(t)==="[[1,2,6],[1,3,5],[2,3,4]]"&&impossible.length===0);
 for(const l of ["en","uk"]){
  const x=id=>row(id,l).answer;
  const palindrome=x("creative-palindrome").split(".")[0].trim().split(/\s+/);
  ck("palindrome_"+l,palindrome.length===7&&palindrome.join("")===[...palindrome].reverse().join("")&&palindrome.filter(s=>s==="△").length===2&&palindrome.filter(s=>s==="○").length===2&&palindrome.filter(s=>s==="□").length===3);
  ck("rotation_wraparound_"+l,x("creative-music-variation").includes("· X X · · X · ·")&&x("creative-music-variation").includes("8→2"));
  const grid=x("creative-tiling").split("\n").slice(0,4),rev=s=>[...s].reverse().join("");
  ck("tile_symmetries_"+l,grid.length===4&&grid.every(s=>/^[#.]{4}$/.test(s))&&grid.join("").split("#").length-1===8&&grid.join("\n")===[...grid].reverse().map(rev).join("\n")&&grid.join("\n")!==[...grid].reverse().join("\n")&&grid.join("\n")!==grid.map(rev).join("\n"));
  ck("complete_triples_"+l,t.every(q=>x("creative-constraint-alternative").includes("{"+q.join(",")+"}"))&&x("creative-impossible-constraint").includes("{1,2,3}"));
  ck("survey_bounds_"+l,[75,30,90].every(n=>x("truth-denominator-unknown").includes(n+"%"))&&60/80===.75&&60/200===.3&&180/200===.9);
  ck("sequence_nonuniqueness_"+l,x("creative-conditional-logic").includes("16")&&x("creative-conditional-logic").includes("40")&&[1,2,3,4].every(n=>(n-1)*(n-2)*(n-3)*(n-4)===0)&&2**4+4*3*2*1===40);
  ck("five_term_rule_"+l,x("creative-number-rule").includes("37")&&x("creative-number-rule").includes("50")&&6*6+1===37&&7*7+1===50);
  ck("dialogue_four_lines_"+l,x("creative-dialogue-silence").split("\n").length===4);
  ck("three_line_poem_"+l,x("creative-poem-object").split("\n").length===3);
  ck("paired_improvement_"+l,x("ai-measurement-compare").includes("75%")&&x("ai-measurement-compare").includes("85%")&&x("ai-measurement-compare").includes(l==="en"?"13.33%":"13,33%"));
  ck("price_contrast_"+l,row("corporate-fair-return",l).group_id===row("corporate-false-cost",l).group_id);
  ck("art_agreement_contrast_"+l,row("freedom-art-sponsor",l).group_id===row("freedom-art-commission",l).group_id);
 }
 ck("expected_counts_tie",.75*20===15&&row("priority-risk-aversion","en").answer.includes("expected counts tie"));
 ck("shared_property_amounts",480*100/600===80&&480*200/600===160&&480*300/600===240&&480/3===160&&row("property-ambiguous-share","en").answer.includes("€80, €160 and €240"));
 ck("unsubmitted_reservation",row("ai-capability-handoff","en").answer.includes("No reservation has been made.")&&row("ai-capability-handoff","uk").answer.includes("Бронювання не здійснено."));
 ck("original_text_preserved",parent.every(r=>a.rows.some(q=>q.id===r.id&&q.prompt===r.prompt&&q.answer===r.answer&&JSON.stringify(q.source_refs)===JSON.stringify(r.source_refs))));
 const clone=x=>JSON.parse(JSON.stringify(x)),neg={};
 const tests=[["missing_pair",()=>extend(p,parent,sources,add.slice(2))],["duplicate_prompt",()=>{const x=clone(add);x[0].prompt=parent[0].prompt;return extend(p,parent,sources,x);}],["repeated_language",()=>{const x=clone(add);x[1].language=x[0].language;return extend(p,parent,sources,x);}],["bad_link",()=>{const q=clone(p);q.co_split_links.push(["unknown",add[0].group_id]);return extend(q,parent,sources,add);}],["missing_contrast",()=>{const q=clone(p);q.contrast_groups.push("unknown");return extend(q,parent,sources,add);}],["foreign_topic",()=>{const x=clone(add);x[0].topic="politics";return extend(p,parent,sources,x);}],["unknown_source",()=>{const x=clone(parent);x[0].source_refs=["unknown"];return extend(p,x,sources,add);}],["generated_origin",()=>{const x=clone(add);x[0].origin="generated_condition";return extend(p,parent,sources,x);}],["wrong_parent_size",()=>extend(p,parent.slice(2),sources,add)]];
 for(const [k,f] of tests){try{f();neg[k]="FAIL accepted";}catch(e){neg[k]="PASS rejected: "+e.message;}}
 if(Object.values(checks).some(x=>!x)||Object.values(neg).some(x=>!x.startsWith("PASS")))throw Error("verification failure "+JSON.stringify({checks,neg}));
 return {audit:a.audit,checks,negative:neg,exhaustive_triples_sum_9:t,exhaustive_triples_sum_5:impossible,deterministic:true};
}
if(typeof module!=="undefined")module.exports={extend,verify,parse,jsonl,triples};
if(typeof require!=="undefined"&&require.main===module){
 const fs=require("fs"),path=require("path"),crypto=require("crypto");
 const p=JSON.parse(fs.readFileSync(path.join(__dirname,"judgment-policy.json"),"utf8"));
 const verifyOnly=process.argv[2]==="--verify",parentDir=process.argv[verifyOnly?3:2],out=process.argv[3];
 if(!parentDir||(!verifyOnly&&(!out||fs.existsSync(out))))throw Error("Usage: node extend-judgment.cjs --verify PARENT_DIR | PARENT_DIR NEW_OUTPUT_DIR");
 function read(p,h){const b=fs.readFileSync(p),hash=crypto.createHash("sha1").update(Buffer.from("blob "+b.length+"\0")).update(b).digest("hex");if(hash!==h)throw Error("pin mismatch "+p);return b.toString("utf8");}
 const parent=parse(read(path.join(parentDir,"values.jsonl"),p.parent.values_jsonl_git_blob_sha1)),sources=JSON.parse(read(path.join(parentDir,"sources.json"),p.parent.sources_json_git_blob_sha1));
 const add=p.inputs.flatMap(x=>{const r=parse(read(path.join(__dirname,x.path),x.git_blob_sha1));if(r.length!==x.rows)throw Error("shard size");return r;});
 const evidence=verify(p,parent,sources,add);
 if(!verifyOnly){const a=extend(p,parent,sources,add),data=jsonl(a.rows),src=JSON.stringify(sources,null,2)+"\n",sha=s=>crypto.createHash("sha256").update(s).digest("hex");fs.mkdirSync(out);fs.writeFileSync(path.join(out,"values.jsonl"),data,{flag:"wx"});fs.writeFileSync(path.join(out,"sources.json"),src,{flag:"wx"});fs.writeFileSync(path.join(out,"audit.json"),JSON.stringify({...evidence,values_sha256:sha(data),sources_sha256:sha(src)},null,2)+"\n",{flag:"wx"});}
 console.log(JSON.stringify(evidence,null,2));
}
