"use strict";
/* Independent correctness and cost tests for a read-only XOR graph reference.
   Standalone: node test_graph_solver.cjs
   No files changed, model/heldout accessed, network or native Lab jobs.
*/
function rng(seed) {
  let state=seed>>>0;
  return n=>{
    state=(Math.imul(state,1664525)+1013904223)>>>0;
    return state%n;
  };
}
function assert(condition,message) {if(!condition)throw new Error(message);}
function brute(s) {
  const n=s.pairs;
  assert(n<=13, "brute oracle is deliberately bounded");
  const values=new Set(),redCounts=[];
  let compatible=0;
  for(let mask=0;mask<2**n;mask++){
    let good=true,bits=Array.from({length:n},(_,i)=>(mask>>>i)&1);
    for(let i=0;i<n;i++)if(s.observed[i]!==null&&bits[i]!==s.observed[i]){good=false;break;}
    if(!good)continue;
    for(const [i,j,equal]of s.relations)if((bits[i]===bits[j])!==equal){good=false;break;}
    if(!good)continue;
    compatible++;
    const reds=bits.reduce((a,b)=>a+b,0);redCounts.push(reds);
    let ans;
    if(s.task==="first_color")ans=bits[s.query_index]?"red":"blue";
    else if(s.task==="parity")ans=reds%2?"odd":"even";
    else if(s.task==="endpoints")ans=bits[0]===bits[n-1]?"same":"different";
    else if(s.task==="majority")ans=reds>n/2?"yes":"no";
    else throw Error("unknown task");
    values.add(ans);
  }
  if(!compatible)throw Error("INCONSISTENT");
  return {
    answer:values.size===1?[...values][0]:"unknown",
    compatible_histories:compatible,
    distinct_answers:[...values].sort(),
    red_count_range:[Math.min(...redCounts),Math.max(...redCounts)]
  };
}
function test(infer,v2Generator){
  const results=[],p=(name,ok)=>{assert(ok,name);results.push(name);};
  const source=v2Generator.generate(20261213);
  let groups=0,mis=0;
  for(const task of v2Generator.TASKS)
   for(const row of source.byTask[task].filter(x=>x.language==="en")){
    const s={task:row.task,pairs:row.pair_count,...row.evidence};
    const a=infer(s),b=brute(s);groups++;
    if(a.answer!==b.answer || a.compatible_histories!==b.compatible_histories ||
       JSON.stringify(a.distinct_answers)!==JSON.stringify(b.distinct_answers) ||
       JSON.stringify(a.red_count_range)!==JSON.stringify(b.red_count_range)) mis++;
   }
  p("all_768_pinned_v2_groups_match_independent_enumeration",groups===768&&mis===0);
  const random=rng(114477);
  let cases=0,labels={known:0,unknown:0},minPairs=Infinity,maxPairs=0;
  for(let n=1;n<=13;n++)for(let rep=0;rep<85;rep++){
    let world=Array.from({length:n},()=>random(2));
    const observed=world.map(v=>random(100)<42?v:null),relations=[];
    for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)if(random(100)<20)
      relations.push([i,j,world[i]===world[j]]);
    const tasks=["first_color","parity","endpoints","majority"];
    for(const task of tasks){
      const s={task,pairs:n,observed,relations,query_index:task==="first_color"?random(n):null};
      const a=infer(s),b=brute(s);
      assert(a.answer===b.answer&&a.compatible_histories===b.compatible_histories&&
       JSON.stringify(a.distinct_answers)===JSON.stringify(b.distinct_answers)&&
       JSON.stringify(a.red_count_range)===JSON.stringify(b.red_count_range),
       "random oracle mismatch n="+n+" rep="+rep+" task="+task);
      cases++;labels[a.answer==="unknown"?"unknown":"known"]++;
      minPairs=Math.min(minPairs,n);maxPairs=Math.max(maxPairs,n);
    }
  }
  p("4420_independently_randomized_case_predicates",cases===4420);
  p("random_inputs_cover_unknown_and_known",labels.unknown>0&&labels.known>0&&minPairs===1&&maxPairs===13);
  function throws(s,msg){
    try{infer(s);throw Error("ACCEPTED_INVALID");}
    catch(e){assert(e.message===msg,"wrong refusal "+e.message+" expected "+msg);}
  }
  throws({task:"parity",pairs:3,observed:[0,0,0],relations:[[0,1,false]],query_index:null},"CONTRADICTORY_OBSERVATIONS");
  throws({task:"parity",pairs:3,observed:[null,null,null],
    relations:[[0,1,false],[1,2,false],[0,2,false]],query_index:null},"CONTRADICTORY_RELATIONS");
  throws({task:"majority",pairs:2,observed:[null,null],relations:[[0,0,true]],query_index:null},"MALFORMED_RELATION");
  throws({task:"first_color",pairs:3,observed:[null,null,null],relations:[],query_index:null},"INVALID_QUERY");
  throws({task:"parity",pairs:3,observed:[null,2,null],relations:[],query_index:null},"INVALID_OBSERVATION_VALUE");
  throws({task:"parity",pairs:0,observed:[],relations:[],query_index:null},"INTERVALS_OUT_OF_RANGE");
  p("six_fail_closed_invalid_and_inconsistent_graphs",true);
  // Three algebraic edge cases which naive count/missingness heuristics miss.
  let a=infer({task:"parity",pairs:4,observed:[null,null,null,null],relations:[[0,1,true],[2,3,true]],query_index:null});
  p("even_sized_unanchored_components_fix_parity",a.answer==="even"&&a.compatible_histories===4);
  a=infer({task:"endpoints",pairs:3,observed:[null,null,null],relations:[[0,2,false]],query_index:null});
  p("unobserved_but_connected_endpoints_fixed",a.answer==="different"&&a.free_components===2);
  a=infer({task:"majority",pairs:4,observed:[1,null,null,1],relations:[[1,2,true]],query_index:null});
  p("majority_minmax_detects_unknown",a.answer==="unknown"&&JSON.stringify(a.red_count_range)==="[2,4]");
  const n=100000,values=new Array(n).fill(null);
  const links=Array.from({length:n-1},(_,i)=>[i,i+1,true]);
  const start=Date.now();
  const large=infer({task:"parity",pairs:n,observed:values,relations:links,query_index:null});
  const long_ms=Date.now()-start;
  p("100k_equal_chain_remains_exact_without_enumeration",large.answer==="even"&&large.free_components===1&&large.compatible_histories===2&&
    JSON.stringify(large.red_count_range)==="[0,100000]");
  const start2=Date.now();
  const independent=infer({task:"parity",pairs:n,observed:values,relations:[],query_index:null});
  const disconnected_ms=Date.now()-start2;
  p("100k_independent_events_abstain_with_count_exponent",independent.answer==="unknown"&&independent.free_components===100000&&
    independent.compatible_histories===null&&independent.compatible_histories_power_of_two===100000);
  p("input_not_modified",values.every(v=>v===null)&&links[0][0]===0&&links[n-2][1]===n-1);
  return {pass:results.length,checks:results,v2_groups:groups,random_cases:cases,label_cases:labels,
          adversarial_100k_chain_ms:long_ms,adversarial_100k_independent_ms:disconnected_ms};
}
if(typeof module!=="undefined")module.exports={test,brute};
if(typeof require!=="undefined"&&typeof module!=="undefined"&&require.main===module){
 const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
 const dir=path.resolve(__dirname,"../temporal-evidence-constraints-v2-20261213");
 const source=fs.readFileSync(path.join(dir,"generate.cjs"));
 const gitblob=crypto.createHash("sha1")
   .update(Buffer.concat([Buffer.from("blob "+source.length+" "),Buffer.from([0]),source])).digest("hex");
 if(gitblob!=="61fbef70dd20a57854f3ec359bcc64e8847425c0")
   throw Error("PINNED_V2_GENERATOR_CHANGED");
 const v2=require(path.join(dir,"generate.cjs"));
 const generated=v2.data_files(v2.generate());
 const expected={
   "train-first_color.jsonl":"44d1fc0d1e0e46f7256868f59495cdaea38b00e0",
   "train-parity.jsonl":"d2d578b4768885453712b11192aeed24df93a081",
   "train-endpoints.jsonl":"bce8797c57a5b2be4a0616a447691423ae953d14",
   "train-majority.jsonl":"175969d0a6fc87db24fdd61edb01f363a35b6e58"
 };
 for(const [name,pin]of Object.entries(expected)){
   const bytes=fs.readFileSync(path.join(dir,name));
   const sha=crypto.createHash("sha1")
     .update(Buffer.concat([Buffer.from("blob "+bytes.length+" "),Buffer.from([0]),bytes])).digest("hex");
   if(sha!==pin||bytes.toString("utf8")!==generated[name])
     throw Error("PINNED_V2_DATA_CHANGED "+name);
 }
 const infer=require("./graph_solver.cjs").infer;
 console.log(JSON.stringify(test(infer,v2),null,2));
}
