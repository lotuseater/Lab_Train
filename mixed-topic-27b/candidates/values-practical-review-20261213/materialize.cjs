"use strict";
// Pure selection core, with a fail-closed Node CLI for byte-pinned materialization.
const normalize=s=>s.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();
const fail=m=>{throw new Error(m)};
function select(policy, files) {
  const byFamily={}, sources={}, rows=[], links=[];
  let overlay=null;
  const counts={input_rows:0,excluded_rows:0,prior_replacement_cases:0,additional_replacement_cases:0,source_url_replacements:0,added_source_refs:0};
  const paths=new Set();
  for(const p of policy.inputs){
    if(paths.has(p.path)||typeof files[p.path]!=="string")fail("missing or duplicate input: "+p.path);
    paths.add(p.path);
    const content=files[p.path];
    if(p.role==="training"){
      for(const line of content.trimEnd().split("\n")){
        const r=JSON.parse(line);
        if(!r.id||!r.case_id||!r.group_id||!["en","uk"].includes(r.language)||!r.prompt||!r.answer||!Array.isArray(r.source_refs))fail("invalid row "+r.id);
        if(policy.exclude_origins.includes(r.origin))fail("generated input unexpectedly present "+r.id);
        rows.push({...r,_family:p.family});
      }
    }else if(p.role==="sources"){
      if(byFamily[p.family])fail("duplicate source family");
      byFamily[p.family]=JSON.parse(content);
    }else if(p.role==="links"){
      for(const c of JSON.parse(content).clusters)links.push([...(c.new_group_ids||[]),...(c.v3_group_ids||[]),...(c.prior_group_ids||[])]);
    }else if(p.role==="prior_overlay"){
      if(overlay)fail("duplicate prior overlay");
      overlay=JSON.parse(content);
    }else fail("unknown input role "+p.role);
  }
  if(!overlay||rows.length!==policy.expected_input_rows)fail("input cardinality/overlay mismatch");
  counts.input_rows=rows.length;
  if(new Set(rows.map(r=>r.id)).size!==rows.length)fail("duplicate input id");
  function pair(id){
    const found=rows.filter(r=>r.case_id===id);
    if(found.length!==2||new Set(found.map(r=>r.language)).size!==2)fail("missing or ambiguous case pair "+id);
    return found;
  }
  for(const replacement of overlay.replacement_answers){
    for(const r of pair(replacement.case_id)){
      const a=replacement[r.language];
      if(typeof a!=="string"||!a.trim())fail("missing bilingual replacement "+r.id);
      r.answer=a;
    }
    counts.prior_replacement_cases++;
  }
  if(counts.prior_replacement_cases!==policy.expected_prior_replacement_cases)fail("prior replacement count");
  for(const entry of overlay.source_replacements){
    const src=byFamily[entry.candidate]?.[entry.source_id];
    if(!src)fail("unknown source replacement "+entry.source_id);
    src.previous_url=src.url;src.url=entry.replacement_url;
    src.review_note=entry.reason;
    counts.source_url_replacements++;
  }
  byFamily.practical={...policy.sources};
  for(const e of overlay.add_source_references){
    const k="overlay-"+e.case_id;
    if(!byFamily[e.candidate])fail("unknown added source family");
    byFamily[e.candidate][k]={url:e.url,locator:e.locator,title:"Prior review overlay source"};
    for(const r of pair(e.case_id)){
      if(r._family!==e.candidate)fail("source family mismatch");
      r.source_refs=[...r.source_refs,k];
    }
    counts.added_source_refs+=2;
  }
  const seenReplacements=new Set();
  for(const e of policy.replacements){
    if(seenReplacements.has(e.case_id))fail("duplicate replacement "+e.case_id);
    seenReplacements.add(e.case_id);
    for(const r of pair(e.case_id)){
      const patch=e[r.language]||{};
      for(const [k,v] of Object.entries(patch)){
        if(!["prompt","answer"].includes(k)||typeof v!=="string"||!v.trim())fail("invalid replacement field");
        r[k]=v;
      }
      if(e.extra_source){
        const full="practical:"+e.extra_source;
        if(!byFamily.practical[e.extra_source])fail("missing extra source "+full);
        r._additional=[full];
      }
    }
    counts.additional_replacement_cases++;
  }
  for(const [family,entries] of Object.entries(byFamily)){
    for(const [id,src] of Object.entries(entries)){
      if(!src.url)fail("source missing URL "+family+":"+id);
      sources[family+":"+id]=src;
    }
  }
  const omitted=new Set(policy.excluded_case_ids);
  for(const id of omitted)pair(id);
  const selected=rows.filter(r=>!omitted.has(r.case_id));
  counts.excluded_rows=rows.length-selected.length;
  // Transitive co-splitting, including linked nodes outside the selection.
  const parents=new Map();
  function find(s){if(!parents.has(s))parents.set(s,s);if(parents.get(s)!==s)parents.set(s,find(parents.get(s)));return parents.get(s);}
  function join(a,b){a=find(a);b=find(b);if(a!==b)parents.set(a<b?b:a,a<b?a:b);}
  for(const r of selected)find(r.group_id);
  const actualGroups=new Set(selected.map(r=>r.group_id));
  const missingLinkGroups=new Set();
  for(const cluster of [...links,...policy.extra_links]){
    if(!Array.isArray(cluster)||cluster.length<2)fail("invalid split link");
    for(const id of cluster)if(!actualGroups.has(id))missingLinkGroups.add(id);
    for(const id of cluster.slice(1))join(cluster[0],id);
  }
  const output=selected.map(r=>{
    const {_family,_additional,...base}=r;
    const refs=[...r.source_refs.map(id=>_family+":"+id),...(_additional||[])];
    for(const ref of refs)if(!sources[ref])fail("unresolved source "+ref+" in "+r.id);
    if(r.kind==="factual"&&refs.length===0)fail("unsourced factual row "+r.id);
    return {...base,original_group_id:r.group_id,group_id:find(r.group_id),source_refs:[...new Set(refs)],selection_revision:"values-practical-review-20261213",admission:"candidate_not_admitted",split:"train_candidate"};
  });
  const caseMap=new Map();
  for(const r of output){if(!caseMap.has(r.case_id))caseMap.set(r.case_id,[]);caseMap.get(r.case_id).push(r);}
  for(const [id,p] of caseMap){
    if(p.length!==2||new Set(p.map(r=>r.language)).size!==2||new Set(p.map(r=>r.group_id)).size!==1)fail("pair integrity "+id);
  }
  if(output.length!==policy.expected_output_rows||caseMap.size!==policy.expected_output_cases)fail("output cardinality");
  if(new Set(output.map(r=>normalize(r.prompt))).size!==output.length)fail("normalized prompt collision");
  if(new Set(output.map(r=>r.id)).size!==output.length)fail("output id collision");
  const audit={...counts,output_rows:output.length,output_cases:caseMap.size,bilingual_pairs:caseMap.size,output_groups:new Set(output.map(r=>r.group_id)).size,original_groups:new Set(output.map(r=>r.original_group_id)).size,output_factual_cases:new Set(output.filter(r=>r.kind==="factual").map(r=>r.case_id)).size,generated_rows_in_output:output.filter(r=>r.origin==="generated_condition").length,source_refs_resolved:true,missing_link_groups:[...missingLinkGroups].sort(),normalized_prompts:new Set(output.map(r=>normalize(r.prompt))).size,admission:"candidate_not_admitted"};
  return {output,sources,audit};
}
if(typeof module!=="undefined")module.exports={select};
if(typeof require!=="undefined"&&require.main===module){
  const fs=require("fs"),path=require("path"),crypto=require("crypto");
  const policy=JSON.parse(fs.readFileSync(path.join(__dirname,"selection-policy.json"),"utf8"));
  const out=process.argv[2];
  if(!out)fail("Usage: node materialize.cjs NEW_OUTPUT_DIRECTORY");
  if(fs.existsSync(out))fail("output directory already exists");
  const parent=path.dirname(__dirname);
  const files={};
  for(const p of policy.inputs){
    const f=fs.readFileSync(path.join(parent,p.path));
    const git=crypto.createHash("sha1").update(Buffer.from("blob "+f.length+"\0")).update(f).digest("hex");
    const sha=crypto.createHash("sha256").update(f).digest("hex");
    if(git!==p.blob||(p.sha256&&sha!==p.sha256)||(p.bytes!==undefined&&f.length!==p.bytes))fail("byte pin mismatch: "+p.path);
    files[p.path]=f.toString("utf8");
  }
  const {output,sources,audit}=select(policy,files);
  const payload=output.map(r=>JSON.stringify(r)).join("\n")+"\n";
  const sourcePayload=JSON.stringify(sources,null,2)+"\n";
  const hash=s=>crypto.createHash("sha256").update(s).digest("hex");
  fs.mkdirSync(out);
  fs.writeFileSync(path.join(out,"selection.jsonl"),payload,{flag:"wx"});
  fs.writeFileSync(path.join(out,"sources.json"),sourcePayload,{flag:"wx"});
  fs.writeFileSync(path.join(out,"audit.json"),JSON.stringify({...audit,selection_sha256:hash(payload),sources_sha256:hash(sourcePayload)},null,2)+"\n",{flag:"wx"});
  console.log(JSON.stringify(audit,null,2));
}
