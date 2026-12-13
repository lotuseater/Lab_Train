"use strict";
function verify(select,policy,files){
 const a=select(policy,files), b=select(policy,files);
 if(JSON.stringify(a)!==JSON.stringify(b))throw Error("nondeterministic output");
 const neg={};
 const cases=[
  ["missing_input",q=>q.inputs.push({path:"missing",role:"training"})],
  ["unknown_replacement",q=>q.replacements.push({case_id:"missing",uk:{answer:"test"}})],
  ["wrong_cardinality",q=>q.expected_output_rows++],
  ["unknown_exclusion",q=>q.excluded_case_ids.push("missing")],
  ["broken_source",q=>delete q.sources.gciv49],
  ["duplicate_prompt",q=>q.replacements.push({case_id:"vp26r-archive-inference",en:{prompt:a.output.find(x=>x.id==="vp26r-repair-allocation-en").prompt}})]
 ];
 for(const [name,mut] of cases){
  const q=JSON.parse(JSON.stringify(policy));mut(q);
  try{select(q,files);neg[name]="FAIL accepted"}catch(e){neg[name]="PASS rejected: "+e.message}
 }
 const own=a.output.filter(x=>x.source_family==="values-practical-review");
 const find=id=>{const row=own.find(x=>x.id==="vp26r-"+id+"-en");if(!row)throw Error("missing case "+id);return row;};
 const checks=[
 ["route-choice",find("route-choice").answer.includes("Choose B")],
 ["route-choice-reverse",find("route-choice-reverse").answer.includes("Choose A")],
 ["reversal-co-group",find("route-choice").group_id===find("route-choice-reverse").group_id],
 ["media-reversal-co-group",find("media-evidence-weights").group_id===find("media-evidence-reversal").group_id],
 ["budget",840-12*35-10*30-90===30&&find("water-budget").answer.includes("€30")],
 ["hours",18-6-10===2&&find("repair-allocation").answer.includes("Two hours")],
 ["coverage",26/40===0.65&&36/40===0.9&&find("grant-conditions").answer.includes("65%")],
 ["archive",74-20===54&&find("archive-inference").answer.includes("54")],
 ["microgrants",180+220+200===600&&find("microgrants-priority").answer.includes("€600")],
 ["status",96-15===81&&find("public-data-correction").answer.includes("81%")],
 ["school-survey",80/160===0.5&&find("school-choice-survey").answer.includes("50%")],
 ["correction",find("safety-publication").answer.includes("Do not use the two")]];
 if(checks.some(x=>!x[1])||Object.values(neg).some(x=>!x.startsWith("PASS")))throw Error("test failure");
 return {audit:a.audit,negative:neg,checks,deterministic:true,new_rows:own.length,new_case_count:new Set(own.map(x=>x.case_id)).size,new_case_self_review:policy.new_case_self_review.length,new_section_rows:Object.fromEntries([...new Set(own.map(x=>x.section))].map(k=>[k,own.filter(x=>x.section===k).length]))};
}
if(typeof module!=="undefined")module.exports={verify};
if(typeof require!=="undefined"&&require.main===module){
 const fs=require("fs"),path=require("path"),crypto=require("crypto"),{select}=require("./materialize.cjs");
 const p=JSON.parse(fs.readFileSync(path.join(__dirname,"selection-policy.json"),"utf8"));
 const files={};
 for(const entry of p.inputs){
  const b=fs.readFileSync(path.join(path.dirname(__dirname),entry.path));
  const git=crypto.createHash("sha1").update(Buffer.from("blob "+b.length+"\0")).update(b).digest("hex");
  if(git!==entry.blob||(entry.sha256&&crypto.createHash("sha256").update(b).digest("hex")!==entry.sha256)||(entry.bytes!==undefined&&b.length!==entry.bytes))throw Error("pin mismatch: "+entry.path);
  files[entry.path]=b.toString("utf8");
 }
 console.log(JSON.stringify(verify(select,p,files),null,2));
}
