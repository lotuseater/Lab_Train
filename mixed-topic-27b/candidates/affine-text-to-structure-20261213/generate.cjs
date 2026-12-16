"use strict";
// Deterministic, original training-candidate examples. No evaluation-panel source is read.
// The recurrence is exact integer arithmetic: P(next=1)=h*P(current=1)+l*(1-P(current=1)).
const SCHEMA="lab.affine-text-train-candidate.v1",SEED=0x2af1213;
function random(seed=SEED){
  let state=seed>>>0;
  return n=>{state^=state<<13;state^=state>>>17;state^=state<<5;return (state>>>0)%n;};
}
function step(num,den,h,l){return [l*den+(h-l)*num,den*10];}
function finalFraction(start,links){
  let num=start,den=10;
  for(const [h,l] of links)[num,den]=step(num,den,h,l);
  return [num,den];
}
function fixedTwo(num,den){
  const cents=Math.floor((200*num+den)/(2*den)); // exact half-up, no floating-point tie
  return String(Math.floor(cents/100))+"."+String(cents%100).padStart(2,"0");
}
function prompt(lang,start,links,style){
  const depth=links.length,shown=x=>(x/10).toFixed(1);
  const intro=lang==="en"?
    (style===0?"A binary event starts with probability P(X0=1)="+shown(start)+". For transition i, h=P(Xi=1 | X(i-1)=1) and l=P(Xi=1 | X(i-1)=0).":
      "A yes/no process has initial yes probability "+shown(start)+". At each step, h is the chance of next=yes after current=yes; l is the chance of next=yes after current=no."):
    (style===0?"Бінарна подія має початкову ймовірність P(X0=1)="+shown(start)+". Для переходу i: h=P(Xi=1 | X(i-1)=1), l=P(Xi=1 | X(i-1)=0).":
      "Для процесу з відповідями «так/ні» початкова ймовірність «так» дорівнює "+shown(start)+". На кожному кроці h є ймовірністю наступного «так» після «так», а l — після «ні».");
  const lines=links.map(([h,l],i)=>(i+1)+") h="+shown(h)+", l="+shown(l)).join("\n");
  const question=lang==="en"?
    "Compute the final yes probability after "+depth+" transitions. Show the exact recurrence and round the final answer to 2 decimals (halfway ties upward).":
    "Обчисліть кінцеву ймовірність «так» після "+depth+" переходів. Покажіть точну рекурентну формулу й округліть відповідь до 2 знаків (серединні випадки вгору).";
  return intro+"\n"+lines+"\n"+question;
}
function worked(lang,start,links){
  let num=start,den=10;
  const trace=[lang==="en"?
    "At each step p' = h*p + l*(1-p). Use exact fractions before the final rounding.":
    "На кожному кроці p' = h*p + l*(1-p). До кінцевого округлення використовуємо точні дроби."];
  for(let i=0;i<links.length;i++){
    const [h,l]=links[i],n=l*den+(h-l)*num,d=10*den;
    trace.push("p"+(i+1)+" = ("+h+"*"+num+" + "+l+"*("+den+"-"+num+"))/"+d+" = "+n+"/"+d);
    num=n;den=d;
  }
  const value=fixedTwo(num,den);
  trace.push((lang==="en"?"Answer: ":"Відповідь: ")+value);
  return trace.join("\n");
}
function generate(){
  const rnd=random(),pool=[];
  for(let h=0;h<=10;h++)for(let l=0;l<=10;l++)
    if(Math.abs(h-l)>=3)pool.push([h,l]);
  const seenLinks=new Set(),records=[],groups=[],wanted=24;
  for(const depth of [3,5])for(const contrast of ["changed","same"]){
    let count=0,attempts=0;
    while(count<wanted){
      if(++attempts>400000)throw Error("Stratum unable to sample: "+depth+" "+contrast);
      const links=Array.from({length:depth},()=>pool[rnd(pool.length)].slice());
      const key=depth+":"+JSON.stringify(links);
      if(seenLinks.has(key))continue;
      let a,b;
      if(contrast==="changed"){a=1+rnd(4);b=6+rnd(4);}
      else{a=1+rnd(9);b=1+rnd(9);if(a===b)continue;}
      const fa=finalFraction(a,links),fb=finalFraction(b,links);
      if((fixedTwo(...fa)!==fixedTwo(...fb))!==(contrast==="changed"))continue;
      seenLinks.add(key);
      const group="affine-n"+depth+"-"+contrast+"-"+String(count).padStart(3,"0");
      const style=count%2,values=[a,b];
      for(let variant=0;variant<2;variant++)for(const lang of ["en","uk"]){
        const start=values[variant], fraction=finalFraction(start,links),answer=fixedTwo(...fraction);
        records.push({
          schema:SCHEMA,id:group+"-"+variant+"-"+lang,group,split:"train_candidate",
          topic:"logic-probability-reasoning",language:lang,depth,contrast,variant,
          parameters:{start_tenths:start,transitions:links.map(([h,l])=>({h_tenths:h,l_tenths:l}))},
          prompt:prompt(lang,start,links,style),answer,
          worked_response:worked(lang,start,links),
          author:"program:exact-integer-affine-v1",
          admission:"candidate_not_selected_cross_split_leakage_and_quality_checks_required"
        });
      }
      groups.push({group,depth,contrast,starts:values,links});
      count++;
    }
  }
  const jsonl=records.map(r=>JSON.stringify(r)).join("\n")+"\n";
  return {rows:records,groups,jsonl,stats:{
    schema:SCHEMA,seed:SEED,groups:groups.length,rows:records.length,
    languages:{en:records.filter(r=>r.language==="en").length,uk:records.filter(r=>r.language==="uk").length},
    depth3:records.filter(r=>r.depth===3).length,depth5:records.filter(r=>r.depth===5).length,
    changed_groups:groups.filter(g=>g.contrast==="changed").length,
    same_groups:groups.filter(g=>g.contrast==="same").length
  }};
}
const api={generate,finalFraction,fixedTwo,SCHEMA,SEED};
if(typeof module==="object"&&module.exports)module.exports=api;
if(typeof require==="function"&&require.main===module)process.stdout.write(generate().jsonl);
