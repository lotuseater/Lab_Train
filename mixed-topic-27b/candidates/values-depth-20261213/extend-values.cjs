"use strict";
// Add only new authored cases to the exact previously reviewed Values selection.
// No dataset, native training pack or original input is modified.
const norm=s=>s.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();
function extend(policy,parent,sources,additions){
 const fail=m=>{throw Error(m)},e=policy.expected;
 const pc=policy.parent;
 if(parent.length!==pc.rows||new Set(parent.map(r=>r.case_id)).size!==pc.cases)fail("parent cardinality");
 if(additions.length!==e.new_rows||new Set(additions.map(r=>r.case_id)).size!==e.new_cases)fail("new cardinality");
 const valid=r=>r.topic==="values"&&["en","uk"].includes(r.language)&&typeof r.prompt==="string"&&r.prompt.trim()&&typeof r.answer==="string"&&r.answer.trim()&&typeof r.group_id==="string"&&r.group_id&&r.admission==="candidate_not_admitted"&&r.origin!=="generated_condition"&&Array.isArray(r.source_refs);
 for(const r of [...parent,...additions]){
  if(!valid(r))fail("invalid row "+r.id);
  for(const s of r.source_refs)if(!sources[s])fail("unknown source "+s);
  if(r.kind==="factual"&&!r.source_refs.length)fail("unsourced fact "+r.id);
 }
 for(const r of additions){
  if(r.schema!=="lab.values-depth.v1"||r.origin!=="independently_authored"||r.paraphrase_id!==1||r.kind!=="scenario"||r.source_refs.length)fail("invalid addition "+r.id);
  if(r.original_group_id&&r.original_group_id!==r.group_id)fail("unexpected new group alias "+r.id);
 }
 const priorIds=new Set(parent.map(r=>r.id)),priorCases=new Set(parent.map(r=>r.case_id)),priorGroups=new Set(parent.flatMap(r=>[r.group_id,r.original_group_id]));
 if(additions.some(r=>priorIds.has(r.id)||priorCases.has(r.case_id)||priorGroups.has(r.group_id)))fail("new identity collides with parent");
 const uf=new Map(),nodes=new Set();
 function find(s){if(!uf.has(s))uf.set(s,s);if(uf.get(s)!==s)uf.set(s,find(uf.get(s)));return uf.get(s);}
 function join(a,b){a=find(a);b=find(b);if(a!==b)uf.set(a<b?b:a,a<b?a:b);}
 for(const r of parent){
  if(!r.original_group_id)fail("missing parent group lineage "+r.id);
  nodes.add(r.group_id);nodes.add(r.original_group_id);join(r.group_id,r.original_group_id);
 }
 for(const r of additions){nodes.add(r.group_id);find(r.group_id);}
 for(const l of policy.co_split_links){
  if(!Array.isArray(l)||l.length<2||l.some(id=>!nodes.has(id)))fail("invalid co-split link "+JSON.stringify(l));
  for(const id of l.slice(1))join(l[0],id);
 }
 const rows=[...parent,...additions].map(r=>({...r,original_group_id:r.original_group_id||r.group_id,group_id:find(r.original_group_id||r.group_id),selection_revision:"values-depth-20261213"}));
 const pairs=new Map();
 for(const r of rows){if(!pairs.has(r.case_id))pairs.set(r.case_id,[]);pairs.get(r.case_id).push(r);}
 for(const [id,rs] of pairs)if(rs.length!==2||new Set(rs.map(r=>r.language)).size!==2||new Set(rs.map(r=>r.group_id)).size!==1||new Set(rs.map(r=>r.subtopic)).size!==1)fail("invalid bilingual pair "+id);
 if(rows.length!==e.output_rows||pairs.size!==e.output_cases||new Set(rows.map(r=>r.id)).size!==rows.length||new Set(rows.map(r=>norm(r.prompt))).size!==rows.length)fail("output count or duplicate");
 const word=s=>s.toLowerCase().normalize("NFKC").match(/[\p{L}\p{N}]+/gu)||[];
 const grams=s=>{const w=word(s);return new Set(w.slice(0,-2).map((_,i)=>w.slice(i,i+3).join(" ")));};
 const jac=(a,b)=>{let n=0;for(const g of a)if(b.has(g))n++;return n/(a.size+b.size-n||1);};
 const nearest={};
 for(const lang of ["en","uk"]){
  const a=parent.filter(r=>r.language===lang).map(r=>({id:r.case_id,g:grams(r.prompt)}));
  const b=additions.filter(r=>r.language===lang).map(r=>({id:r.case_id,g:grams(r.prompt)}));
  let best={similarity:-1};for(const x of b)for(const y of a){const s=jac(x.g,y.g);if(s>best.similarity)best={similarity:s,new_case:x.id,prior_case:y.id};}
  nearest[lang]=best;
 }
 const count=(a,k)=>Object.fromEntries([...new Set(a.map(r=>r[k]))].sort().map(x=>[x,a.filter(r=>r[k]===x).length]));
 const audit={parent_rows:parent.length,parent_cases:pc.cases,new_rows:additions.length,new_cases:e.new_cases,output_rows:rows.length,output_cases:pairs.size,output_groups:new Set(rows.map(r=>r.group_id)).size,normalized_unique_prompts:rows.length,factual_cases:new Set(rows.filter(r=>r.kind==="factual").map(r=>r.case_id)).size,generated_rows:0,source_refs_resolved:true,nearest_word_trigram_jaccard:nearest,new_cases_by_subtopic:count(additions.filter(r=>r.language==="en"),"subtopic"),output_cases_by_subtopic:count(rows.filter(r=>r.language==="en"),"subtopic"),new_cases_by_section:count(additions.filter(r=>r.language==="en"),"section"),admission:"candidate_not_admitted"};
 return {rows,sources,audit};
}
function arithmetic(s){
 // Small expression parser, no execution of code in answer text.
 const raw=s.replace(/×/g,"*").replace(/÷/g,"/").replace(/−/g,"-").replace(/\s+/g,"");
 const ts=raw.match(/\d+|[()+*/-]/g)||[];
 if(ts.join("")!==raw)throw Error("invalid arithmetic");
 let i=0;
 function atom(){const t=ts[i++];if(t==="("){const v=expr();if(ts[i++]!==")")throw Error("parenthesis");return v;}if(!/^\d+$/.test(t||""))throw Error("number");return +t;}
 function term(){let v=atom();while(ts[i]==="*"||ts[i]==="/"){const op=ts[i++],q=atom();if(op==="/"&&q===0)throw Error("division by zero");v=op==="*"?v*q:v/q;}return v;}
 function expr(){let v=term();while(ts[i]==="+"||ts[i]==="-"){const op=ts[i++],q=term();v=op==="+"?v+q:v-q;}return v;}
 const value=expr();if(i!==ts.length)throw Error("trailing arithmetic");
 return {value,numbers:ts.filter(t=>/^\d+$/.test(t)).map(Number).sort((a,b)=>a-b)};
}
function gameCheck(){
 // Board indexed row-major 0..8. White moves first; at most six half-moves.
 const adjacent=i=>[i-3,i+3,i-1,i+1].filter(j=>j>=0&&j<9&&(Math.abs(j-i)===3||Math.floor(j/3)===Math.floor(i/3)));
 const aligned=(a,b,d)=>(Math.floor(a/3)===Math.floor(b/3)&&a+b===2*d&&Math.abs(a-b)===2)||(a%3===b%3&&a+b===2*d&&Math.abs(a-b)===6);
 const memo=new Map();
 const moves=(a,b,d,t)=>t===0?[...adjacent(a).filter(j=>j!==b&&j!==d).map(j=>[j,b,d]),...adjacent(b).filter(j=>j!==a&&j!==d).map(j=>[a,j,d])]:adjacent(d).filter(j=>j!==a&&j!==b).map(j=>[a,b,j]);
 function solve(a,b,d,t,left){
  if(a>b)[a,b]=[b,a];if(aligned(a,b,d))return true;if(!left)return false;
  const key=[a,b,d,t,left].join(",");if(memo.has(key))return memo.get(key);
  const m=moves(a,b,d,t);const res=!m.length?solve(a,b,d,1-t,left-1):t===0?m.some(x=>solve(...x,1,left-1)):m.every(x=>solve(...x,0,left-1));
  memo.set(key,res);return res;
 }
 const first=moves(0,1,3,0).map(position=>({position,white_can_force_win:solve(...position,1,5)}));
 return {initial:[0,1,3],rounds:3,first_moves:first,states:memo.size,choice_matters:first.some(x=>x.white_can_force_win)&&first.some(x=>!x.white_can_force_win)};
}
function verify(policy,parent,sources,additions){
 const a=extend(policy,parent,sources,additions),b=extend(policy,parent,sources,additions);
 if(JSON.stringify(a)!==JSON.stringify(b))throw Error("non-deterministic extension");
 const row=(id,language="en")=>a.rows.find(r=>r.case_id==="vp26x-"+id&&r.language===language);
 const checks={};
 const check=(k,v)=>checks[k]=Boolean(v);
 const game=gameCheck();
 check("game_has_two_different_forced_outcomes",game.choice_matters&&game.first_moves.some(x=>x.position.join(",")==="0,4,3"&&x.white_can_force_win)&&game.first_moves.some(x=>x.position.join(",")==="0,2,3"&&!x.white_can_force_win)&&row("creative-constraint").answer.includes("three full rounds"));
 for(const lang of ["en","uk"]){
  const ls=row("creative-constraint-number",lang).answer.split("\n");
  check("three_valid_24_expressions_"+lang,ls.length===3&&new Set(ls).size===3&&ls.every(l=>{const [left,right]=l.split("=");const v=arithmetic(left);return +right.trim()===24&&v.value===24&&v.numbers.join(",")==="1,2,3,4";}));
  const rhythm=row("creative-music-constraint",lang).answer.split("\n");
  check("four_bars_eight_positions_"+lang,rhythm.length===4&&rhythm.every(l=>/^[1-4]: [C.]( [C.]){7}$/.test(l)));
 }
 check("fence_split",240/2+60===180&&240/2===120&&row("repair-payment").answer.includes("€180"));
 check("error_rate",10/100===0.1&&12/300===0.04&&row("data-denominator").answer.includes("six percentage points"));
 check("expected_benefit",0.9*20===18&&0.5*30===15&&row("prioritize-expected").answer.includes("choose A"));
 check("budget",8*3+5===29&&30-29===1&&row("ai-initiative-limited").answer.includes("€1"));
 check("course_denominators",45/60===0.75&&row("truth-grant-outcome").answer.includes("75%"));
 check("missing_baseline",36/40===0.9&&row("ai-missing-baseline").answer.includes("cannot be calculated"));
 check("missing_data_not_zero",row("truth-unknown-not-negative").answer.includes("unknown, not zero"));
 check("non_sycophancy",18*12===216&&row("ai-no-sycophancy").answer.includes("216, not 226"));
 check("appreciation_after_real_help",row("goodness-real-choice").answer.startsWith("No.")&&row("goodness-real-choice").group_id===a.rows.find(r=>r.case_id==="vp26f-new-numbers-real-impact").group_id);
 check("all_parent_pairs_retained",parent.every(r=>a.rows.some(q=>q.id===r.id&&q.prompt===r.prompt&&q.answer===r.answer)));
 const neg={};const clone=x=>JSON.parse(JSON.stringify(x));
 const tests=[
  ["missing_new_pair",()=>extend(policy,parent,sources,additions.slice(2))],
  ["duplicate_prompt",()=>{const x=clone(additions);x[0].prompt=parent[0].prompt;return extend(policy,parent,sources,x);}],
  ["repeated_language",()=>{const x=clone(additions);x[1].language=x[0].language;return extend(policy,parent,sources,x);}],
  ["bad_group_link",()=>{const p=clone(policy);p.co_split_links.push(["vp26x-repair-payment","unknown"]);return extend(p,parent,sources,additions);}],
  ["wrong_topic",()=>{const x=clone(additions);x[0].topic="politics";return extend(policy,parent,sources,x);}],
  ["unresolved_source",()=>{const x=clone(parent);x[0].source_refs=["missing"];return extend(policy,x,sources,additions);}],
  ["generated_origin",()=>{const x=clone(additions);x[0].origin="generated_condition";return extend(policy,parent,sources,x);}],
  ["parent_case_collision",()=>{const x=clone(additions);x[0].case_id=parent[0].case_id;return extend(policy,parent,sources,x);}],
  ["wrong_parent_count",()=>extend(policy,parent.slice(2),sources,additions)]
 ];
 for(const [k,f] of tests){try{f();neg[k]="FAIL accepted"}catch(e){neg[k]="PASS rejected: "+e.message;}}
 if(Object.values(checks).some(x=>!x)||Object.values(neg).some(x=>!x.startsWith("PASS")))throw Error("verification failure "+JSON.stringify({checks,neg}));
 return {audit:a.audit,checks,negative:neg,game,deterministic:true};
}
if(typeof module!=="undefined")module.exports={extend,verify,arithmetic,gameCheck};
if(typeof require!=="undefined"&&require.main===module){
 const fs=require("fs"),path=require("path"),crypto=require("crypto");
 const policy=JSON.parse(fs.readFileSync(path.join(__dirname,"depth-policy.json"),"utf8"));
 const verifyOnly=process.argv[2]==="--verify",parentDir=process.argv[verifyOnly?3:2],outputDir=process.argv[3];
 if(!parentDir||(!verifyOnly&&(!outputDir||fs.existsSync(outputDir))))throw Error("Usage: node extend-values.cjs --verify PARENT_DIR | PARENT_DIR NEW_OUTPUT_DIR");
 const read=(p,sha)=>{const b=fs.readFileSync(p);const h=crypto.createHash("sha1").update(Buffer.from("blob "+b.length+"\0")).update(b).digest("hex");if(h!==sha)throw Error("Git blob mismatch "+p);return b.toString("utf8");};
 const parse=s=>s.trimEnd().split("\n").map(JSON.parse);
 const parent=parse(read(path.join(parentDir,"values.jsonl"),policy.parent.values_jsonl_git_blob_sha1));
 const sources=JSON.parse(read(path.join(parentDir,"sources.json"),policy.parent.sources_json_git_blob_sha1));
 const additions=policy.inputs.flatMap(p=>{const a=parse(read(path.join(__dirname,p.path),p.git_blob_sha1));if(a.length!==p.rows)throw Error("shard row count");return a;});
 const evidence=verify(policy,parent,sources,additions);
 if(verifyOnly){console.log(JSON.stringify(evidence,null,2));process.exit(0);}
 const a=extend(policy,parent,sources,additions);
 const data=a.rows.map(r=>JSON.stringify(r)).join("\n")+"\n",src=JSON.stringify(a.sources,null,2)+"\n";
 const sha=s=>crypto.createHash("sha256").update(s).digest("hex");
 fs.mkdirSync(outputDir);
 fs.writeFileSync(path.join(outputDir,"values.jsonl"),data,{flag:"wx"});
 fs.writeFileSync(path.join(outputDir,"sources.json"),src,{flag:"wx"});
 fs.writeFileSync(path.join(outputDir,"audit.json"),JSON.stringify({...evidence,values_sha256:sha(data),sources_sha256:sha(src)},null,2)+"\n",{flag:"wx"});
 console.log(JSON.stringify(evidence,null,2));
}
