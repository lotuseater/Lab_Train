"use strict";
// Run: node tools/tests/test_civic_split_leakage.cjs (from any directory).
// Public pinned candidate only; no network, model, evaluator or private input.
function runTests(rows,audit,numeric){
  let checks=0;
  function check(x,msg){if(!x)throw Error(msg);checks++;}
  const r=audit(rows);
  check(r.rows===1536&&r.numerical_signatures===384&&r.semantic_groups===48,"census");
  check(r.row_split.correct===1536&&r.row_split.memo_hits===1532&&r.row_split.memo_correct===1532,"row split lookup");
  check(r.group_split.correct===768&&r.group_split.memo_hits===0,"group split lookup");
  check(r.group_split.per_fold.every(x=>x.group_overlap_rows===0),"no group overlap");
  check(r.row_split.per_fold.every(x=>x.group_overlap_rows===x.rows),"row split overlap");
  check(r.row_split.missing_only_correct===768&&r.group_split.missing_only_correct===768,"missingness-only control");
  check(JSON.stringify(r)===JSON.stringify(audit([...rows].reverse())),"order-independent assignment");
  check(numeric(rows[0].prompt).label===rows[0].answer,"direct numeric oracle");
  const negatives=[
    ["wrong label",x=>{x[0].answer=x[0].answer==="A"?"B":"A";},"numeric label mismatch"],
    ["duplicate",x=>{x[1]={...x[0]};},"invalid or duplicate id"],
    ["numeric range",x=>{x[0].prompt=x[0].prompt.replace(/A: service=\d+/,"A: service=21");},"option out of range"],
    ["wrong group",x=>{x[0].group_id="civic-e2-g999";},"invalid or duplicate id"],
    ["incomplete",x=>{x.pop();},"expected 1536 rows"],
    ["changed domain",x=>{x[0].prompt=x[0].prompt.replace("0 to 20","0 to 21");},"unexpected domain or task"],
    ["changed task",x=>{x[0].prompt=x[0].prompt.replace("Which option is higher","Which option is lower");},"unexpected domain or task"],
    ["cross-group signature",x=>{
      const a=x[0],q=a.prompt.split("\n"),used=new Set(x.map(y=>y.prompt));
      let found=false;
      for(const b of x){
        if(b.group_id===a.group_id||b.variant!==a.variant||b.language!==a.language||b.nuisance!==a.nuisance)continue;
        const p=b.prompt.split("\n");
        p[1]=q[1];p[2]=q[2];p[3]=q[3];
        const next=p.join("\n");
        if(used.has(next))continue;
        b.prompt=next;b.answer=a.answer;found=true;break;
      }
      if(!found)throw Error("no cross-group fixture");
    },"numeric signature crosses group/variant/label"]
  ];
  for(const [name,mutate,expected] of negatives){
    const v=rows.map(x=>({...x}));mutate(v);
    let message=null;
    try{audit(v);}catch(e){message=e.message;}
    check(message!==null&&message.includes(expected),name+": wrong failure "+message);
  }
  return {checks,negative_cases:negatives.length,report:r};
}
module.exports={runTests};
if(typeof require==="function"&&require.main===module){
  const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
  const dir=path.resolve(__dirname,"../../mixed-topic-27b/candidates/fictional-civic-counterfactual-v2-20261213");
  const p=path.join(dir,"train-candidates.jsonl");
  const manifest=JSON.parse(fs.readFileSync(path.join(dir,"manifest.json"),"utf8"));
  const spec=manifest.files.find(x=>x.path==="train-candidates.jsonl");
  const raw=fs.readFileSync(p);
  if(!spec||raw.length!==spec.bytes||crypto.createHash("sha256").update(raw).digest("hex")!==spec.sha256)throw Error("candidate file identity mismatch");
  const rows=raw.toString("utf8").trimEnd().split("\n").map(JSON.parse);
  const {audit,numeric}=require("../audit_civic_split_leakage.cjs");
  console.log(JSON.stringify(runTests(rows,audit,numeric),null,2));
}
