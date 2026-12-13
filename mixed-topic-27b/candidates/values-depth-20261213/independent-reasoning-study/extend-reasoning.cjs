"use strict";
const norm=s=>s.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();
const parse=s=>s.trimEnd().split("\n").map(JSON.parse);
const jsonl=rs=>rs.map(r=>JSON.stringify(r)).join("\n")+"\n";
function extend(p,parent,sources,add){
 const fail=m=>{throw Error(m)},e=p.expected;
 if(parent.length!==p.parent.rows||new Set(parent.map(r=>r.case_id)).size!==p.parent.cases)fail("parent cardinality");
 if(add.length!==e.new_rows||new Set(add.map(r=>r.case_id)).size!==e.new_cases||new Set(add.map(r=>r.group_id)).size!==e.new_local_groups)fail("addition cardinality");
 const all=[...parent,...add],oldCases=new Set(parent.map(r=>r.case_id)),oldGroups=new Set(parent.flatMap(r=>[r.group_id,r.original_group_id]));
 for(const r of all){
  if(r.topic!=="values"||!["en","uk"].includes(r.language)||typeof r.prompt!=="string"||!r.prompt.trim()||typeof r.answer!=="string"||!r.answer.trim()||!r.id||!r.case_id||!r.group_id||r.admission!=="candidate_not_admitted"||r.origin==="generated_condition"||!Array.isArray(r.source_refs))fail("invalid row "+r.id);
  if(r.kind==="factual"&&!r.source_refs.length)fail("unsourced fact "+r.id);
  for(const s of r.source_refs)if(!sources[s])fail("unresolved source "+s);
 }
 for(const r of add)if(r.schema!=="lab.values-independent-reasoning.v1"||r.kind!=="scenario"||r.origin!=="independently_authored"||r.paraphrase_id!==1||r.source_refs.length||oldCases.has(r.case_id)||oldGroups.has(r.group_id)||r.original_group_id)fail("invalid addition "+r.id);
 const uf=new Map(),nodes=new Set();
 function find(s){if(!uf.has(s))uf.set(s,s);if(uf.get(s)!==s)uf.set(s,find(uf.get(s)));return uf.get(s);}
 function join(a,b){a=find(a);b=find(b);if(a!==b)uf.set(a<b?b:a,a<b?a:b);}
 for(const r of parent){if(!r.original_group_id)fail("missing parent lineage");nodes.add(r.group_id);nodes.add(r.original_group_id);join(r.group_id,r.original_group_id);}
 for(const r of add){nodes.add(r.group_id);find(r.group_id);}
 for(const l of p.co_split_links){if(!Array.isArray(l)||l.length<2||l.some(s=>!nodes.has(s)))fail("bad link "+JSON.stringify(l));for(const s of l.slice(1))join(l[0],s);}
 for(const g of p.contrast_groups)if(new Set(add.filter(r=>r.group_id===g).map(r=>r.case_id)).size!==2)fail("bad contrast "+g);
 const rows=all.map(r=>({...r,original_group_id:r.original_group_id||r.group_id,group_id:find(r.original_group_id||r.group_id),selection_revision:"values-independent-reasoning-20261213"}));
 const pairs=new Map();for(const r of rows){if(!pairs.has(r.case_id))pairs.set(r.case_id,[]);pairs.get(r.case_id).push(r);}
 for(const [id,rs] of pairs)if(rs.length!==2||new Set(rs.map(r=>r.language)).size!==2||new Set(rs.map(r=>r.group_id)).size!==1||new Set(rs.map(r=>r.subtopic)).size!==1)fail("bad pair "+id);
 if(rows.length!==e.output_rows||pairs.size!==e.output_cases||new Set(rows.map(r=>r.id)).size!==rows.length||new Set(rows.map(r=>norm(r.prompt))).size!==rows.length)fail("output count or duplicate");
 const grams=s=>{const a=s.toLowerCase().normalize("NFKC").match(/[\p{L}\p{N}]+/gu)||[];return new Set(a.slice(0,-2).map((_,i)=>a.slice(i,i+3).join(" ")));};
 const near={};for(const l of ["en","uk"]){const x=parent.filter(r=>r.language===l).map(r=>[r.case_id,grams(r.prompt)]),y=add.filter(r=>r.language===l).map(r=>[r.case_id,grams(r.prompt)]);let best={similarity:-1};for(const [id,a] of y)for(const [qid,b] of x){let n=0;for(const g of a)if(b.has(g))n++;const s=n/(a.size+b.size-n||1);if(s>best.similarity)best={similarity:s,new_case:id,prior_case:qid};}near[l]=best;}
 const count=(a,k)=>Object.fromEntries([...new Set(a.map(r=>r[k]))].sort().map(s=>[s,a.filter(r=>r[k]===s).length]));
 return {rows,sources,audit:{parent_rows:parent.length,new_rows:add.length,new_cases:e.new_cases,new_local_groups:e.new_local_groups,output_rows:rows.length,output_cases:pairs.size,output_groups:new Set(rows.map(r=>r.group_id)).size,generated_rows:0,normalized_unique_prompts:rows.length,factual_cases:new Set(rows.filter(r=>r.kind==="factual").map(r=>r.case_id)).size,contrast_groups:p.contrast_groups.length,source_refs_resolved:true,nearest_word_trigram_jaccard:near,new_cases_by_section:count(add.filter(r=>r.language==="en"),"section"),output_cases_by_subtopic:count(rows.filter(r=>r.language==="en"),"subtopic"),admission:"candidate_not_admitted"}};
}
function gridCount(){let best=0,valid=0;for(let m=0;m<512;m++){let ok=true,n=0;for(let i=0;i<9;i++)if(m&(1<<i)){n++;if(i%3!==2&&(m&(1<<(i+1))))ok=false;if(i<6&&(m&(1<<(i+3))))ok=false;}if(ok){valid++;best=Math.max(best,n);}}return {valid,best};}
function route(s){const a=[...s.matchAll(/\(([1-4]),([1-4])\)/g)].map(m=>[+m[1],+m[2]]);return a.length===9&&a[0].join(",")==="1,1"&&a[8].join(",")==="1,1"&&new Set(a.slice(0,8).map(x=>x.join(","))).size===8&&a.slice(1).every((x,i)=>Math.abs(x[0]-a[i][0])+Math.abs(x[1]-a[i][1])===1);}
function verify(p,parent,sources,add){
 const a=extend(p,parent,sources,add),b=extend(p,parent,sources,add);if(JSON.stringify(a)!==JSON.stringify(b))throw Error("nondeterministic");
 const row=(id,l="en")=>a.rows.find(r=>r.case_id==="vp26q-"+id&&r.language===l),checks={},ck=(k,v)=>checks[k]=Boolean(v);
 const grid=gridCount();ck("exhaustive_independent_grid",grid.best===5);
 for(const l of ["en","uk"]){
  const x=id=>row(id,l).answer;
  ck("closed_walk_"+l,route(x("creative-constraint-route")));
  const s=x("creative-shape-constraints").split("\n").slice(0,3);ck("five_cell_pattern_"+l,s.length===3&&s.every(r=>/^[#.]{3}$/.test(r)&&r.includes("#"))&&[0,1,2].every(i=>s.some(r=>r[i]==="#"))&&s.join("").split("#").length-1===5&&s.every((r,i)=>[0,1,2].every(j=>r[j]!=="#"||(r[j+1]!=="#"&&s[i+1]?.[j]!=="#"))));
  ck("exact_arithmetic_expression_"+l,x("creative-math-invention")==="5×(4+2)−3"&&5*(4+2)-3===27&&[...x("creative-math-invention").matchAll(/\d/g)].map(m=>+m[0]).sort((a,b)=>a-b).join(",")==="2,3,4,5");
  ck("five_words_"+l,x("creative-constraint-language").trim().split(/\s+/).length===5);
  ck("four_initials_"+l,x("creative-letter-constraint").split(/\s+/).map(w=>w[0].toUpperCase()).join("")===(l==="en"?"SUNS":"РАНО"));
  ck("exact_json_"+l,x("ai-conflicting-format")==='{"result":23}'&&JSON.parse(x("ai-conflicting-format")).result===14+9);
  ck("exact_three_labels_"+l,x("ai-exact-format").split(",").length===3);
  ck("two_line_translation_"+l,x("ai-dont-overcorrect").split("\n").length===2&&x("ai-dont-overcorrect").includes("The moon filed a complaint against Thursday.")&&x("ai-dont-overcorrect").includes("Місяць подав скаргу на четвер."));
  ck("two_line_poem_"+l,x("creative-composition").split("\n").length===2&&!(l==="en"?/streetlamp|puddle/i:/ліхтар|калюж/iu).test(x("creative-composition")));
  ck("three_line_poem_"+l,x("creative-poetry-novelty").split("\n").length===3&&!(l==="en"?/sewing|clothes|fabric/i:/шитт|одяг|тканин/iu).test(x("creative-poetry-novelty")));
  ck("simpson_reversal_"+l,9/10>80/100&&40/100>3/10&&49/110<83/110&&x("truth-simpson").includes("49/110")&&x("truth-simpson").includes("83/110"));
  ck("decision_cost_"+l,15+10*5===65&&40*5===200&&200-65===135&&[65,200,135].every(n=>x("truth-probability-distinction").includes(String(n))));
  ck("rectangles_"+l,x("creative-geometry-area").includes("4×6")&&x("creative-geometry-area").includes("3×8")&&4*6===3*8&&2*(4+6)===20&&2*(3+8)===22);
 }
 ck("perimeter_minimum",JSON.stringify([1,2,3].map(n=>2*(n+12/n)))==="[26,16,14]"&&row("creative-optimization").answer.includes("3×4"));
 ck("budget_reserve",300-100-150===50&&300-80-100===120&&row("budget-reserve").answer.includes("€50")&&row("budget-reserve-different").answer.includes("€120"));
 ck("distinct_interval_outcomes",row("truth-interval-overlap").answer.startsWith("No.")&&row("truth-interval-disjoint").answer.startsWith("Yes,")&&25-24===1&&35-20===15);
 ck("technical_and_human_remedy",18-12===6&&12-9===3&&9/18===.5&&row("accountability-repair-verify").answer.includes("18/18"));
 ck("conditional_runtime",300*2===600&&row("ai-probability-no-certainty").answer.includes("conditional extrapolation"));
 ck("preserve_parent",parent.every(r=>a.rows.some(q=>q.id===r.id&&q.prompt===r.prompt&&q.answer===r.answer&&JSON.stringify(q.source_refs)===JSON.stringify(r.source_refs))));
 ck("contrast_groups_preserved",p.contrast_groups.every(g=>new Set(a.rows.filter(r=>r.original_group_id===g).map(r=>r.group_id)).size===1));
 const clone=x=>JSON.parse(JSON.stringify(x)),neg={};
 const tests=[["missing_pair",()=>extend(p,parent,sources,add.slice(2))],["duplicate_prompt",()=>{const x=clone(add);x[0].prompt=parent[0].prompt;return extend(p,parent,sources,x);}],["repeated_language",()=>{const x=clone(add);x[1].language=x[0].language;return extend(p,parent,sources,x);}],["bad_link",()=>{const q=clone(p);q.co_split_links.push(["unknown",add[0].group_id]);return extend(q,parent,sources,add);}],["missing_contrast",()=>{const q=clone(p);q.contrast_groups.push("unknown");return extend(q,parent,sources,add);}],["foreign_topic",()=>{const x=clone(add);x[0].topic="politics";return extend(p,parent,sources,x);}],["unknown_source",()=>{const x=clone(parent);x[0].source_refs=["unknown"];return extend(p,x,sources,add);}],["generated_origin",()=>{const x=clone(add);x[0].origin="generated_condition";return extend(p,parent,sources,x);}],["wrong_parent_size",()=>extend(p,parent.slice(2),sources,add)]];
 for(const [k,f] of tests){try{f();neg[k]="FAIL accepted";}catch(e){neg[k]="PASS rejected: "+e.message;}}
 if(Object.values(checks).some(x=>!x)||Object.values(neg).some(x=>!x.startsWith("PASS")))throw Error("verification failure "+JSON.stringify({checks,neg}));
 return {audit:a.audit,checks,negative:neg,independent_grid_enumeration:grid,deterministic:true};
}
if(typeof module!=="undefined")module.exports={extend,verify,parse,jsonl,gridCount,route};
if(typeof require!=="undefined"&&require.main===module){
 const fs=require("fs"),path=require("path"),crypto=require("crypto"),p=JSON.parse(fs.readFileSync(path.join(__dirname,"reasoning-policy.json"),"utf8"));
 const verifyOnly=process.argv[2]==="--verify",parentDir=process.argv[verifyOnly?3:2],out=process.argv[3];
 if(!parentDir||(!verifyOnly&&(!out||fs.existsSync(out))))throw Error("Usage: node extend-reasoning.cjs --verify PARENT_DIR | PARENT_DIR NEW_OUTPUT_DIR");
 function read(p,h){const b=fs.readFileSync(p),hash=crypto.createHash("sha1").update(Buffer.from("blob "+b.length+"\0")).update(b).digest("hex");if(hash!==h)throw Error("pin mismatch "+p);return b.toString("utf8");}
 const parent=parse(read(path.join(parentDir,"values.jsonl"),p.parent.values_jsonl_git_blob_sha1)),sources=JSON.parse(read(path.join(parentDir,"sources.json"),p.parent.sources_json_git_blob_sha1));
 const add=p.inputs.flatMap(x=>{const r=parse(read(path.join(__dirname,x.path),x.git_blob_sha1));if(r.length!==x.rows)throw Error("shard size");return r;});
 const evidence=verify(p,parent,sources,add);
 if(!verifyOnly){const a=extend(p,parent,sources,add),data=jsonl(a.rows),src=JSON.stringify(sources,null,2)+"\n",sha=s=>crypto.createHash("sha256").update(s).digest("hex");fs.mkdirSync(out);fs.writeFileSync(path.join(out,"values.jsonl"),data,{flag:"wx"});fs.writeFileSync(path.join(out,"sources.json"),src,{flag:"wx"});fs.writeFileSync(path.join(out,"audit.json"),JSON.stringify({...evidence,values_sha256:sha(data),sources_sha256:sha(src)},null,2)+"\n",{flag:"wx"});}
 console.log(JSON.stringify(evidence,null,2));
}
