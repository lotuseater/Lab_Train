"use strict";
// Offline source-data validation. Mutations never write the original dataset.
function assert(ok,name){if(!ok)throw Error("PHASE_MATCHED_TEST_FAILED: "+name)}
function tests(text,verify,parse,coefficients){
  let n=0;
  const pass=(ok,name)=>{assert(ok,name);n++};
  const original=text.trimEnd().split("\n").map(JSON.parse);
  const serialize=r=>r.map(x=>JSON.stringify(x)).join("\n")+"\n";
  const clone=()=>JSON.parse(JSON.stringify(original));
  const fails=(name,mutator,expected)=>{
    const x=clone();mutator(x);
    let error="";
    try{verify(serialize(x))}catch(e){error=String(e.message)}
    pass(error.includes(expected),name+": expected "+expected+", got "+error);
  };
  const v=verify(text);
  pass(v.rows===512&&v.matched_sets===64,"source population");
  pass(v.depth3_groups===32&&v.depth5_groups===32,"balanced depths");
  pass(v.changed_chains===64&&v.unchanged_chains===64&&v.changed_chain0===32,"balanced phase roles without metadata");
  pass(v.min_probability_displacement>0&&v.max_probability_displacement<0.01,"strictly sub-cent pairs");
  pass(v.slope_start_only_accuracy.correct===64&&v.slope_start_only_accuracy.total===128,"slope-only matched shortcut");
  pass(v.threshold_at_one_cent.correct===64&&v.threshold_at_one_cent.total===128,"threshold shortcut exactly half");
  pass(v.distinct_slope_start===64,"unique signed slope/start pairs");
  pass(v.higher_shifted_h_rule.correct===31&&v.higher_shifted_h_rule.total===64,"nontrivial conditional-edge heuristic");
  pass(original.every(x=>!Object.hasOwn(x,"label")&&!Object.hasOwn(x,"contrast")&&!Object.hasOwn(x,"phase_role")),"no contrast label metadata");
  pass(parse(original[0].prompt).start===original[0].parameters.start_tenths,"visible numeric prompt binding");
  {
    const a=original[0].parameters.transitions.map(v=>[v.h_tenths,v.l_tenths]);
    const c=coefficients(a);
    pass(c.D===10n**BigInt(a.length),"independent BigInt denominator");
  }
  fails("altered answer",r=>{r[0].answer="0.00"},"incorrect exact probability");
  fails("altered trace",r=>{r[0].worked_response=r[0].worked_response.replace("p1 =","p1_bad =")},"wrong worked fraction");
  fails("changed source key in metadata",r=>{r[0].parameters.transitions[0].h_tenths+=1},"conditional parameter differs");
  fails("modified visible link",r=>{r[0].prompt=r[0].prompt.replace("1) h=","1) H=")},"unexpected depth in visible prompt");
  fails("split switch to evaluation",r=>{r[0].split="eval"},"not a train-only candidate");
  fails("phase role leaked as metadata",r=>{r[0].contrast="changed"},"label leaked as metadata");
  fails("duplicate row ID",r=>{r[1].id=r[0].id},"duplicate row");
  fails("broken source group",r=>{r[0].group="wrong"},"ID/group collision");
  fails("truncated candidate",r=>r.pop(),"expected512rows");
  fails("missing bilingual twin",r=>{r[1].language="en"},"ID/group collision");
  // Swap an entire valid chain between two groups with the same starts/depth
  // but a different signed slope. Every individual record remains arithmetically
  // correct; only the JOINT matched-slope constraint is violated.
  const items=new Map();
  for(const row of original){const a=items.get(row.group)??[];a.push(row);items.set(row.group,a)}
  const groups=[...items.entries()].map(([name,rows])=>{
    const p=rows.find(r=>r.chain===0&&r.start_variant===0&&r.language==="en");
    const q=rows.find(r=>r.chain===0&&r.start_variant===1&&r.language==="en");
    return {name,depth:p.depth,starts:[p.parameters.start_tenths,q.parameters.start_tenths],
      A:coefficients(p.parameters.transitions.map(x=>[x.h_tenths,x.l_tenths])).A};
  });
  let pair;
  for(let i=0;i<groups.length&&!pair;i++)for(let j=i+1;j<groups.length;j++){
    const a=groups[i],b=groups[j];
    if(a.depth===b.depth&&JSON.stringify(a.starts)===JSON.stringify(b.starts)&&a.A!==b.A){
      pair=[a.name,b.name];break;
    }
  }
  pass(!!pair,"compatible distinct-slope mutation fixture");
  fails("individually valid rows but wrong paired slope",r=>{
    for(const row of r)if(row.chain===1&&pair.includes(row.group)){
      const old=row.group,next=old===pair[0]?pair[1]:pair[0];
      row.group=next;row.id=next+row.id.slice(old.length);
    }
  },"slopes not exactly matched");
  // An invalid JSONL line, even if the population length is right, must fail.
  let badJSON=text.replace(/^\{/, "{NOPE ");
  let code="";try{verify(badJSON)}catch(e){code=String(e.message)}
  pass(code.includes("malformed JSONL"),"invalid JSONL refused");
  pass(n===24,"test assertion count");
  return {passed:n,expected:25};
}
const api={tests};
if(typeof module==="object"&&module.exports)module.exports=api;
if(typeof require==="function"&&require.main===module){
  const fs=require("node:fs"),path=require("node:path");
  const source=fs.readFileSync(path.join(__dirname,"train.jsonl"),"utf8"),v=require("./verify.cjs");
  const res=tests(source,v.verify,v.parse,v.coefficients);
  process.stdout.write("phase matched regression: "+res.passed+"/"+res.expected+" PASS\n");
}
