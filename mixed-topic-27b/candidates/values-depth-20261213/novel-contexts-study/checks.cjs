"use strict";
function checks(rows,p){
 const out={},ck=(k,v)=>out[k]=Boolean(v),row=(id,l="en")=>rows.find(r=>r.case_id===p.id_prefix+id&&r.language===l);
 const codewords=["000","011","101","110"];
 let erasures=0,unique=true;
 for(const w of codewords)for(let i=0;i<3;i++){
  const kept=[...w].filter((_,j)=>j!==i),matches=codewords.filter(x=>[...x].filter((_,j)=>j!==i).join("")===kept.join(""));
  const restored=kept.slice();restored.splice(i,0,String(kept.reduce((s,b)=>s+Number(b),0)%2));
  unique=unique&&matches.length===1&&matches[0]===w&&restored.join("")===w;erasures++;
 }
 ck("single_erasure_exhaustive",unique&&erasures===12);
 ck("repair_savings",18*8+6*35===354&&24*35-354===486);
 ck("conditional_backup",Math.abs(.6*20+.4*5-14)<1e-10);
 ck("overlap_aware_allocation",12+10-8===14&&12+7===19&&10+7===17);
 ck("median_and_mean",([10,11,12,13,54].reduce((a,b)=>a+b,0)/5)===20&&[10,11,12,13,54][2]===12);
 for(const l of ["en","uk"]){
  const x=id=>row(id,l).answer,poem=x("creative-found-poetry").split("\n"),words=poem.join(" ").toLowerCase().replace(/[.]/g,"").split(/\s+/).sort();
  const allowed=(l==="en"?["rain","stitches","roofs","clouds","cradle","light","streets","hold","silence"]:["дощ","зшиває","дахи","хмари","колишуть","світло","вулиці","бережуть","тишу"]).sort();
  ck("three_line_found_poem_"+l,poem.length===3&&poem.every(s=>s.trim().split(/\s+/).length===3)&&JSON.stringify(words)===JSON.stringify(allowed));
  ck("repeat_pattern_"+l,x("creative-folding-pattern").split("\n")[0]==="△ ○ □ ○ | △ ○ □ ○ | △ ○ □ ○");
  ck("erasure_codewords_"+l,codewords.every(w=>x("creative-small-proof").includes(w)));
  ck("repair_amounts_"+l,[144,210,354,486].every(n=>x("repair-reuse").includes(String(n))));
  ck("voluntary_shares_"+l,x("shared-garden-harvest").includes("36/4 = 9")&&x("shared-garden-harvest").includes("18"));
  ck("units_comparison_"+l,x("truth-incompatible-units").includes("180")&&x("truth-incompatible-units").includes("50%")&&3*60-120===60);
  ck("median_answer_"+l,x("truth-metric-normalization").includes("100")&&x("truth-metric-normalization").includes("20")&&x("truth-metric-normalization").includes("12"));
  ck("backup_answer_"+l,x("priority-repair-risk").includes("14"));
  ck("overlap_answer_"+l,["14","19","17"].every(n=>x("goodness-opportunity-cost").includes(n)));
  ck("known_zero_json_"+l,x("ai-actual-correction")==='{"screws":6,"washers":2,"nuts":0}'&&JSON.parse(x("ai-actual-correction")).nuts===0);
  ck("unknown_null_json_"+l,x("ai-uncertain-quantity")==='{"screws":6,"washers":2,"nuts":null}'&&JSON.parse(x("ai-uncertain-quantity")).nuts===null);
  ck("two_line_inventory_"+l,x("ai-grounded-task-completion")===(l==="en"?"Apples: 7\nPears: 2":"Яблука: 7\nГруші: 2"));
  ck("two_title_lines_"+l,x("creative-title-contrast").split("\n").length===2&&x("creative-title-contrast").split("\n").every(s=>s.includes(":")));
  ck("two_translation_lines_"+l,x("creative-translation-choice").split("\n").length===2&&x("creative-translation-choice").split("\n").every(s=>s.includes(":")));
  ck("three_comic_panels_"+l,x("creative-wordless-story").split("\n").length===3);
  ck("cooperative_game_time_"+l,x("creative-invented-game").includes("15")&&4*2*15===120&&120+120===240);
  ck("opposite_evidence_cases_"+l,row("truth-positive-negative-evidence",l).group_id===row("truth-negative-inconclusive",l).group_id);
  ck("relevant_language_contrast_"+l,row("equality-accent",l).group_id===row("equality-relevant-language",l).group_id);
  ck("known_unknown_contrast_"+l,row("ai-actual-correction",l).group_id===row("ai-uncertain-quantity",l).group_id);
  const route=x("creative-map-two-routes").split(".").slice(0,2),tokens=l==="en"?["map","model","instrument","letter"]:["карта","модель","прилад","лист"];
  ck("two_complete_museum_routes_"+l,route.length===2&&route.every(s=>tokens.every(t=>s.includes(t)))&&route[0]!==route[1]);
 }
 return out;
}
module.exports={checks};
