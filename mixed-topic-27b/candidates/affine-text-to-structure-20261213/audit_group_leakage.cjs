"use strict";
// Diagnostic ONLY, not a trained model or unbiased held-out evaluation.
// A memorizer uses solely the start/link numbers decoded from PROMPT TEXT.
// The attached group_id and contrast fields determine split membership only.
function invariant(ok, message) { if(!ok) throw Error("INVALID_AFFINE_AUDIT: "+message); }
function promptSignature(prompt) {
  invariant(typeof prompt==="string","prompt type");
  const m=prompt.match(/(?:P\(X0=1\)=|initial yes probability |початкова ймовірність «так» дорівнює )([01]\.[0-9])/u);
  invariant(!!m,"initial probability missing in prompt");
  const links=[...prompt.matchAll(/^\d+\) h=([01]\.[0-9]), l=([01]\.[0-9])$/gm)]
    .map(m=>m[1]+":"+m[2]);
  invariant(links.length===3 || links.length===5,"transition count not parsed");
  return m[1]+"/"+links.join("/");
}
function solvePrompt(prompt) {
  // Privileged grammar-aware integer oracle, solely from the visible prompt.
  // It does NOT use row.parameters, answer, metadata, IDs or the known contrast.
  const [initial,...links]=promptSignature(prompt).split("/");
  const tenths=v=>{
    invariant(/^[01]\.[0-9]$/.test(v),"invalid fraction in numeric parser");
    const n=Number(v.replace(".",""));
    invariant(n>=0&&n<=10,"invalid conditional value");
    return BigInt(n);
  };
  let numerator=tenths(initial),denominator=10n;
  for(const edge of links){
    const [h,l]=edge.split(":").map(tenths);
    numerator=l*denominator+(h-l)*numerator;
    denominator*=10n;
  }
  const rounded=(200n*numerator+denominator)/(2n*denominator);
  return String(rounded/100n)+"."+String(rounded%100n).padStart(2,"0");
}
function fnv32(text) {
  let hash=2166136261>>>0;
  for(let i=0;i<text.length;i++)hash=Math.imul(hash^text.charCodeAt(i),16777619)>>>0;
  return hash>>>0;
}
function audit(text,verifyText) {
  invariant(typeof verifyText==="function","independent verifier required");
  verifyText(text); // reject malformed arithmetic/labels/pairs before measuring shortcuts
  const rows=text.trimEnd().split("\n").map(line=>JSON.parse(line));
  const records=rows.map(r=>({id:r.id,group:r.group,lang:r.language,
    depth:r.depth,contrast:r.contrast,answer:r.answer,signature:promptSignature(r.prompt)}));
  const keyCopies=new Map(),groups=new Map();
  let prompt_oracle_correct=0;
  for(const r of rows)if(solvePrompt(r.prompt)===r.answer)prompt_oracle_correct++;
  invariant(prompt_oracle_correct===rows.length,"visible-prompt integer oracle mismatch");
  for(const r of records) {
    const seq=keyCopies.get(r.signature)||[];seq.push(r);keyCopies.set(r.signature,seq);
    const g=groups.get(r.group)||[];g.push(r);groups.set(r.group,g);
  }
  invariant(keyCopies.size===192 && groups.size===96,"unexpected semantic group count");
  for(const [key,pair] of keyCopies){
    invariant(pair.length===2 && new Set(pair.map(r=>r.lang)).size===2
      && pair[0].group===pair[1].group && pair[0].answer===pair[1].answer,
      "cross-language exact-semantic pair "+key);
  }
  const matched=records.filter(r=>r.lang==="uk" && keyCopies.get(r.signature).some(x=>x.lang==="en"&&x.answer===r.answer)).length;
  invariant(matched===192,"not all bilingual variants exactly match");
  const evalSplit=(mode)=>{
    let correct=0,covered=0,total=0;
    const by_stratum={};
    for(let testFold=0;testFold<5;testFold++){
      const fold=r=>fnv32(mode==="row"?r.id:r.group)%5;
      const train=records.filter(r=>fold(r)!==testFold);
      const table=new Map(),freq=new Map();
      for(const r of train){
        const old=table.get(r.signature);
        invariant(old===undefined||old===r.answer,"conflicting labels per signature");
        table.set(r.signature,r.answer);
        freq.set(r.answer,(freq.get(r.answer)||0)+1);
      }
      const majority=[...freq].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]))[0]?.[0];
      invariant(typeof majority==="string","empty training fold");
      for(const r of records.filter(r=>fold(r)===testFold)){
        const seen=table.has(r.signature),pred=table.get(r.signature)??majority;
        const ok=pred===r.answer;
        total++;covered+=seen;correct+=ok;
        const stratum="n"+r.depth+"_"+r.contrast;
        const s=by_stratum[stratum]??={total:0,covered:0,correct:0};
        s.total++;s.covered+=seen;s.correct+=ok;
      }
    }
    invariant(total===384,"cross-validation row coverage");
    return {total,correct,covered,uncovered:total-covered,accuracy:correct/total,
      lookup_coverage:covered/total,by_stratum};
  };
  const result={
    schema:"lab.affine-group-leakage-audit.v1",
    source:"actual_committed_training_candidate",
    method:"one memorized PROMPT-DERIVED numeric signature per semantic example; fallback to fold-majority answer",
    scope:"descriptive train-only partition diagnostic, not a trained model or unseen scientific evaluation",
    rows:records.length,semantic_signatures:keyCopies.size,
    prompt_only_integer_oracle:{correct:prompt_oracle_correct,total:records.length,
      limitation:"privileged hardcoded grammar, not learned language understanding"},
    linked_groups:groups.size,bilingual_duplicate_pairs:matched,
    splits:{
      five_fold_row_id:evalSplit("row"),
      five_fold_group_id:evalSplit("group"),
      english_train_ukrainian_test:{train_rows:192,test_rows:192,
        lookup_covered:matched,correct:matched}
    },
    safeguards:{group_disjoint_required_for_future_eval:true,
      translated_variant_disjoint_not_an_independent_test:true,
      cross_corpus_semantic_leakage:"not_checked",
      heldout_accuracy:"not_measured",
      selected_training_pack:"unchanged"}
  };
  invariant(result.splits.five_fold_group_id.covered===0,"group-fold leakage");
  return result;
}
const api={audit,promptSignature,solvePrompt,fnv32};
if(typeof module==="object"&&module.exports)module.exports=api;
if(typeof require==="function"&&require.main===module) {
  const fs=require("node:fs"),path=require("node:path");
  const full=fs.readFileSync(path.join(__dirname,"train.jsonl"),"utf8");
  process.stdout.write(JSON.stringify(audit(full,require("./verify.cjs").verifyText),null,2)+"\n");
}
