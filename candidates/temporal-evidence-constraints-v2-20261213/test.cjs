"use strict";
/* Bounded, independently enumerated checks for public temporal evidence TRAIN candidate. */
function assert(ok,message){if(!ok)throw Error(message);}
function oracle(row) {
  const e=row.evidence,n=row.pair_count,possible=new Set(),worlds=[];
  for(let mask=0;mask<Math.pow(2,n);mask++){
    const bits=[];
    for(let j=0;j<n;j++)bits.push(Math.floor(mask/Math.pow(2,j))%2);
    let valid=true;
    for(let j=0;j<n;j++)if(e.observed[j]!==null&&bits[j]!==e.observed[j])valid=false;
    for(const edge of e.relations)if((bits[edge[0]]===bits[edge[1]])!==edge[2])valid=false;
    if(!valid)continue;
    worlds.push(bits);
    const first=bits[e.query_index],reds=bits.filter(Boolean).length;
    let value;
    switch(row.task){
      case "first_color":value=first===1?"red":"blue";break;
      case "parity":value=reds%2?"odd":"even";break;
      case "endpoints":value=bits[0]===bits[n-1]?"same":"different";break;
      case "majority":value=reds>n/2?"yes":"no";break;
      default:throw Error("unexpected task");
    }
    possible.add(value);
  }
  assert(worlds.length>0,"inconsistent scenario");
  return {answer:possible.size===1?[...possible][0]:"unknown",
    compatible_histories:worlds.length,possible_answers:possible.size};
}
function check(generator) {
  const out=generator.generate(),data=generator.data_files(out);
  const rows=[],seenPrompt=new Set(),seenId=new Set(),paired=new Map();
  const buckets=new Map(),metrics={tests:[],rows:0,groups:0,known_with_multiple_histories:0,
    relation_needed_for_determination:{},observation_only_correct:0,unknown_with_visible:0,
    source_seed:out.seed,attempts:out.stats.attempts};
  function pass(name,condition){assert(condition,name);metrics.tests.push(name);}
  pass("expected_four_operation_files",Object.keys(data).length===4);
  pass("expected_group_count",out.groups===768);
  for(const [filename,raw] of Object.entries(data)){
    pass("ends_with_lf_"+filename,raw.endsWith("\n"));
    for(const line of raw.trimEnd().split("\n")){
      const row=JSON.parse(line);
      assert(row.schema==="lab.temporal-evidence-training-candidate.v1","wrong row schema");
      assert(row.messages.length===2&&row.messages[0].role==="user"&&row.messages[1].role==="assistant","roles");
      assert(row.id.startsWith(row.group_id+"-"),"id group provenance");
      assert(!seenId.has(row.id),"duplicate identifier");
      assert(!seenPrompt.has(row.messages[0].content),"duplicate text");
      seenId.add(row.id);seenPrompt.add(row.messages[0].content);
      assert(row.task===filename.slice(6,-6),"task/file mismatch");
      assert(row.evidence.observed.length===row.pair_count,"observations count");
      assert(row.evidence.observed.some(v=>v===null),"every case is partially obscured");
      assert(row.evidence.observed.some(v=>v!==null),"every case has reliable direct evidence");
      assert(row.evidence.relations.length>0,"every case requires relation reading");
      for(const [i,j,k] of row.evidence.relations)assert(i<j&&j<row.pair_count&&typeof k==="boolean","relation shape");
      if(row.task==="first_color")assert(row.evidence.observed[row.evidence.query_index]===null,
          "first-color queried observation must be hidden");
      else assert(row.evidence.query_index===null,"non-first query key");
      const correct=oracle(row);
      assert(correct.answer===row.messages[1].content,"wrong training target "+row.id);
      if(correct.answer==="unknown"){
        assert(correct.possible_answers===2,"unknown must be logically ambiguous");
        metrics.unknown_with_visible++;
      }else if(correct.compatible_histories>1){metrics.known_with_multiple_histories++;}
      const blind=oracle({...row,evidence:{...row.evidence,relations:[]}});
      if(blind.answer===correct.answer)metrics.observation_only_correct++;
      else if(correct.answer!=="unknown")metrics.relation_needed_for_determination[row.task]=
        1+(metrics.relation_needed_for_determination[row.task]||0);
      assert(!("truth" in row)&&!("correct_answer" in row)&&!("answer" in row.evidence)&&!("alternatives" in row),
            "do not expose latent truth through metadata");
      let pair=paired.get(row.group_id)||[];pair.push(row);paired.set(row.group_id,pair);
      let key=[row.language,row.task,row.pair_count,row.messages[1].content].join("/");
      buckets.set(key,(buckets.get(key)||0)+1);
      rows.push(row);
    }
  }
  pass("total_rows",rows.length===1536);
  pass("groups_with_language_pair",paired.size===768 && [...paired.values()].every(v=>v.length===2&&
    new Set(v.map(r=>r.language)).size===2 && v[0].messages[1].content===v[1].messages[1].content &&
    JSON.stringify(v[0].evidence)===JSON.stringify(v[1].evidence)));
  let expectedBuckets=0;
  for(const lang of ["en","uk"])for(const task of generator.TASKS)
    for(const n of generator.PAIRS)for(const label of generator.LABELS[task]){
      const key=[lang,task,n,label].join("/");
      assert(buckets.get(key)===16,"unbalanced class "+key+" got "+buckets.get(key));
      expectedBuckets++;
    }
  pass("each_task_length_language_class_bucket_has_sixteen",buckets.size===expectedBuckets);
  pass("known_targets_remain_determinable_with_multiple_histories",metrics.known_with_multiple_histories>20);
  pass("relation_clues_are_needed_for_each_task",generator.TASKS.every(k=>(metrics.relation_needed_for_determination[k]||0)>0));
  const repeat=generator.data_files(generator.generate());
  pass("deterministic_byte_for_byte_replay",Object.keys(data).every(k=>data[k]===repeat[k]));
  const other=generator.data_files(generator.generate(20261214));
  pass("independent_seed_changes_content",Object.keys(data).some(k=>data[k]!==other[k]));
  // Identity keys and file numbering are independent of answer-specific bucket order.
  pass("ids_do_not_contain_labels",rows.every(row=>!/(?:-red|-blue|-odd|-even|-yes|-no|-unknown)$/.test(row.id)));
  metrics.rows=rows.length;metrics.groups=paired.size;metrics.output_files=Object.fromEntries(
    Object.entries(data).map(([name,raw])=>[name,{rows:raw.split("\n").length-1,characters:raw.length}]));
  return metrics;
}
if(typeof module!=="undefined" && require.main===module) {
  console.log(JSON.stringify(check(require("./generate.cjs")),null,2));
}
