"use strict";
function verifyValues(select,policy,prior,generated,replacementText,freshText,priorPolicy){
 const run=(p=policy,old=prior,g=generated,repl=replacementText,fresh=freshText)=>select(p,old,g,repl,fresh,priorPolicy);
 const a=run(), b=run();
 if(JSON.stringify(a)!==JSON.stringify(b))throw Error("non-deterministic selection");
 const negative={};
 const clone=x=>JSON.parse(JSON.stringify(x));
 const lines=s=>s.trimEnd().split("\n").map(JSON.parse);
 const serialize=x=>x.map(r=>JSON.stringify(r)).join("\n")+"\n";
 const cases=[
  ["missing_parent_replacement",()=>run(policy,prior,generated,serialize(lines(replacementText).slice(2)))],
  ["unknown_parent",()=>{const r=lines(replacementText);r[0].parent_card="unknown";return run(policy,prior,generated,serialize(r));}],
  ["missing_factual_review",()=>{const p=clone(policy);p.factual_reviews.pop();return run(p);}],
  ["unknown_correction",()=>{const p=clone(policy);p.edits.push({case_id:"unknown",reason:"test",en:{answer:"test"}});return run(p);}],
  ["missing_link_node",()=>{const p=clone(policy);p.co_split_links.push(["vp26v3-help-01","unknown"]);return run(p);}],
  ["duplicate_prompt",()=>{const r=lines(freshText);r[1].prompt=r[0].prompt;return run(policy,prior,generated,replacementText,serialize(r));}],
  ["missing_bilingual_pair",()=>{const r=lines(freshText);r[1].language="en";return run(policy,prior,generated,replacementText,serialize(r));}],
  ["broken_source_reference",()=>{const r=lines(freshText);r[0].source_refs=["unknown:source"];return run(policy,prior,generated,replacementText,serialize(r));}],
  ["generated_count_mismatch",()=>run(policy,prior,generated.filter(r=>r.id!=="vp26v3-help-01-confirmed-en-p1"))],
  ["non_values_input",()=>{const r=lines(freshText);r[0].topic="politics";return run(policy,prior,generated,replacementText,serialize(r));}]
 ];
 for(const [name,fn] of cases){try{fn();negative[name]="FAIL accepted"}catch(e){negative[name]="PASS rejected: "+e.message;}}
 const checks={};
 const row=(caseId,lang="en")=>a.output.find(r=>r.case_id===caseId&&r.language===lang);
 const check=(name,value)=>checks[name]=Boolean(value);
 check("ledger_old_row_coverage",a.ledger.filter(x=>!x.disposition.startsWith("new_")).reduce((s,x)=>s+x.rows,0)===4886);
 check("ledger_new_row_coverage",a.ledger.filter(x=>x.disposition.startsWith("new_")).reduce((s,x)=>s+x.rows,0)===182);
 check("all_58_parent_cards",new Set(a.ledger.filter(x=>x.disposition==="retired_template").map(x=>x.parent_card)).size===58);
 check("all_factual_records_have_sources",a.output.filter(x=>x.kind==="factual").length===20&&a.output.filter(x=>x.kind==="factual").every(x=>x.source_refs.every(id=>a.sources[id])));
 check("reversal_group",row("vp26f-new-effort-cost").group_id===row("vp26f-new-effort-cost-reverse").group_id&&row("vp26f-new-effort-cost-reverse").answer.startsWith("No."));
 check("old_reversal_group",row("vp26r-route-choice").group_id===row("vp26r-route-choice-reverse").group_id);
 check("quantitative_safety_gap",row("vp26f-evidence-15").answer.includes("two percentage points")&&95-93===2);
 check("survey_denominator",row("vp26f-evidence-16").answer.includes("85%")&&170/200===0.85);
 check("distinct_aid_outcomes",row("vp26f-build-17").answer.includes("70 confirmed suitable deliveries")&&70+12+18===100);
 check("not_claiming_unsent_work",row("vp26r-handoff-actual").answer.includes("cannot send"));
 check("co_split_closure",row("vp26-goodness-action-primary").group_id===row("vp26f-help-01").group_id);
 check("creative_output_not_moralizing",row("vp26f-new-small-creative-pleasure").answer.split("\n").length===4&&row("vp26f-new-small-creative-pleasure","uk").answer.split("\n").length===4);
 check("property_rights",row("vp26f-freedom-09").answer.includes("does not transfer ownership"));
 check("no_generated_rows",a.output.every(x=>x.origin!=="generated_condition"));
 if(Object.values(negative).some(v=>!v.startsWith("PASS"))||Object.values(checks).some(v=>!v))throw Error("failed controls "+JSON.stringify({negative,checks}));
 return {audit:a.audit,checks,negative,deterministic:true};
}
if(typeof module!=="undefined")module.exports={verifyValues};
