"use strict";
/* Independently replay each original and edited candidate through 2^N worlds.
   Pure JavaScript tests: no external datasets, network, Python, model or Lab API.
*/
function assert(ok,msg){if(!ok)throw Error(msg);}
function normalize(x){return x.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();}
function independent_answer(row){
  const n=row.pair_count,e=row.evidence;
  const values=new Set(),truths=[];
  for(let mask=0;mask<(1<<n);mask++){
    let bits=Array.from({length:n},(_,i)=>(mask>>i)&1);
    if(bits.some((b,i)=>e.observed[i]!==null&&b!==e.observed[i]))continue;
    if(e.relations.some(([i,j,eq])=>(bits[i]===bits[j])!==eq))continue;
    truths.push(bits);
    const count=bits.reduce((a,b)=>a+b,0);
    let label;
    if(row.task==="first_color")label=bits[e.query_index]?"red":"blue";
    else if(row.task==="parity")label=count%2?"odd":"even";
    else if(row.task==="endpoints")label=bits[0]===bits[n-1]?"same":"different";
    else if(row.task==="majority")label=count>n/2?"yes":"no";
    else throw Error("unexpected task");
    values.add(label);
  }
  assert(truths.length>0,"impossible edited evidence");
  return values.size===1?[...values][0]:"unknown";
}
function check(api,counter){
  const original=api.generate(),out=counter.derive(api);
  const sourceRows=new Map(),allIds=new Set(),allPrompts=new Set(),pairs=new Map();
  const checks=[];
  function pass(name,ok){assert(ok,name);checks.push(name);}
  for(const task of api.TASKS)for(const row of original.byTask[task]){
    sourceRows.set(row.id,row);allIds.add(row.id);allPrompts.add(normalize(row.messages[0].content));
  }
  pass("expected_original_data_1536",sourceRows.size===1536);
  pass("expected_edit_classes",Object.keys(out.files).sort().join("|")==="train-relation-flips.jsonl|train-visibility-reveals.jsonl");
  let nf=0,nr=0;
  for(const [file,content] of Object.entries(out.files)){
    pass("trailing_newline_"+file,content.endsWith("\n"));
    for(const line of content.trimEnd().split("\n")){
      const row=JSON.parse(line);
      assert(row.schema==="lab.temporal-evidence-counterfactual.v1","schema");
      assert(row.messages.length===2&&row.messages[0].role==="user"&&row.messages[1].role==="assistant","roles");
      assert(!allIds.has(row.id),"duplicate row ID");allIds.add(row.id);
      const prompt=normalize(row.messages[0].content);
      assert(!allPrompts.has(prompt),"duplicate normalized prompt");allPrompts.add(prompt);
      const old=sourceRows.get(row.source_id);
      assert(old!==undefined&&old.group_id===row.group_id&&old.language===row.language,"wrong source group/lang");
      assert(old.task===row.task&&old.pair_count===row.pair_count,"task changed");
      assert(JSON.stringify(old.evidence.query_index)===JSON.stringify(row.evidence.query_index),"query changed");
      assert(old.evidence.background===row.evidence.background,"distractor changed");
      assert(independent_answer(row)===row.messages[1].content,"recomputed answer disagrees "+row.id);
      assert(old.messages[1].content!==row.messages[1].content,"counterfactual answer unchanged");
      const rendered=api.render({task:row.task,pairs:row.pair_count,...row.evidence},row.language);
      assert(rendered===row.messages[0].content,"prompt not regenerated from edited evidence");
      const oldObs=old.evidence.observed,newObs=row.evidence.observed;
      const oldRel=old.evidence.relations,newRel=row.evidence.relations;
      if(row.intervention.kind==="relation_flip"){
        nf++;
        assert(file==="train-relation-flips.jsonl","wrong file for relation flip");
        assert(independent_answer(old)!=="unknown"&&independent_answer(row)!=="unknown","flipped known only");
        assert(JSON.stringify(oldObs)===JSON.stringify(newObs),"flip changed observations");
        assert(oldRel.length===newRel.length,"flip changed relation count");
        let changed=0;
        for(let i=0;i<oldRel.length;i++){
          const a=oldRel[i],b=newRel[i];
          assert(a[0]===b[0]&&a[1]===b[1],"flip changed relation endpoints");
          if(a[2]!==b[2]){changed++;assert(i===row.intervention.index,"wrong flipped edge");}
        }
        assert(changed===1,"not exactly one relation value changed");
      }else if(row.intervention.kind==="visibility_reveal"){
        nr++;
        assert(file==="train-visibility-reveals.jsonl","wrong reveal file");
        assert(independent_answer(old)==="unknown"&&independent_answer(row)!=="unknown","reveal label bounds");
        assert(JSON.stringify(oldRel)===JSON.stringify(newRel),"reveal changed relations");
        let edits=0;
        for(let i=0;i<oldObs.length;i++)if(oldObs[i]!==newObs[i]){
          edits++;assert(i===row.intervention.index&&oldObs[i]===null&&(newObs[i]===0||newObs[i]===1),"invalid reveal");
          assert(i!==row.evidence.query_index,"queried first color revealed directly");
        }
        assert(edits===1&&newObs.includes(null),"must reveal one while leaving another hidden");
      }else throw Error("unexpected edit kind");
      const p=pairs.get(row.group_id)||[];p.push(row);pairs.set(row.group_id,p);
    }
  }
  pass("expected_counts_554_relation_338_reveal",nf===554&&nr===338);
  pass("same_group_ids_with_bilingual_paired_edits",pairs.size===446&&[...pairs.values()].every(p=>p.length===2 &&
    new Set(p.map(row=>row.language)).size===2&&p[0].messages[1].content===p[1].messages[1].content &&
    JSON.stringify(p[0].evidence)===JSON.stringify(p[1].evidence)));
  pass("all_modified_worlds_have_valid_independent_targets",nf+nr===892);
  pass("counterfactuals_do_not_leak_correct_answer_to_metadata",[...pairs.values()].flat().every(row=>
    !("answer" in row.evidence)&&!("truth" in row.evidence)&&!("label" in row.intervention)));
  const again=counter.derive(api).files;
  pass("byte_exact_deterministic_replay",Object.keys(out.files).every(k=>out.files[k]===again[k]));
  pass("every_record_points_to_original",sourceRows.size===1536&&[...pairs.values()].flat().every(row=>sourceRows.has(row.source_id)));
  pass("unknown_to_known_groups_not_direct_query_reveals",nr>0);
  return {checks,flips:nf,reveals:nr,groups:pairs.size,results:out.stats};
}
if(typeof module!=="undefined"&&require.main===module){
  console.log(JSON.stringify(check(require("./generate.cjs"),require("./counterfactuals.cjs")),null,2));
}
