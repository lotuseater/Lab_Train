"use strict";
const assert=require("node:assert/strict");
const {expand,loadPatterns,generate}=require("./augment.cjs");
function checks(rows,p){
  const m=loadPatterns(p),source=new Map(rows.map(r=>[r.id,r]));
  let stable=true,original=0,derived=0;
  const report=generate(rows,m,(_,v)=>{
    const base=source.get(v.source_row_id);
    if(v.paraphrase_id===1){original++;stable&&=base.prompt===v.prompt;}
    else derived++;
    stable&&=base.answer===v.answer && base.group_id===v.group_id &&
      base.case_id===v.case_id && base.split===v.split && base.language===v.language &&
      base.source_refs===v.source_refs && base.admission===v.admission;
  });
  const first=rows.slice(0,2),id=first[0].case_id;
  const rejects=(fn,pattern)=>{assert.throws(fn,pattern);return true;};
  const testPattern=en=>generate(first,new Map([[id,{en,uk:m.get(id).uk}]]));
  const ai=rows.filter(r=>r.source_family===p.source_family&&r.section==="dilemma");
  const history=rows.filter(r=>r.source_family===p.source_family&&r.section==="history-and-culture");
  const has=(slug,en,uk)=>[["en",en],["uk",uk]].every(([l,text])=>
    source.get(p.id_prefix+slug+"-"+l).answer.includes(text));
  return {
    complete_cases:report.cases===1220&&report.bilingual_examples===12200,
    all_wordings_distinct:report.normalized_unique_prompts===24400,
    original_and_derived:original===2440&&derived===21960,
    preserve_answers_sources_and_groups:stable,
    company_scenarios:ai.length===40&&ai.every(r=>r.kind==="scenario"),
    history_with_evidence:history.length===40&&history.every(r=>r.kind==="normative"&&r.source_refs.length>0),
    people_first:has("provider-truth","People come first","На першому місці люди"),
    practical_remedy:has("overcharge","automatically","автоматично"),
    author_and_character:has("dostoevsky-antisemitism","own journalism","власній публіцистиці"),
    translation_and_author:has("tolstoy-press","Le Nord","Le Nord"),
    counterexample:has("tolstoy-caucasus","brutality","жорстокість"),
    reject_wrong_arity:rejects(()=>expand("[a:x|y] [b:x|y|z]"),/arity/),
    reject_missing_axis:rejects(()=>expand("[a:x|y|z]"),/both choice/),
    reject_unclosed:rejects(()=>expand("[a:x [b:x|y|z]"),/unclosed/),
    reject_duplicate_wording:rejects(()=>testPattern("[a:same|SAME!|same?] [b:one|two|three]"),/duplicate/),
    reject_missing_recipe:rejects(()=>generate(first,new Map()),/pattern count/),
    reject_split_pair:rejects(()=>generate([first[0],{...first[1],group_id:"other"}],new Map([[id,m.get(id)]])),/group split/),
    reject_source_drift:rejects(()=>generate([first[0],{...first[1],source_refs:["wrong"]}],new Map([[id,m.get(id)]])),/reference split/),
  };
}
module.exports={checks};
