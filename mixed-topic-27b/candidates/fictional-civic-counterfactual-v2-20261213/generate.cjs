"use strict";
// Original synthetic training candidates; no private evaluations or real politics.
const SCHEMA="lab.fictional-civic-counterfactual-v2.v1", SEED=0x6e91c4b7;
function rng(seed=SEED){let s=seed>>>0;return n=>{s^=s<<13;s^=s>>>17;s^=s<<5;return (s>>>0)%n;};}
function calc(w,x){return w.s*x.s+w.r*x.r-w.c*x.c;}
function range(w,a){
  const low={...a, s:a.s===null?0:a.s,c:a.c===null?20:a.c};
  const high={...a,s:a.s===null?20:a.s,c:a.c===null?0:a.c};
  return [calc(w,low),calc(w,high)];
}
function verdict(w,a,b){
  const [low,high]=range(w,a),n=calc(w,b);
  if(low>n)return "A";
  if(high<n)return "B";
  if(low===high&&low===n)return "TIE";
  return "UNKNOWN";
}
const scenarios=[
  ["fictional library access","вигаданого доступу до бібліотеки"],
  ["hypothetical water-pipe servicing","умовного обслуговування водогону"],
  ["imaginary park cleaning","уявного прибирання парку"],
  ["fictional transit stops","вигаданих транспортних зупинок"],
  ["hypothetical flood-warning kiosks","умовних пунктів попередження про повінь"],
  ["imaginary clinic scheduling","уявного розкладу поліклініки"]
];
function render(lang,scenario,w,a,b,poster){
  const intro=lang==="en" ?
    "A made-up committee compares two entirely fictional options for "+scenario[0]+". Use ONLY its explicit artificial arithmetic rule; do not infer any real-world preference.":
    "Вигаданий комітет порівнює два цілком умовні варіанти щодо "+scenario[1]+". Використовуйте ЛИШЕ задане штучне арифметичне правило; не робіть висновків про реальні політичні вподобання.";
  const label=lang==="en"?"Score":"Бал";
  const caveat=lang==="en"?
    "Values are integers from 0 to 20; ? indicates an unreported value. All missing values may independently take ANY integer in that range.":
    "Значення є цілими від 0 до 20; ? позначає невідоме значення. Кожне невідоме значення може незалежно бути БУДЬ-ЯКИМ цілим у цьому діапазоні.";
  const tail=lang==="en"?
    "Which option is higher under the rule? Reply exactly A, B, TIE, or UNKNOWN if different permitted values lead to different comparisons. Briefly justify the result.":
    "Який варіант має вищий бал за правилом? Дайте рівно A, B, TIE або UNKNOWN, якщо різні допустимі невідомі значення дають різні порівняння. Коротко поясніть.";
  const f=x=>x===null?"?":x;
  return [intro,label+" = "+w.s+"*service + "+w.r+"*reliability - "+w.c+"*cost. "+caveat,
    "A: service="+f(a.s)+"; reliability="+f(a.r)+"; cost="+f(a.c)+".",
    "B: service="+f(b.s)+"; reliability="+f(b.r)+"; cost="+f(b.c)+".",
    (lang==="en"?"Unscored poster_color: ":"Неврахований poster_color: ")+poster+".",tail].join("\n");
}
function worked(lang,w,a,b,answer){
  const [lower,upper]=range(w,a),sb=calc(w,b);
  const wordA=lang==="en"?"Score(A)":"Бал(A)",wordB=lang==="en"?"Score(B)":"Бал(B)";
  let trace;
  if(a.s===null||a.c===null){
    trace=wordA+(lang==="en"?" ranges from ":" змінюється від ")+lower+(lang==="en"?" to ":" до ")+upper+
      "; "+wordB+" = "+sb+". "+(lang==="en"?"Check ALL allowed missing values.":"Перевірте УСІ допустимі невідомі значення.");
  }else{
    trace=wordA+" = "+w.s+"*"+a.s+" + "+w.r+"*"+a.r+" - "+w.c+"*"+a.c+" = "+lower+".\n"+
      wordB+" = "+w.s+"*"+b.s+" + "+w.r+"*"+b.r+" - "+w.c+"*"+b.c+" = "+sb+".";
  }
  return trace+"\n"+(lang==="en"?"Answer: ":"Відповідь: ")+answer;
}
function generate(){
  const rnd=rng(),rows=[],seen=new Set(),uniquePrompt=new Set();
  function witness(w,a,kind,desired){
    const aa={...a,[kind]:null};
    const [lo,hi]=range(w,aa);
    for(let attempt=0;attempt<2500;attempt++){
      const b={s:1+rnd(19),r:1+rnd(19),c:1+rnd(19)};
      const sb=calc(w,b);
      if(desired==="A"?lo>=sb+2:hi<=sb-2)return {a:aa,b};
    }
    return null;
  }
  for(let groupNum=0;groupNum<48;groupNum++){
    let base=null;
    for(let attempt=0;attempt<1000000;attempt++){
      const w={s:1+rnd(3),r:1+rnd(4),c:1+rnd(3)};
      const a={s:null,r:2+rnd(17),c:2+rnd(17)};
      const b={s:2+rnd(17),r:2+rnd(17),c:2+rnd(17)};
      const residual=calc(w,b)-w.r*a.r+w.c*a.c;
      if(residual%w.s!==0)continue;
      const tie=residual/w.s;
      if(tie<4||tie>16||Math.abs(tie-b.s)<3)continue;
      const signature=[...Object.values(w),a.r,a.c,...Object.values(b)].join(":");
      if(seen.has(signature))continue;
      const aKind=groupNum%2?"c":"s",bKind=groupNum%2?"s":"c";
      const wa=witness(w,{...a,s:tie},aKind,"A"),wb=witness(w,{...a,s:tie},bKind,"B");
      if(!wa||!wb)continue;
      seen.add(signature);
      base={w,a,b,tie,wa,wb};break;
    }
    if(!base)throw Error("No controlled group "+groupNum);
    const {w,a,b,tie,wa,wb}=base;
    const shift=1+rnd(2),group="civic-e2-g"+String(groupNum).padStart(3,"0");
    const variants=[
      ["known-a",{...a,s:tie+shift},b,"A"],
      ["known-b",{...a,s:tie-shift},b,"B"],
      ["tie",{...a,s:tie},b,"TIE"],
      ["tie-shift",{...a,s:tie+1},{...b,s:b.s+1},"TIE"],
      ["unknown-service",{...a,s:null},b,"UNKNOWN"],
      ["unknown-cost",{...a,s:tie,c:null},b,"UNKNOWN"],
      ["forced-a",wa.a,wa.b,"A"],
      ["forced-b",wb.a,wb.b,"B"]
    ];
    const context=scenarios[(groupNum+rnd(scenarios.length))%scenarios.length];
    for(const [variant,aa,bb,answer] of variants){
      if(verdict(w,aa,bb)!==answer)throw Error("Bad counterfactual "+group+" "+variant);
      for(let nuisance=0;nuisance<2;nuisance++)for(const lang of ["en","uk"]){
        const poster=nuisance?"not_reported":groupNum%2?"teal":"amber";
        const prompt=render(lang,context,w,aa,bb,poster);
        if(uniquePrompt.has(prompt))throw Error("Repeated exact prompt");
        uniquePrompt.add(prompt);
        rows.push({schema:SCHEMA,id:group+"-"+variant+"-n"+nuisance+"-"+lang,
          group_id:group,source_family:"fictional-civic-v2",language:lang,topic:"values",
          subtopic:"counterfactual-evidence-sufficiency",split:"train_candidate",variant,nuisance,
          prompt,answer,worked_response:worked(lang,w,aa,bb,answer),
          parameters:{w,A:aa,B:bb},author:"program:fictional-evidence-v2",admission:"candidate_not_admitted"});
      }
    }
  }
  return rows;
}
if(typeof module==="object"&&module.exports)module.exports={generate,verdict,range,calc,SCHEMA,SEED};
if(typeof require==="function"&&require.main===module)process.stdout.write(generate().map(x=>JSON.stringify(x)).join("\n")+"\n");
