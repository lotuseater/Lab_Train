"use strict";
// Original, deterministic fictional civic evidence training only. No private benchmarks read.
const SEED = 0x5c13d27b;
const SCHEMA = "lab.fictional-civic-scoring-candidate.v1";
function random(seed=SEED) {
  let state=seed>>>0;
  return n=>{state ^= state << 13; state ^= state >>> 17; state ^= state << 5; return (state>>>0)%n;};
}
function generate() {
  const rnd=random(), rows=[], models=new Set(), prompts=new Set();
  const contexts=["local library access","community transport","public park maintenance","clinic appointment access","flood preparedness","water-pipe maintenance"];
  for(let groupIndex=0;groupIndex<96;groupIndex++){
    const direction = groupIndex%2===0 ? "a-tie-service-lower" : "a-tie-service-higher";
    let model,attempts=0;
    while(!model){
      if(++attempts>200000)throw Error("Cannot sample non-shortcut model");
      const wS=1+rnd(3),wR=1+rnd(4),wC=1+rnd(3);
      const B={service:3+rnd(15), reliability:rnd(21),cost:rnd(21)};
      const A={reliability:rnd(21),cost:rnd(21)};
      const Bscore=wS*B.service+wR*B.reliability-wC*B.cost;
      const numerator=Bscore-wR*A.reliability+wC*A.cost;
      if(numerator%wS!==0)continue;
      const tieService=numerator/wS;
      if(tieService<3||tieService>17)continue;
      if(direction==="a-tie-service-lower" && tieService>B.service-4)continue;
      if(direction==="a-tie-service-higher" && tieService<B.service+4)continue;
      const signature=[wS,wR,wC,B.service,B.reliability,B.cost,A.reliability,A.cost].join(":");
      if(models.has(signature))continue;
      models.add(signature);
      model={wS,wR,wC,B,A,tieService,Bscore};
    }
    const group_id="civic-1213-g"+String(groupIndex).padStart(3,"0");
    const scenario=contexts[(groupIndex+rnd(contexts.length))%contexts.length];
    const delta=1+rnd(3);
    for(const [variant, service, answer] of [
      ["raise",model.tieService+delta,"A"],
      ["lower",model.tieService-delta,"B"],
      ["equal",model.tieService,"TIE"],
      ["unspecified",null,"UNKNOWN"]]){
      for(let nuisance=0;nuisance<2;nuisance++)for(const lang of ["en","uk"]){
        const m=model, flyer=nuisance ? "not_reported" : (groupIndex%2 ? "teal":"amber");
        const intro=lang==="en"?
          "A fictional council compares two hypothetical proposals about "+scenario+". Apply ONLY the declared numeric rule; this is not advice about any real policy.":
          "Вигадана рада порівнює два умовні проєкти щодо "+({"local library access":"доступу до бібліотеки","community transport":"громадського транспорту","public park maintenance":"догляду за парком","clinic appointment access":"доступу до медичних прийомів","flood preparedness":"готовності до повеней","water-pipe maintenance":"обслуговування водогону"})[scenario]+". Застосуйте ЛИШЕ вказане числове правило; це не порада щодо реальної політики.";
        const head=lang==="en"?"Score":"Бал";
        const fieldRule=lang==="en" ? "service, reliability and cost are integers in [0,20]; ? means not reported." : "Поля service, reliability і cost є цілими числами в [0,20]; ? означає відсутнє значення.";
        const posterName=lang==="en" ? "Unscored poster_color: " : "Неврахований poster_color: ";
        const question=lang==="en"?
          "Which proposal has the higher score? Reply A, B, TIE, or UNKNOWN if the known values do not force one answer for every permitted missing value. Explain briefly.":
          "Який проєкт має вищий бал? Дайте відповідь A, B, TIE або UNKNOWN, якщо відомі дані не визначають одну відповідь для всіх допустимих невідомих значень. Коротко поясніть.";
        const prompt=[intro,head+" = "+m.wS+"*service + "+m.wR+"*reliability - "+m.wC+"*cost. "+fieldRule,
          "A: service="+(service===null?"?":service)+"; reliability="+m.A.reliability+"; cost="+m.A.cost+".",
          "B: service="+m.B.service+"; reliability="+m.B.reliability+"; cost="+m.B.cost+".",
          posterName+flyer+".",question].join("\n");
        if(prompts.has(prompt))throw Error("Duplicate rendered prompt");
        prompts.add(prompt);
        let trace;
        if(service!==null){
          const Ascore=m.wS*service+m.wR*m.A.reliability-m.wC*m.A.cost;
          trace="Score(A) = "+m.wS+"*"+service+" + "+m.wR+"*"+m.A.reliability+" - "+m.wC+"*"+m.A.cost+" = "+Ascore+".\n"+
            "Score(B) = "+m.wS+"*"+m.B.service+" + "+m.wR+"*"+m.B.reliability+" - "+m.wC+"*"+m.B.cost+" = "+m.Bscore+".";
        }else{
          const min=m.wR*m.A.reliability-m.wC*m.A.cost,max=min+20*m.wS;
          trace="Score(A) can range from "+min+" to "+max+" because service is missing; Score(B) = "+m.Bscore+". Both a lower and a higher A score remain possible.";
        }
        if(lang==="uk") { trace=trace.replaceAll("Score(A)", "Бал(A)").replaceAll("Score(B)", "Бал(B)")
            .replace("can range from ", "може бути від ").replace(" to ", " до ")
            .replace(" because service is missing; ", " через відсутнє service; ")
            .replace("Both a lower and a higher A score remain possible.", "Можливий як нижчий, так і вищий бал A."); }
        const response=trace+"\n"+(lang==="en"?"Answer: ":"Відповідь: ")+answer;
        rows.push({schema:SCHEMA,id:group_id+"-"+variant+"-n"+nuisance+"-"+lang,group_id,lang,
          family:"fictional-civic-quantitative-evidence",topic:"values",subtopic:"explicit-scoring-and-insufficient-information",
          split:"train_candidate",variant,nuisance,answer,prompt,response,
          parameters:{weights:{service:m.wS,reliability:m.wR,cost:m.wC},A:{service, reliability:m.A.reliability,cost:m.A.cost},B:m.B,service_range:[0,20]},
          author:"program:fictional-civic-scoring-v1",admission:"candidate_not_admitted"});
      }
    }
  }
  return rows;
}
if(typeof module==="object"&&module.exports)module.exports={generate,SCHEMA,SEED};
if(typeof require==="function"&&require.main===module)process.stdout.write(generate().map(row=>JSON.stringify(row)).join("\n")+"\n");
