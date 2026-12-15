"use strict";
// Reusable, fail-closed authored-only Values extension. No network or shell.
const norm=s=>s.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();
const parse=s=>s.trimEnd().split("\n").map(JSON.parse);
const jsonl=rs=>rs.map(r=>JSON.stringify(r)).join("\n")+"\n";
const assert=(condition,message)=>{if(!condition)throw Error(message);};
const count=(a,k)=>Object.fromEntries([...new Set(a.map(r=>r[k]))].sort().map(s=>[s,a.filter(r=>r[k]===s).length]));
// The runner pins the unedited parent and this policy. Apply editorial changes
// to copies only, with exact old-text preconditions. Never patch metadata.
function reviewParent(parent,edits=[]){
 assert(Array.isArray(edits),"bad text review ledger");
 if(!edits.length)return parent;
 const rows=parent.map(r=>({...r})),index=new Map(rows.map(r=>[r.id,r])),seen=new Set();
 for(const e of edits){
  const r=index.get(e.id),key=e.id+"/"+e.field;
  assert(r&&!seen.has(key)&&["prompt","answer"].includes(e.field),"unknown, forbidden or repeated edit "+key);
  assert(typeof e.reason==="string"&&e.reason.trim()&&r[e.field]===e.before&&
    typeof e.after==="string"&&e.after.trim()&&e.after!==e.before,"stale or invalid edit "+key);
  seen.add(key);
  r[e.field]=e.after;
 }
 return rows;
}
// Sources support the premises of a judgment. The policy recommendation
// remains separate from any claim about what a source requires.
function withSources(parent,policy){
 const sources={...parent};
 for(const [key,s] of Object.entries(policy.supplemental_sources??{})){
  assert(/^[a-z0-9-]+:[a-z0-9-]+$/.test(key)&&!Object.hasOwn(parent,key),"invalid or existing source "+key);
  assert(s&&typeof s.title==="string"&&s.title.trim()&&typeof s.scope==="string"&&s.scope.trim()&&
    typeof s.url==="string"&&new URL(s.url).protocol==="https:","invalid source "+key);
  assert(policy.normative_reviews?.some(v=>v.refs.includes(key)),"unused supplemental source "+key);
  sources[key]=s;
 }
 return sources;
}
function extend(p,parent,sources,add){
 const e=p.expected;
 assert(p.schema==="lab.values-authored-extension-policy.v1"&&p.status==="candidate_not_admitted"&&typeof p.row_schema==="string"&&typeof p.id_prefix==="string"&&typeof p.source_family==="string"&&typeof p.selection_revision==="string","policy contract");
 assert(Array.isArray(parent)&&parent.length===p.parent.rows&&new Set(parent.map(r=>r.case_id)).size===p.parent.cases,"parent cardinality");
 assert(Array.isArray(add)&&add.length===e.new_rows&&new Set(add.map(r=>r.case_id)).size===e.new_cases&&new Set(add.map(r=>r.group_id)).size===e.new_local_groups,"addition cardinality");
 assert(e.output_rows===p.parent.rows+e.new_rows&&e.output_cases===p.parent.cases+e.new_cases,"policy count arithmetic");
 const all=[...reviewParent(parent,p.text_edits),...add],oldCases=new Set(parent.map(r=>r.case_id)),oldGroups=new Set(parent.flatMap(r=>[r.group_id,r.original_group_id]));
 for(const r of all){
  assert(r.topic==="values"&&["en","uk"].includes(r.language)&&typeof r.prompt==="string"&&r.prompt.trim()&&typeof r.answer==="string"&&r.answer.trim()&&typeof r.id==="string"&&r.id&&typeof r.case_id==="string"&&r.case_id&&typeof r.group_id==="string"&&r.group_id&&r.admission==="candidate_not_admitted"&&r.origin!=="generated_condition"&&Array.isArray(r.source_refs),"invalid row "+r.id);
  if(r.kind==="factual")assert(r.source_refs.length>0,"unsourced factual row "+r.id);
  for(const s of r.source_refs)assert(Object.prototype.hasOwnProperty.call(sources,s),"unresolved source "+s);
 }
 // Scenario-only by default. Factual additions must name a reviewed passage
 // from the pinned parent source catalog, identically in both languages.
 const reviews=p.factual_reviews===undefined?[]:p.factual_reviews;
 assert(Array.isArray(reviews),"bad factual review registry");
 const reviewed=new Map(),addedIds=new Set(add.map(r=>r.case_id));
 for(const item of reviews){
  assert(item&&addedIds.has(item.case_id)&&!reviewed.has(item.case_id),"unknown or repeated factual review");
  assert(typeof item.source==="string"&&Object.hasOwn(sources,item.source)&&
   typeof item.locator==="string"&&item.locator.trim(),"missing factual source or locator");
  reviewed.set(item.case_id,{kind:"factual",refs:[item.source]});
 }
 const normative=p.normative_reviews===undefined?[]:p.normative_reviews;
 assert(Array.isArray(normative),"bad normative review registry");
 for(const item of normative){
  assert(item&&addedIds.has(item.case_id)&&!reviewed.has(item.case_id),"unknown or repeated normative review");
  assert(Array.isArray(item.refs)&&item.refs.length>0&&new Set(item.refs).size===item.refs.length&&
   item.refs.every(k=>typeof k==="string"&&Object.hasOwn(sources,k))&&
   typeof item.locator==="string"&&item.locator.trim(),"missing normative source or locator");
  reviewed.set(item.case_id,{kind:"normative",refs:item.refs});
 }
 for(const r of add){
  const spec=reviewed.get(r.case_id);
  const supported=spec
   ? r.kind===spec.kind&&JSON.stringify(r.source_refs)===JSON.stringify(spec.refs)
   : r.kind==="scenario"&&!r.source_refs.length;
  assert(supported,"mismatched factual review "+r.id);
  assert(r.schema===p.row_schema&&r.source_family===p.source_family&&r.origin==="independently_authored"&&r.variant==="primary"&&r.paraphrase_id===1&&r.split==="train_candidate"&&!r.original_group_id&&!oldCases.has(r.case_id)&&!oldGroups.has(r.group_id)&&r.case_id.startsWith(p.id_prefix)&&r.group_id.startsWith(p.id_prefix)&&r.id===r.case_id+"-"+r.language,"invalid addition "+r.id);
 }
 const uf=new Map(),nodes=new Set();
 function find(s){if(!uf.has(s))uf.set(s,s);if(uf.get(s)!==s)uf.set(s,find(uf.get(s)));return uf.get(s);}
 function join(a,b){a=find(a);b=find(b);if(a!==b)uf.set(a<b?b:a,a<b?a:b);}
 for(const r of parent){assert(typeof r.original_group_id==="string"&&r.original_group_id,"missing parent lineage");nodes.add(r.group_id);nodes.add(r.original_group_id);join(r.group_id,r.original_group_id);}
 for(const r of add){nodes.add(r.group_id);find(r.group_id);}
 for(const l of p.co_split_links){assert(Array.isArray(l)&&l.length>=2&&l.every(s=>nodes.has(s)),"bad link "+JSON.stringify(l));for(const s of l.slice(1))join(l[0],s);}
 assert(new Set(p.contrast_groups).size===p.contrast_groups.length,"duplicate contrast group");
 for(const g of p.contrast_groups)assert(new Set(add.filter(r=>r.group_id===g).map(r=>r.case_id)).size>=2,"bad contrast "+g);
 const rows=all.map(r=>({...r,original_group_id:r.original_group_id||r.group_id,group_id:find(r.original_group_id||r.group_id),selection_revision:p.selection_revision}));
 const pairs=new Map();
 for(const r of rows){if(!pairs.has(r.case_id))pairs.set(r.case_id,[]);pairs.get(r.case_id).push(r);}
 for(const [id,rs] of pairs)assert(rs.length===2&&new Set(rs.map(r=>r.language)).size===2&&new Set(rs.map(r=>r.group_id)).size===1&&new Set(rs.map(r=>r.subtopic)).size===1,"bad pair "+id);
 for(const g of p.contrast_groups)assert(new Set(rows.filter(r=>r.original_group_id===g).map(r=>r.group_id)).size===1,"contrast group split "+g);
 assert(rows.length===e.output_rows&&pairs.size===e.output_cases&&new Set(rows.map(r=>r.id)).size===rows.length&&new Set(rows.map(r=>norm(r.prompt))).size===rows.length,"output count or duplicate");
 // Lexical comparison only. It is not a semantic uniqueness certificate.
 const grams=s=>{const a=s.toLowerCase().normalize("NFKC").match(/[\p{L}\p{N}]+/gu)||[];return new Set(a.slice(0,-2).map((_,i)=>a.slice(i,i+3).join(" ")));};
 const near={};for(const l of ["en","uk"]){const x=parent.filter(r=>r.language===l).map(r=>[r.case_id,grams(r.prompt)]),y=add.filter(r=>r.language===l).map(r=>[r.case_id,grams(r.prompt)]);let best={similarity:-1};for(const [id,a] of y)for(const [qid,b] of x){let n=0;for(const g of a)if(b.has(g))n++;const s=n/(a.size+b.size-n||1);if(s>best.similarity)best={similarity:s,new_case:id,prior_case:qid};}near[l]=best;}
 return {rows,sources,audit:{parent_rows:parent.length,new_rows:add.length,new_cases:e.new_cases,new_local_groups:e.new_local_groups,output_rows:rows.length,output_cases:pairs.size,output_groups:new Set(rows.map(r=>r.group_id)).size,generated_rows:0,normalized_unique_prompts:rows.length,factual_cases:new Set(rows.filter(r=>r.kind==="factual").map(r=>r.case_id)).size,contrast_groups:p.contrast_groups.length,source_refs_resolved:true,nearest_word_trigram_jaccard:near,new_cases_by_section:count(add.filter(r=>r.language==="en"),"section"),output_cases_by_subtopic:count(rows.filter(r=>r.language==="en"),"subtopic"),admission:"candidate_not_admitted"}};
}
function verify(p,parent,sources,add,checkStage){
 const a=extend(p,parent,sources,add),b=extend(p,parent,sources,add);
 assert(JSON.stringify(a)===JSON.stringify(b),"nondeterministic output");
 const changes=new Map((p.text_edits||[]).map(e=>[e.id+"/"+e.field,e.after]));
 const same=parent.every((r,i)=>a.rows[i].id===r.id&&["prompt","answer"].every(k=>
  a.rows[i][k]===(changes.get(r.id+"/"+k)??r[k]))&&JSON.stringify(a.rows[i].source_refs)===JSON.stringify(r.source_refs));
 assert(same,"unregistered parent edit");
 const preservation=changes.size?"preserve_parent_except_registered_edits":"preserve_parent_text";
 const stage=checkStage(a.rows,p),checks={deterministic_replay:true,[preservation]:same,contrast_closure:true,...stage};
 if(changes.size)a.audit.reviewed_text_changes=changes.size;
 assert(Object.keys(stage).length>0&&Object.values(checks).every(v=>v===true),"stage verification failed: "+JSON.stringify(checks));
 const clone=x=>JSON.parse(JSON.stringify(x)),negative={};
 const tests=[
 ["missing_pair",()=>extend(p,parent,sources,add.slice(2))],
 ["duplicate_prompt",()=>{const x=clone(add);x[0].prompt=parent[0].prompt;return extend(p,parent,sources,x);}],
 ["repeated_language",()=>{const x=clone(add);x[1].language=x[0].language;return extend(p,parent,sources,x);}],
 ["bad_link",()=>{const q=clone(p);q.co_split_links.push(["unknown",add[0].group_id]);return extend(q,parent,sources,add);}],
 ["missing_contrast",()=>{const q=clone(p);q.contrast_groups.push("unknown");return extend(q,parent,sources,add);}],
 ["foreign_topic",()=>{const x=clone(add);x[0].topic="politics";return extend(p,parent,sources,x);}],
 ["unknown_source",()=>{const x=clone(parent);x[0].source_refs=["unknown"];return extend(p,x,sources,add);}],
 ["generated_origin",()=>{const x=clone(add);x[0].origin="generated_condition";return extend(p,parent,sources,x);}],
 ["wrong_parent_size",()=>extend(p,parent.slice(2),sources,add)],
 ["id_mismatch",()=>{const x=clone(add);x[0].id=x[0].case_id+"-other";return extend(p,parent,sources,x);}],
 ["wrong_row_schema",()=>{const x=clone(add);x[0].schema="other";return extend(p,parent,sources,x);}],
 ["wrong_source_family",()=>{const x=clone(add);x[0].source_family="other";return extend(p,parent,sources,x);}],
 ["parent_group_alias",()=>{const x=clone(add);x[0].original_group_id=parent[0].group_id;return extend(p,parent,sources,x);}],
 ["bad_policy_counts",()=>{const q=clone(p);q.expected.output_rows++;return extend(q,parent,sources,add);}]
 ];
 if(changes.size){
  const changed=(key,mutate)=>tests.push([key,()=>{
   const q=clone(p);mutate(q.text_edits);return extend(q,parent,sources,add);
  }]);
  changed("stale_text",edits=>{edits[0].before+="!";});
  changed("metadata_edit",edits=>{edits[0].field="source_refs";});
  changed("duplicate_edit",edits=>{edits.push(edits[0]);});
  changed("blank_target",edits=>{edits[0].after=" ";});
  changed("missing_parent_id",edits=>{edits[0].id=add[0].id;});
 }
 if(p.factual_reviews?.length){
  const edit=(key,mutate)=>tests.push([key,()=>{
   const q=clone(p),x=clone(add),id=q.factual_reviews[0].case_id;
   mutate(q.factual_reviews,x.find(r=>r.case_id===id&&r.language==="uk"));
   return extend(q,parent,sources,x);
  }]);
  edit("missing_review",list=>list.shift());
  edit("duplicate_review",list=>list.push(list[0]));
  edit("empty_locator",list=>{list[0].locator=" ";});
  edit("irrelevant_review",list=>{list[0].case_id=parent[0].case_id;});
  edit("unsourced_translation",(_,row)=>{row.source_refs=[];});
  edit("downgraded_translation",(_,row)=>{row.kind="scenario";row.source_refs=[];});
  edit("different_source",(_,row)=>{row.source_refs=[Object.keys(sources).find(s=>s!==row.source_refs[0])];});
 }
 if(p.normative_reviews?.length){
  const change=(key,mutate)=>tests.push([key,()=>{
   const q=clone(p),x=clone(add),id=q.normative_reviews[0].case_id;
   mutate(q.normative_reviews,x.find(r=>r.case_id===id&&r.language==="uk"));
   return extend(q,parent,sources,x);
  }]);
  change("missing_normative_review",list=>list.shift());
  change("duplicate_normative_review",list=>list.push(list[0]));
  change("lost_premise_source",(_,row)=>row.source_refs.pop());
  change("normative_as_fact",(_,row)=>{row.kind="factual";});
  change("empty_normative_locator",list=>{list[0].locator="";});
  if(Object.keys(p.supplemental_sources||{}).length)
   tests.push(["source_overwrite",()=>withSources(sources,p)]);
 }
 for(const [k,f] of tests){try{f();negative[k]="FAIL accepted";}catch(e){negative[k]="PASS rejected: "+e.message;}}
 assert(Object.values(negative).every(x=>x.startsWith("PASS")),"negative control failed "+JSON.stringify(negative));
 return {audit:a.audit,checks,negative,deterministic:true};
}
if(typeof module!=="undefined")module.exports={extend,verify,parse,jsonl,assert,withSources};
