function derive(inputs){
  const labels={first_color:["red","blue"],parity:["odd","even"],endpoints:["same","different"],majority:["yes","no"]};
  const byGroup=new Map(), summary={groups:0,known:0,unknown:0,known_direct_only:0,known_relations_only:0,known_needs_both:0,known_multiple_histories:0,known_full_clause_count:0,known_min_clause_count:0,prefix_positions:0,strict_prefix_positions:0,strict_prefix_unknown:0,strict_prefix_known:0,known_min_hist:{},by_task:{}};
  function fail(ok,msg){if(!ok)throw Error(msg);}
  function solve(row){
    const n=row.pair_count,{observed,relations,query_index}=row.evidence,task=row.task,expected=row.messages[1].content;
    fail(Number.isInteger(n)&&n>=3&&n<=6&&observed.length===n&&observed.every(x=>x===null||x===0||x===1)&&labels[task],"malformed observation");
    fail(task==="first_color"?Number.isInteger(query_index)&&query_index>=0&&query_index<n:query_index===null,"bad query");
    const clauses=observed.flatMap((v,i)=>v===null?[]:[["observed",i,v]]);
    const seen=new Set();
    for(const r of relations){const [i,j,e]=r;fail(r.length===3&&Number.isInteger(i)&&Number.isInteger(j)&&i>=0&&j<n&&i<j&&typeof e==="boolean"&&!seen.has(i+":"+j),"bad relation");seen.add(i+":"+j);clauses.push(["relation",i,j,e]);}
    const bits=Array.from({length:1<<n},(_,m)=>Array.from({length:n},(_,i)=>(m>>i)&1));
    function answer(b){
      const k=b.reduce((s,x)=>s+x,0);
      return task==="first_color"?(b[query_index]?"red":"blue"):task==="parity"?(k%2?"odd":"even"):task==="endpoints"?(b[0]===b[n-1]?"same":"different"):(k>n/2?"yes":"no");
    }
    function accepts(b,c){return c[0]==="observed"?b[c[1]]===c[2]:(b[c[1]]===b[c[2]])===c[3];}
    const as=bits.map(answer);
    const masks=clauses.map(c=>bits.reduce((m,b,i)=>accepts(b,c)?m|(1n<<BigInt(i)):m,0n));
    const all=(1n<<BigInt(bits.length))-1n;
    const targetMask=as.reduce((m,x,i)=>x===expected?m|(1n<<BigInt(i)):m,0n);
    function state(m){const counts=Object.fromEntries(labels[task].map(x=>[x,0]));for(let i=0;i<bits.length;i++)if(m&(1n<<BigInt(i)))counts[as[i]]++;const candidates=Object.keys(counts).filter(x=>counts[x]);fail(candidates.length>0,"inconsistent");return {worlds:Object.values(counts).reduce((s,x)=>s+x,0),answer:candidates.length===1?candidates[0]:"unknown",answer_counts:counts};}
    const prefix=[state(all)];let m=all;
    for(const cm of masks){m&=cm;prefix.push(state(m));}
    const final=prefix[prefix.length-1];fail(final.answer===expected,"wrong final label "+row.id);
    function subsetState(indices){return state(indices.reduce((s,i)=>s&masks[i],all));}
    const direct=clauses.flatMap((c,i)=>c[0]==="observed"?[i]:[]);
    const rel=clauses.flatMap((c,i)=>c[0]==="relation"?[i]:[]);
    const directOnly=subsetState(direct),relationsOnly=subsetState(rel);
    let minimum=null,witness=null;
    if(expected!=="unknown"){
      // Exact minimum set cover of all worlds yielding a different answer.
      // Full evidence is consistent, so any subset retains at least one world.
      const bad=all^targetMask, eliminations=masks.map(x=>all^x), memo=new Map();
      function choose(remaining){
        if(!remaining)return [];
        if(memo.has(remaining))return memo.get(remaining);
        const bit=remaining&-remaining;
        let best=null;
        for(let i=0;i<eliminations.length;i++)if(eliminations[i]&bit){
          const tail=choose(remaining&~eliminations[i]);
          if(tail!==null&&(best===null||tail.length+1<best.length))best=[i,...tail];
        }
        memo.set(remaining,best);return best;
      }
      witness=choose(bad);fail(witness!==null&&new Set(witness).size===witness.length,"no certificate");
      witness.sort((a,b)=>a-b);minimum=witness.length;
      // Independent direct enumeration checks the witness and every smaller subset.
      function rawAnswer(indices){const answers=new Set();for(const b of bits)if(indices.every(i=>accepts(b,clauses[i])))answers.add(answer(b));return answers.size===1?[...answers][0]:"unknown";}
      fail(rawAnswer(witness)===expected,"bad witness");
      function existsSmaller(k,start,acc){
        if(k===0)return rawAnswer(acc)===expected;
        for(let i=start;i<=clauses.length-k;i++)if(existsSmaller(k-1,i+1,[...acc,i]))return true;
        return false;
      }
      // By monotonicity, excluding size minimum-1 also excludes all smaller sizes.
      fail(minimum===0||!existsSmaller(minimum-1,0,[]),"nonminimum witness");
    }
    // Independently enumerate every prefix and compare complete answer counts.
    for(let k=0;k<prefix.length;k++){
      const counts=Object.fromEntries(labels[task].map(x=>[x,0]));
      for(const b of bits)if(clauses.slice(0,k).every(c=>accepts(b,c)))counts[answer(b)]++;
      fail(JSON.stringify(counts)===JSON.stringify(prefix[k].answer_counts),"prefix mismatch");
      if(k>0){fail(prefix[k].worlds<=prefix[k-1].worlds,"nonmonotone world count");if(prefix[k-1].answer!=="unknown")fail(prefix[k-1].answer===prefix[k].answer,"answer lost");}
    }
    return {clauses,prefix,minimum,witness,direct_only:directOnly,relations_only:relationsOnly,final};
  }
  for(const [name,raw] of Object.entries(inputs))for(const line of raw.trimEnd().split("\n")){
    const row=JSON.parse(line);fail(name==="train-"+row.task+".jsonl"&&["en","uk"].includes(row.language),"bad source");
    const k=row.group_id;let a=byGroup.get(k);if(!a){a=[];byGroup.set(k,a);}a.push(row);
  }
  const records=[];
  for(const [id,rs] of byGroup){
    fail(rs.length===2&&new Set(rs.map(r=>r.language)).size===2,"bad bilingual group");
    const en=rs.find(r=>r.language==="en"),uk=rs.find(r=>r.language==="uk");
    fail(en.task===uk.task&&en.pair_count===uk.pair_count&&en.contrast_id===uk.contrast_id&&JSON.stringify(en.evidence)===JSON.stringify(uk.evidence)&&en.messages[1].content===uk.messages[1].content,"bilingual mismatch");
    const z=solve(en),known=z.final.answer!=="unknown";summary.groups++;summary[known?"known":"unknown"]++;
    const t=summary.by_task[en.task]??(summary.by_task[en.task]={groups:0,known:0,known_direct_only:0,known_relations_only:0,known_needs_both:0,known_min_clause_count:0,known_full_clause_count:0});
    t.groups++;
    if(known){
      t.known++;
      if(z.final.worlds>1)summary.known_multiple_histories++;
      for(const [key,v] of [["known_direct_only",z.direct_only.answer!=="unknown"],["known_relations_only",z.relations_only.answer!=="unknown"],["known_needs_both",z.direct_only.answer==="unknown"&&z.relations_only.answer==="unknown"]])if(v){summary[key]++;t[key]++;}
      summary.known_min_hist[z.minimum]=(summary.known_min_hist[z.minimum]??0)+1;
      summary.known_full_clause_count+=z.clauses.length;t.known_full_clause_count+=z.clauses.length;summary.known_min_clause_count+=z.minimum;t.known_min_clause_count+=z.minimum;
    }
    summary.prefix_positions+=z.prefix.length-1;
    for(const x of z.prefix.slice(1,-1)){summary.strict_prefix_positions++;summary[x.answer==="unknown"?"strict_prefix_unknown":"strict_prefix_known"]++;}
    records.push({group_id:id,source_ids:[en.id,uk.id],task:en.task,contrast_id:en.contrast_id,pair_count:en.pair_count,...z});
  }
  fail(summary.groups===768&&summary.known===512&&summary.unknown===256,"unexpected population");
  records.sort((a,b)=>a.group_id.localeCompare(b.group_id));
  return {summary,records};
}

// Node CLI: read only the four immutable public source files, write JSON to stdout.
import {readFileSync} from "node:fs";
const names=["first_color","parity","endpoints","majority"].map(x=>"train-"+x+".jsonl");
const input=Object.fromEntries(names.map(x=>[x,readFileSync(new URL("./"+x,import.meta.url),"utf8")]));
console.log(JSON.stringify(derive(input)));
