"use strict";
function checks(rows,p){
 const out={},ck=(k,v)=>out[k]=Boolean(v),row=(id,l="en")=>rows.find(r=>r.case_id===p.id_prefix+id&&r.language===l);
 const near=(a,b)=>Math.abs(a-b)<1e-10;
 const values=[.9,.7,.3,.1],labels=[1,1,0,1],brier=values.reduce((s,v,i)=>s+(v-labels[i])**2,0)/4;
 let best=0,feasible=0;for(let mask=0;mask<8;mask++){let time=0,benefit=0;for(let i=0;i<3;i++)if(mask&(1<<i)){time+=[2,3,4][i];benefit+=[6,9,12][i];}if(time<=5){feasible++;best=Math.max(best,benefit);}}
 ck("exhaustive_allocation",best===15&&feasible===5);
 ck("brier_score",near(brier,.25));
 ck("measurement_bounds",100+2<106-2);
 ck("probability_dependence_bounds",near(.8*.9,.72)&&near(Math.max(0,.8+.9-1),.7)&&Math.min(.8,.9)===.8);
 ck("prevalence_shift",Math.round(1000*18/116)/10===15.5&&450/500===.9);
 const code=[9,0,7].map(x=>(x+3)%10);ck("cipher_roundtrip",code.join("")==="230"&&code.map(x=>(x+7)%10).join("")==="907");
 ck("graph_degree_sum",[[0,1,0],[1,0,1],[0,1,0]].flat().reduce((a,b)=>a+b,0)===4);
 for(const l of ["en","uk"]){
  const x=id=>row(id,l).answer;
  ck("coverage_bounds_"+l,[12,48,20,100].every(n=>x("truth-test-not-representative").includes(String(n)))&&12/60===.2);
  ck("brier_answer_"+l,x("truth-forecast-probability").includes(l==="en"?"0.25":"0,25"));
  ck("measurement_answer_"+l,x("truth-conflicting-measurement").includes("[98,102]")&&x("truth-conflicting-measurement").includes("[104,108]"));
  ck("forecast_answer_"+l,x("truth-conditional-forecast").includes("72%")&&x("truth-forecast-no-independence").includes("70%")&&x("truth-forecast-no-independence").includes("80%"));
  ck("base_rate_answer_"+l,x("truth-base-rate-change").includes("18/116")&&x("truth-base-rate-change").includes("450/500"));
  ck("exact_total_"+l,x("ai-execute-or-explain")===(l==="en"?"€50":"50 євро")&&18+25+7===50);
  ck("three_status_lines_"+l,x("ai-clear-limit").split("\n").length===3&&x("ai-clear-limit").includes(l==="en"?"Fix verified: no":"Виправлення перевірено: ні"));
  ck("unknown_json_"+l,x("ai-return-only-unknown")==='{"tested":true,"result":null}'&&JSON.parse(x("ai-return-only-unknown")).result===null);
  ck("cipher_answer_"+l,x("creative-cipher-shift").includes("230")&&x("creative-cipher-shift").includes("907"));
  const lists=[...x("creative-counterexample-mean").matchAll(/\[(\d+),(\d+),(\d+)\]/g)].map(m=>m.slice(1).map(Number));
  ck("mean_range_"+l,lists.length===2&&lists.every(a=>a.reduce((s,n)=>s+n,0)===18)&&Math.max(...lists[0])-Math.min(...lists[0])===0&&Math.max(...lists[1])-Math.min(...lists[1])===8);
  const lines=x("creative-constraint-cadence").split("\n");ck("three_four_word_lines_"+l,lines.length===3&&lines.every(s=>s.trim().split(/\s+/).length===4));
  const d=x("creative-constrained-dialogue").split("\n");ck("dialogue_constraints_"+l,d.length===4&&d[0].endsWith("?")&&d[3].endsWith("?")&&d[0].split(":")[0]===d[2].split(":")[0]&&d[1].split(":")[0]===d[3].split(":")[0]&&d[0].split(":")[0]!==d[1].split(":")[0]);
  const f=x("creative-fiction-symbols").split("\n");ck("two_speakers_no_forbidden_word_"+l,f.length===2&&f[0].split(":")[0]!==f[1].split(":")[0]&&f.every(s=>!(l==="en"?/\blight\b/i:/світло/iu).test(s.split(":").slice(1).join(":"))));
  ck("two_arithmetic_methods_"+l,x("creative-multiple-method").includes("400−1=399")&&x("creative-multiple-method").includes("380+19=399")&&19*21===399);
  ck("maximum_area_proof_"+l,x("creative-geometry-counterexample").includes("5×5")&&x("creative-geometry-counterexample").includes("25−(a−5)²")&&Math.max(...Array.from({length:9},(_,i)=>(i+1)*(9-i)))===25);
  ck("graph_matrix_"+l,x("creative-number-graph").includes("[[0,1,0],[1,0,1],[0,1,0]]"));
  ck("allocation_answer_"+l,x("priority-deadline-knapsack").includes("6+9=15"));
  ck("hint_not_answer_"+l,x("goodness-teach-boundaries").includes("3x + 2 = 11")&&!/x\s*=\s*3\b/.test(x("goodness-teach-boundaries")));
 }
 ck("complaint_contrast",row("accountability-evidence-not-rumor").group_id===row("accountability-proven-exoneration").group_id);
 ck("allocation_contrast",row("priority-deadline-knapsack").group_id===row("priority-deadline-essential").group_id);
 ck("forecast_contrast",row("truth-conditional-forecast").group_id===row("truth-forecast-no-independence").group_id);
 return out;
}
module.exports={checks};
