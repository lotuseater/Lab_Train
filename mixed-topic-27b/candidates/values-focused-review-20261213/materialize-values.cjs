"use strict";
const norm=s=>s.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();
function selectValues(policy, prior, generated, replacementText, freshText, priorPolicy){
 const fail=m=>{throw Error(m)}, e=policy.expected;
 const old=prior.output.filter(r=>r.topic==="values");
 const g=generated.filter(r=>r.topic==="values");
 const cardMap=new Map(), genCases=new Map();
 for(const r of g){
  if(!cardMap.has(r.group_id))cardMap.set(r.group_id,new Set());
  cardMap.get(r.group_id).add(r.case_id);
  if(!genCases.has(r.case_id))genCases.set(r.case_id,[]);
  genCases.get(r.case_id).push(r);
 }
 if(old.length!==e.prior_values_rows||g.length!==e.generated_values_rows||cardMap.size!==e.generated_values_cards||genCases.size!==e.generated_values_cases)fail("prior or generated cardinality");
 for(const [id,rs] of genCases)if(rs.length!==10||new Set(rs.map(r=>r.language)).size!==2)fail("generated pair shape "+id);
 for(const [id,c] of cardMap)if(c.size!==8)fail("card condition count "+id);
 const parse=s=>s.trimEnd().split("\n").map(JSON.parse);
 const repl=parse(replacementText), fresh=parse(freshText);
 if(repl.length!==e.replacement_rows||fresh.length!==e.new_rows)fail("new row count");
 const covered=new Map();
 for(const r of repl){
  if(!cardMap.has(r.parent_card)||r.group_id!==r.parent_card)fail("unmapped parent "+r.id);
  if(!covered.has(r.parent_card))covered.set(r.parent_card,new Set());
  covered.get(r.parent_card).add(r.case_id);
 }
 if(covered.size!==cardMap.size||[...covered.values()].some(s=>s.size!==1))fail("missing or duplicate parent coverage");
 const ed=new Map();
 for(const p of policy.edits){if(ed.has(p.case_id)||!p.reason)fail("duplicate or reasonless edit");ed.set(p.case_id,p);}
 const facts=new Map(policy.factual_reviews.map(r=>[r.case_id,r]));
 if(facts.size!==policy.factual_reviews.length||facts.size!==e.factual_cases)fail("factual review cardinality");
 const oldCases=new Map();
 for(const r of old){if(!oldCases.has(r.case_id))oldCases.set(r.case_id,[]);oldCases.get(r.case_id).push(r);}
 if(oldCases.size!==e.prior_values_cases)fail("prior case count");
 for(const id of ed.keys())if(!oldCases.has(id))fail("unknown correction "+id);
 for(const [id,rows] of oldCases){if(rows.length!==2||new Set(rows.map(r=>r.language)).size!==2)fail("old pair "+id);if((rows[0].kind==="factual")!==facts.has(id))fail("missing or stray factual review "+id);}
 // Preserve the existing cross-topic grouping. Join additional known related original groups.
 const parents=new Map();
 function find(s){if(!parents.has(s))parents.set(s,s);if(parents.get(s)!==s)parents.set(s,find(parents.get(s)));return parents.get(s);}
 function join(a,b){a=find(a);b=find(b);if(a!==b)parents.set(a<b?b:a,a<b?a:b);}
 const nodes=new Set();
 for(const r of prior.output){nodes.add(r.group_id);nodes.add(r.original_group_id);join(r.group_id,r.original_group_id);}
 for(const r of [...repl,...fresh]){nodes.add(r.group_id);find(r.group_id);}
 for(const list of policy.co_split_links){
  if(!Array.isArray(list)||list.length<2)fail("invalid split link");
  for(const id of list)if(!nodes.has(id))fail("unknown link node "+id);
  for(const id of list.slice(1))join(list[0],id);
 }
 const priorEdited=new Set([...priorPolicy.replacements.map(x=>x.case_id),...(priorPolicy.new_case_self_review||[]).map(x=>x.case_id)]);
 const out=[];
 for(const r0 of old){
  const r={...r0}, p=ed.get(r.case_id);
  if(p){
   const patch=p[r.language]||{};
   for(const [key,val] of Object.entries(patch)){if(!["prompt","answer"].includes(key)||typeof val!=="string"||!val.trim())fail("bad edit "+r.id);r[key]=val;}
  }
  out.push({...r,group_id:find(r.original_group_id),selection_revision:"values-focused-review-20261213"});
 }
 for(const r of [...repl,...fresh])out.push({...r,original_group_id:r.group_id,group_id:find(r.group_id),selection_revision:"values-focused-review-20261213"});
 const pairs=new Map();
 for(const r of out){
  if(r.topic!=="values"||!["en","uk"].includes(r.language)||!r.prompt||!r.answer||r.origin==="generated_condition"||r.admission!=="candidate_not_admitted")fail("invalid output "+r.id);
  if(r.kind==="factual"&&!r.source_refs.length)fail("unsourced fact");
  for(const id of r.source_refs)if(!prior.sources[id])fail("unresolved source "+id);
  if(!pairs.has(r.case_id))pairs.set(r.case_id,[]);pairs.get(r.case_id).push(r);
 }
 for(const [id,rs] of pairs)if(rs.length!==2||new Set(rs.map(r=>r.language)).size!==2||new Set(rs.map(r=>r.group_id)).size!==1)fail("bilingual pair mismatch "+id);
 if(out.length!==e.output_rows||pairs.size!==e.output_cases||new Set(out.map(r=>r.id)).size!==out.length||new Set(out.map(r=>norm(r.prompt))).size!==out.length)fail("output count or duplicate");
 const priorPrompts=new Set([...prior.output,...generated].map(r=>norm(r.prompt)));
 const overlap=[...repl,...fresh].filter(r=>priorPrompts.has(norm(r.prompt)));
 if(overlap.length)fail("new exact prompt overlap");
 const ledger=[];
 for(const [id,rs] of oldCases){
  const change=ed.get(id), fact=facts.get(id);
  ledger.push({case_id:id,origin:rs[0].origin,subtopic:rs[0].subtopic,disposition:change?"edited":priorEdited.has(id)?"retained_with_previous_correction":"retained_candidate",reason:change?.reason|| (fact?"source-supported factual example": "Standalone case retained after this assistant review; independent semantic/linguistic review pending"),factual_review:fact||null,rows:2});
 }
 for(const [id,rs] of genCases){
  const r=rs[0];
  ledger.push({case_id:id,origin:"generated_condition",subtopic:r.subtopic,disposition:"retired_template",reason:"Condition-only lookup shortcut; generic condition/answer composition replaced at the parent-context level; individual row not necessarily incorrect.",parent_card:r.group_id,replacement_case_id:[...covered.get(r.group_id)][0],rows:rs.length});
 }
 for(const [id,rs] of pairs)if(!oldCases.has(id))ledger.push({case_id:id,origin:"independently_authored",subtopic:rs[0].subtopic,disposition:rs[0].parent_card?"new_context_replacement":"new_distinct_case",parent_card:rs[0].parent_card||null,rows:2});
 const count=(xs,key)=>Object.fromEntries([...new Set(xs.map(r=>r[key]))].sort().map(k=>[k,xs.filter(r=>r[key]===k).length]));
 const selectedSources={};for(const r of out)for(const id of r.source_refs)selectedSources[id]=prior.sources[id];
 const audit={prior_values_rows:old.length,prior_values_cases:oldCases.size,generated_values_rows:g.length,generated_values_cases:genCases.size,generated_values_cards:cardMap.size,replacement_rows:repl.length,fresh_rows:fresh.length,output_rows:out.length,output_cases:pairs.size,output_groups:new Set(out.map(r=>r.group_id)).size,edited_prior_cases:ed.size,prior_factual_cases_checked:facts.size,generated_rows_selected:0,new_exact_overlap:0,normalized_unique_prompts:new Set(out.map(r=>norm(r.prompt))).size,prior_review_dispositions:count(ledger.filter(r=>oldCases.has(r.case_id)),"disposition"),ledger_entries:ledger.length,ledger_dispositions:count(ledger,"disposition"),output_cases_by_subtopic:count(out.filter(r=>r.language==="en"),"subtopic"),admission:"candidate_not_admitted"};
 return {output:out,sources:selectedSources,ledger,audit};
}
if(typeof module!=="undefined")module.exports={selectValues};
if(typeof require!=="undefined"&&require.main===module){
 const fs=require("fs"),path=require("path"),crypto=require("crypto");
 const policy=JSON.parse(fs.readFileSync(path.join(__dirname,"review-policy.json"),"utf8"));
 const repoRoot=path.resolve(__dirname,"../../..");
 const read=(relative,blob,sha256,bytes)=>{
  const b=fs.readFileSync(path.join(repoRoot,relative));
  const git=crypto.createHash("sha1").update(Buffer.from("blob "+b.length+"\0")).update(b).digest("hex");
  if(git!==blob||(sha256&&crypto.createHash("sha256").update(b).digest("hex")!==sha256)||(bytes!==undefined&&b.length!==bytes))throw Error("pin mismatch "+relative);
  return b.toString("utf8");
 };
 const files={};for(const p of policy.pins)files[p.path]=read(p.path,p.blob);
 const base="mixed-topic-27b/candidates/";
 const pRoot=base+"values-practical-review-20261213/", vRoot=base+"values-politics-bilingual-20261213-v3/", fRoot=base+"values-focused-review-20261213/";
 const p=JSON.parse(files[pRoot+"selection-policy.json"]);
 const src={};for(const x of p.inputs)src[x.path]=read(base+x.path,x.blob,x.sha256,x.bytes);
 const prior=require(path.join(repoRoot,pRoot,"materialize.cjs")).select(p,src);
 const g=require(path.join(repoRoot,vRoot,"generate.cjs")).build(JSON.parse(files[vRoot+"cards.json"]),JSON.parse(files[vRoot+"mechanisms.json"])).all;
 const result=selectValues(policy,prior,g,files[fRoot+"train/context-replacements.jsonl"],files[fRoot+"train/new-values.jsonl"],p);
 if(process.argv[2]==="--verify"){
  const {verifyValues}=require("./verify-values.cjs");
  console.log(JSON.stringify(verifyValues(selectValues,policy,prior,g,files[fRoot+"train/context-replacements.jsonl"],files[fRoot+"train/new-values.jsonl"],p),null,2));
  process.exit(0);
 }
 const out=process.argv[2];if(!out||fs.existsSync(out))throw Error("Usage: node materialize-values.cjs --verify | NEW_OUTPUT_DIRECTORY");
 fs.mkdirSync(out);
 const jsonl=xs=>xs.map(r=>JSON.stringify(r)).join("\n")+"\n";
 const data=jsonl(result.output),ledger=jsonl(result.ledger),sources=JSON.stringify(result.sources,null,2)+"\n";
 const hash=s=>crypto.createHash("sha256").update(s).digest("hex");
 fs.writeFileSync(path.join(out,"values.jsonl"),data,{flag:"wx"});
 fs.writeFileSync(path.join(out,"review-ledger.jsonl"),ledger,{flag:"wx"});
 fs.writeFileSync(path.join(out,"sources.json"),sources,{flag:"wx"});
 fs.writeFileSync(path.join(out,"audit.json"),JSON.stringify({...result.audit,values_sha256:hash(data),ledger_sha256:hash(ledger),sources_sha256:hash(sources)},null,2)+"\n",{flag:"wx"});
 console.log(JSON.stringify(result.audit,null,2));
}
