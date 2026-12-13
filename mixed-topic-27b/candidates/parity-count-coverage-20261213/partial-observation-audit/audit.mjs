// Read-only public candidate audit. No private evaluation or training.
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
function analyze(rows1,rows2){
  let checks=0;
  const check=(b,m)=>{checks++;if(!b)throw Error(m)};
  const close=(a,b,t=1e-12)=>Math.abs(a-b)<t;
  const comb=(n,k)=>{
    if(!Number.isInteger(n)||!Number.isInteger(k)||k<0||k>n)return 0;
    k=Math.min(k,n-k);let c=1;for(let i=1;i<=k;i++)c=c*(n-i+1)/i;return Math.round(c);
  };
  function prior(rows,expected){
    const ids=new Set(),byBits=new Map();
    for(const r of rows){
      check(typeof r.bits==="string"&&/^[01]+$/.test(r.bits)&&r.bits.length<=38,"bits");
      check(!ids.has(r.id),"duplicate ID");ids.add(r.id);
      check(["en","uk"].includes(r.lang)&&r.split==="train"&&r.admission==="candidate_not_admitted","candidate schema");
      const n=r.bits.length,k=[...r.bits].reduce((a,x)=>a+(x==="1"),0);
      check(r.count===k&&r.parity===(k%2?"odd":"even"),"count/parity");
      const prompt=r.lang==="en"?`Binary string: ${r.bits}\nIs the number of ones even or odd?`:`Двійковий рядок: ${r.bits}\nКількість одиниць парна чи непарна?`;
      const answer=r.lang==="en"?(k%2?"odd":"even"):(k%2?"непарна":"парна");
      check(r.prompt===prompt&&r.answer===answer,"text binding");
      if(!byBits.has(r.bits))byBits.set(r.bits,new Map());
      const b=byBits.get(r.bits);check(!b.has(r.lang),"duplicated translation");b.set(r.lang,r.group_id);
    }
    check(byBits.size===expected&&rows.length===2*expected,"population");
    const counts=new Map();
    for(const [s,ls] of byBits){
      check(ls.size===2&&ls.get("en")===ls.get("uk"),"translation binding");
      const n=s.length,k=s.replaceAll("0","").length;
      if(!counts.has(n))counts.set(n,Array(n+1).fill(0));counts.get(n)[k]++;
    }
    return {counts,bits:new Set(byBits.keys())};
  }
  function bayes(p,m){
    const n=p.length-1,N=comb(n,m);
    const j=Array.from({length:m+1},()=>[0,0]);
    for(let k=0;k<=n;k++)for(let s=0;s<=m;s++)j[s][k%2]+=p[k]*comb(k,s)*comb(n-k,m-s)/N;
    const total=j.reduce((t,[a,b])=>t+a+b,0);
    check(close(total,1),"joint normalization");
    return j.reduce((t,[a,b])=>t+Math.max(a,b),0);
  }
  function enumerated(p,m){
    const n=p.length-1,table=new Map();
    for(let x=0;x<2**n;x++){
      const bits=x.toString(2).padStart(n,"0"),k=bits.replaceAll("0","").length,key=bits.slice(0,m);
      if(!table.has(key))table.set(key,[0,0]);table.get(key)[k%2]+=p[k]/comb(n,k);
    }
    return [...table.values()].reduce((s,a)=>s+Math.max(...a),0);
  }
  let reference=0;
  for(let n=2;n<=8;n++){
    for(const weights of [Array.from({length:n+1},(_,k)=>comb(n,k)),Array.from({length:n+1},(_,k)=>k+1),Array.from({length:n+1},(_,k)=>k%3===0?5:1)]){
      const sum=weights.reduce((a,b)=>a+b),p=weights.map(w=>w/sum);
      for(let m=0;m<=n;m++){check(close(bayes(p,m),enumerated(p,m)),"exhaustive parity control");reference++}
    }
  }
  const a=prior(rows1,384),b=prior(rows2,360),lengths=[...a.counts.keys()].sort((x,y)=>x-y);
  check(JSON.stringify(lengths)===JSON.stringify([...b.counts.keys()].sort((x,y)=>x-y)),"lengths");
  for(const s of a.bits)check(!b.bits.has(s),"old exact string overlap");
  function measure(counts,n){
    const N=counts.reduce((x,y)=>x+y),p=counts.map(c=>c/N),target=counts.map((_,k)=>comb(n,k)/2**n);
    const missing=target.reduce((s,t,k)=>s+(p[k]===0?t:0),0),supportMass=1-missing;
    const essTruncated=1/p.reduce((s,x,k)=>s+(x?(target[k]/supportMass)**2/x:0),0);
    const priorEven=p.reduce((s,x,k)=>s+(k%2===0?x:0),0);
    check(close(priorEven,.5),"label balance");
    const accuracies=Array.from({length:n+1},(_,m)=>bayes(p,m));
    for(let m=0;m<n;m++){check(accuracies[m+1]+1e-12>=accuracies[m],"observation monotonic");check(close(bayes(target,m),.5),"fair-bit omitted information")}
    check(close(accuracies[0],.5)&&close(accuracies[n],1),"boundary accuracy");
    return {n,unique_strings:N,observed_count_classes:counts.filter(x=>x>0).length,count_histogram:counts,missing_fair_bit_probability:missing,can_match_full_fair_bit_count_marginal:counts.every(c=>c>0),reweight_ess_fraction_on_supported_fair_prior:essTruncated,max_normalized_weight_on_supported_fair_prior:Math.max(...p.map((x,k)=>x?target[k]/supportMass/x:0)),bayes_accuracy_by_observed_bits:accuracies,half_bits_accuracy:accuracies[Math.floor(n/2)],all_but_one_accuracy:accuracies[n-1]};
  }
  const old=lengths.map(n=>measure(a.counts.get(n),n)),fresh=lengths.map(n=>measure(b.counts.get(n),n));
  function summary(x){
    const mean=k=>x.reduce((s,r)=>s+r[k],0)/x.length;
    return {equal_length_mean_half_bits_accuracy:mean("half_bits_accuracy"),equal_length_mean_all_but_one_accuracy:mean("all_but_one_accuracy"),equal_length_mean_missing_fair_bit_probability:mean("missing_fair_bit_probability"),equal_length_mean_reweight_ess_fraction_on_supported_fair_prior:mean("reweight_ess_fraction_on_supported_fair_prior"),max_normalized_weight:Math.max(...x.map(r=>r.max_normalized_weight_on_supported_fair_prior))};
  }
  return {checks,exhaustive_formula_controls:reference,old,complete:fresh,summary:{old:summary(old),complete:summary(fresh),natural_fair_bits:{any_proper_subset_accuracy:.5,complete_accuracy:1}}};
}
const [p1,p2]=process.argv.slice(2);if(!p1||!p2||process.argv.length!==4)throw Error("usage: node audit.mjs PR5_JSONL PR29_JSONL");
function load(p,expected){const b=readFileSync(p);if(createHash("sha256").update(b).digest("hex")!==expected)throw Error("input SHA256 mismatch");return b.toString("utf8").trimEnd().split("\n").map(JSON.parse)}
const r=analyze(load(p1,"b15f38fdefccad56b995e46f77f847c8dd0857b9db67dac9f1f4bf0f5e5dc96d"),load(p2,"0cc30cba6e5fc18a1ae5f6cb6b10600b2047e51894ef2b3001c6d82718d863d5"));console.log(JSON.stringify(r,null,2));
