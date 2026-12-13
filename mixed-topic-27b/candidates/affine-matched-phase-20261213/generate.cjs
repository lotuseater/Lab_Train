"use strict";
/* Original synthetic TRAIN candidate, not a sealed evaluation or model result.
 * Two chains in each set share p0 endpoints and exact signed affine slope A but
 * differ in intercept B, flipping whether changing p0 changes rounded output.
 */
const SEED=0x0fa5113,SCHEMA="lab.affine-matched-phase-train.v1";
function random(seed=SEED){
  let s=seed>>>0;
  return n=>{s^=s<<13;s^=s>>>17;s^=s<<5;return (s>>>0)%n};
}
const pool=[];
for(let h=0;h<=10;h++)for(let l=0;l<=10;l++)
  if(Math.abs(h-l)>=3)pool.push([h,l]);
function fraction(start,links){
  let numerator=start,denominator=10;
  for(const [h,l] of links){
    numerator=l*denominator+(h-l)*numerator;
    denominator*=10;
  }
  return {num:numerator,den:denominator,
    rounded:Math.floor((200*numerator+denominator)/(2*denominator))};
}
const printed=x=>String(Math.floor(x/100))+"."+String(x%100).padStart(2,"0");
const outcome=(starts,links)=>starts.map(s=>fraction(s,links).rounded);
const label=(starts,links)=>outcome(starts,links)[0]!==outcome(starts,links)[1];
const slope=links=>links.reduce((a,[h,l])=>a*(h-l),1);
function prompt(lang,starts,links,variant,style){
  const n=links.length,p0=(starts[variant]/10).toFixed(1);
  const intro=lang==="en"?
    [
      "A binary process starts with p0="+p0+" probability of yes. Each edge gives h=P(next=yes|current=yes) and l=P(next=yes|current=no).",
      "An event evolves in a sequence. Its initial yes probability is p0="+p0+". At each link, h is the probability of yes after yes, and l after no.",
      "For a conditional yes/no chain, p0="+p0+". The parameters h and l respectively refer to previous=yes and previous=no."
    ][style]:
    [
      "Бінарний процес починається з імовірністю «так» p0="+p0+". На кожному ребрі h=P(наступне «так»|поточне «так»), l=P(наступне «так»|поточне «ні»).",
      "Подія змінюється в послідовності. Початкова ймовірність «так» p0="+p0+". На кожному переході h задає шанс «так» після «так», а l після «ні».",
      "Для умовного ланцюга «так/ні» початкове p0="+p0+". Параметри h та l стосуються попередніх станів «так» і «ні» відповідно."
    ][style];
  const lines=links.map(([h,l],i)=>(i+1)+") h="+(h/10).toFixed(1)+", l="+(l/10).toFixed(1)).join("\n");
  const question=lang==="en"?
    "Compute the probability of yes after "+n+" links by composing ALL transitions. Display exact intermediate fractions; round the final number to two decimals (ties upward).":
    "Обчисліть імовірність «так» після "+n+" переходів, враховуючи ВСІ переходи. Покажіть точні проміжні дроби й округліть результат до двох знаків (серединні випадки вгору).";
  return intro+"\n"+lines+"\n"+question;
}
function worked(lang,start,links){
  let num=start,den=10;
  const out=[lang==="en"?
    "Use p_next=h*p+l*(1-p), exact rational arithmetic at each link.":
    "Використаємо p_наст=h*p+l*(1-p), точну раціональну арифметику на кожному переході."];
  for(let i=0;i<links.length;i++){
    const [h,l]=links[i],n=l*den+(h-l)*num,d=10*den;
    out.push("p"+(i+1)+" = ("+h+"*"+num+" + "+l+"*("+den+"-"+num+"))/"+d+" = "+n+"/"+d);
    num=n;den=d;
  }
  const cents=Math.floor((200*num+den)/(2*den));
  out.push((lang==="en"?"Answer: ":"Відповідь: ")+printed(cents));
  return out.join("\n");
}
function generate(){
  const rng=random(),records=[],sets=[],used=new Set(),count=32;
  const starts3=[[1,2],[2,3],[3,4],[4,5],[5,6],[6,7],[7,8],[8,9]];
  const starts5=[[1,7],[1,8],[2,8],[2,9],[3,9],[1,9],[2,7],[3,8]];
  for(const n of [3,5]){
    let found=0,attempts=0;
    while(found<count){
      if(++attempts>500000)throw Error("INSUFFICIENT_PHASE_MATCHES n="+n);
      const starts=(n===3?starts3:starts5)[rng(8)].slice();
      const edges=Array.from({length:n},()=>pool[rng(pool.length)].slice());
      const a=slope(edges),delta=Math.abs(a)*(starts[1]-starts[0])/10**(n+1);
      if(delta<=0||delta>=0.01)continue;
      const signature=n+":"+starts.join("-")+":"+a;
      if(used.has(signature))continue; // independent matched slopes across sets
      const initial=label(starts,edges);
      // Shift the offset B while preserving every h-l and hence slope A.
      const alterations=[];
      for(let k=0;k<n-1;k++)for(const shift of [-1,1]){
        const changed=edges.map(pair=>pair.slice());
        changed[k][0]+=shift;changed[k][1]+=shift;
        if(changed[k].some(value=>value<0||value>10))continue;
        if(label(starts,changed)!==initial)alterations.push({edges:changed,k,shift});
      }
      if(!alterations.length)continue;
      const amended=alterations[rng(alterations.length)];
      used.add(signature);
      // Exactly half the groups place the changed chain first, preventing
      // chain index from encoding the answer-change class.
      const wantFirstChanged=found%2===0;
      const pair=initial===wantFirstChanged?
        [edges,amended.edges]:[amended.edges,edges];
      const group="phase-n"+n+"-pair-"+String(found).padStart(3,"0");
      const style=rng(3);
      for(let chain=0;chain<2;chain++)for(let start_variant=0;start_variant<2;start_variant++)
        for(const lang of ["en","uk"]){
          const start=starts[start_variant],links=pair[chain],value=fraction(start,links).rounded;
          records.push({schema:SCHEMA,id:group+"-c"+chain+"-p"+start_variant+"-"+lang,
            group,chain,start_variant,language:lang,depth:n,
            split:"train_candidate",topic:"logic-probability-reasoning",
            parameters:{start_tenths:start,transitions:links.map(([h,l])=>({h_tenths:h,l_tenths:l}))},
            prompt:prompt(lang,starts,links,start_variant,style),
            answer:printed(value),worked_response:worked(lang,start,links),
            author:"program:exact-integer-phase-matching-v1",
            admission:"candidate_not_selected_group_source_and_private_eval_screen_required"});
        }
      sets.push({group,depth:n,starts,delta,integer_slope:a,changed_first:wantFirstChanged,
        modification:{index:amended.k,shift:amended.shift},max_attempt:attempts});
      found++;
    }
  }
  const jsonl=records.map(r=>JSON.stringify(r)).join("\n")+"\n";
  return {jsonl,records,sets,summary:{seed:SEED,groups:sets.length,rows:records.length,
    depth3_groups:sets.filter(s=>s.depth===3).length,depth5_groups:sets.filter(s=>s.depth===5).length,
    changed_first:sets.filter(s=>s.changed_first).length,mean_search_attempts:sets.reduce((a,s)=>a+s.max_attempt,0)/sets.length}};
}
const api={generate,fraction,slope,label,SEED,SCHEMA};
if(typeof module==="object"&&module.exports)module.exports=api;
if(typeof require==="function"&&require.main===module)process.stdout.write(generate().jsonl);
