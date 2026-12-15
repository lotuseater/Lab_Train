"use strict";
/* Additive coverage audit for PR34. Keep the original fixture, result and v2
   generator immutable. The old LCG uses its low bit for binary colors, which
   forces alternating latent sequences. This independent check uses high
   bits of xorshift32 instead. No training data or model is modified. */
function legacy(seed) {
  let state=seed>>>0;
  return n=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state%n;};
}
function independent(seed) {
  let x=seed>>>0;
  if(!x)throw Error("zero xorshift seed");
  return n=>{x^=x<<13;x^=x>>>17;x^=x<<5;return Math.floor((x>>>0)/4294967296*n);};
}
function check(ok,msg){if(!ok)throw Error(msg);}
function trial(random,infer,brute) {
  let worlds=0,nonAlternating=0,cases=0;
  const distinct={},labels={};
  for(let n=1;n<=13;n++){
    const unique=new Set();
    for(let rep=0;rep<85;rep++){
      const world=Array.from({length:n},()=>random(2));
      worlds++;
      if(world.some((v,i)=>i>0&&v===world[i-1]))nonAlternating++;
      unique.add(world.join(""));
      const observed=world.map(v=>random(100)<42?v:null),relations=[];
      for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)if(random(100)<20)
        relations.push([i,j,world[i]===world[j]]);
      for(const task of ["first_color","parity","endpoints","majority"]){
        const q={task,pairs:n,observed,relations,query_index:task==="first_color"?random(n):null};
        if(infer){
          const a=infer(q),b=brute(q);
          check(a.answer===b.answer&&a.compatible_histories===b.compatible_histories&&
            JSON.stringify(a.distinct_answers)===JSON.stringify(b.distinct_answers)&&
            JSON.stringify(a.red_count_range)===JSON.stringify(b.red_count_range),
            "independent oracle disagreement n="+n+" rep="+rep+" task="+task);
          labels[a.answer]=(labels[a.answer]||0)+1;
        }
        cases++;
      }
    }
    distinct[n]=unique.size;
  }
  return {worlds,nonAlternating,distinct,labels,cases};
}
function audit(infer,brute){
  const original=trial(legacy(114477),null,null);
  const fresh=trial(independent(246813579),infer,brute);
  check(original.worlds===1105&&original.nonAlternating===0&&original.cases===4420&&
    Object.values(original.distinct).every(n=>n<=2),"legacy RNG census changed");
  check(fresh.worlds===1105&&fresh.nonAlternating===943&&fresh.distinct[6]===44&&
    fresh.distinct[13]===84&&fresh.cases===4420,"independent coverage changed");
  check(Object.values(fresh.labels).reduce((a,b)=>a+b,0)===4420&&fresh.labels.unknown>0,
    "missing oracle comparisons");
  return {scope:"structured exact oracle checks only",original,fresh};
}
module.exports={audit};
if(typeof require!=="undefined"&&require.main===module){
  const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
  for(const [file,pin] of Object.entries({
    "graph_solver.cjs":"9e2f72f6e72e6dca43c3e30f5108bb8a80a3486f",
    "test_graph_solver.cjs":"7ea708c2efb9603209b9a614544b40d4a5512a70"
  })){
    const b=fs.readFileSync(path.join(__dirname,file));
    const actual=crypto.createHash("sha1").update(Buffer.concat([Buffer.from("blob "+b.length+"\0"),b])).digest("hex");
    check(actual===pin,"original source changed "+file);
  }
  console.log(JSON.stringify(audit(require("./graph_solver.cjs").infer,
    require("./test_graph_solver.cjs").brute),null,2));
}
