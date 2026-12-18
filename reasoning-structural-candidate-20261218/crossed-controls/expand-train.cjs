"use strict";
/* Train-only structural extension. No dependencies beyond Node's standard library. */
const bits=[0,1], range=n=>Array.from({length:n},(_,i)=>i);
const check=(ok,msg)=>{if(!ok)throw Error(msg);};
const exact=(a,b)=>{let x=a,y=b;while(y)[x,y]=[y,x%y];return (a/x)+"/"+(b/x);};
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const uniq=xs=>[...new Set(xs)].sort();
const times=(a,b)=>a+" × "+b;
const flipSum=xs=>xs.reduce((a,b)=>a^b,0);
function perm(xs,seed) {
  const a=[...xs];
  for(let i=a.length-1;i>0;i--) {
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    const j=seed%(i+1); [a[i],a[j]]=[a[j],a[i]];
  }
  return a;
}
function rowsFor(topic,family,world,build) {
  const group_id="cross-v2-"+topic+"-"+family+"-"+world;
  return ["en","uk"].flatMap(language=>bits.flatMap(nuisance=>bits.map(decisive=>({
    id:group_id+"-"+language+"-"+nuisance+"-"+decisive, group_id,language,topic,family,
    split:"train_candidate", ...build(language,nuisance,decisive), control:{nuisance,decisive}
  }))));
}
function logic(family,g) {
  // Bits of the world define independent edge signs and input observations.
  const a=g&1,b=(g>>1)&1;
  const fx=range(4).map(i=>(g>>(i+2))&1), fz=range(3).map(i=>(g>>(i+6))&1);
  const [X,Z,P,Q,R,U,V,W,J,K,T,D]=perm("ABCDEFGHIJKL",g*71+13);
  const ex=[X,P,Q,R,U], ez=[Z,V,W,J];
  const ids=[...ex,...ez];
  const endZ=b^flipSum(fz), selected0=(g^(g>>2))&1;
  return rowsFor("logic",family,g,(lang,nuisance,decisive)=>{
    const en=lang==="en", selected=selected0^decisive;
    const put=(nodes,signs)=>signs.map((f,i)=>{
      const p=nodes[i],q=nodes[i+1];
      return en?p+" and "+q+" have "+(f?"opposite":"the same")+" states.":
        p+" і "+q+" мають "+(f?"протилежні":"однакові")+" стани.";
    });
    const facts=perm([...put(ex,fx),...put(ez,fz)],g*39+71).join(" ");
    const heads=en?
      "0 means off and 1 means on. Observations: "+X+" = "+a+", "+Z+" = "+b+". ":
      "0 означає «вимкнено», 1 означає «увімкнено». Спостереження: "+X+" = "+a+", "+Z+" = "+b+". ";
    const localY=x=>x^flipSum(fx);
    const evaluate=(y,z)=>{
      if(family==="shared-reference") return ""+y+(selected?z:y);
      return ""+(selected?(y|z):(y&z));
    };
    function byEnumeration(remove) {
      const result=[];
      for(let m=0;m<512;m++){
        const value=x=>(m>>ids.indexOf(x))&1;
        if((!remove&&value(X)!==a)||value(Z)!==b)continue;
        if(![[ex,fx],[ez,fz]].every(([vs,fs])=>fs.every((f,i)=>(value(vs[i])^value(vs[i+1]))===f)))continue;
        const u=value(U), j=value(J);
        if(family==="shared-reference")result.push(""+u+value(selected?J:U));
        else result.push(selected?(u||j?"1":"0"):(u&&j?"1":"0"));
      }
      return uniq(result);
    }
    const before=[evaluate(localY(a),endZ)], after=uniq(bits.map(x=>evaluate(localY(x),endZ)));
    check(same(before,byEnumeration(false))&&same(after,byEnumeration(true)),"Boolean enumeration");
    let task, tail, compare;
    if(family==="shared-reference") {
      const chooser=selected?J:U, other=selected?U:J;
      task=en?
        T+" follows "+U+". Routing table: active output "+K+" follows "+chooser+"; spare output "+D+" follows "+other+
         ". Spare setting: "+D+" is displayed "+(nuisance?"on the top row":"on the bottom row")+
         ". List all ordered pairs (state of "+T+", state of "+K+") before and after withdrawing only the observation of "+X+". Explain.":
        T+" повторює стан "+U+". Маршрути: активний вихід "+K+" повторює стан "+chooser+", запасний "+D+" повторює стан "+other+
         ". Запасний вихід "+D+" відображається "+(nuisance?"у верхньому рядку":"в нижньому рядку")+
         ". Наведіть усі впорядковані пари (стан "+T+", стан "+K+") до та після відкликання лише спостереження про "+X+". Поясніть.";
      tail=en?
        (selected?"The active output stays at "+endZ+".":"The two requested outputs share "+U+"; they may move together, never independently."):
        (selected?"Активний вихід зберігає стан "+endZ+".":"Обидва потрібні виходи залежать від "+U+": вони змінюються разом, а не незалежно.");
      compare=(selected?after.every(pair=>Number(pair[1])===endZ):after.every(pair=>pair[0]===pair[1]))&&after.length===2;
    } else {
      const rule=selected?"OR":"AND", other=selected?"AND":"OR";
      task=en?
        "AND turns on when both inputs are on; OR turns on when at least one input is on. "+
        T+" uses "+rule+"; spare "+D+" uses "+other+". Both gates take "+U+" and "+J+" as inputs. Spare indicator: "+(nuisance?"amber":"blue")+
        ". List all possible states of "+T+" before and after withdrawing only the observation of "+X+". Explain.":
        "Схема «І» вмикається, коли увімкнено обидва входи; схема «АБО» вмикається, коли увімкнено хоча б один. "+
        T+" використовує "+(selected?"АБО":"І")+", а запасний "+D+" використовує "+(selected?"І":"АБО")+
        ". Входи обох схем: "+U+" і "+J+". Колір запасного індикатора: "+(nuisance?"бурштиновий":"синій")+
        ". Наведіть усі можливі стани "+T+" до та після відкликання лише спостереження про "+X+". Поясніть.";
      const vals=bits.map(y=>evaluate(y,endZ)).join(", ");
      tail=en?rule+" with its second input fixed at "+endZ+" yields "+vals+" for first input 0 and 1, respectively.":
        (selected?"АБО":"І")+" за другого входу "+endZ+" дає відповідно "+vals+" для першого входу 0 і 1.";
      compare=after.length===((selected ? endZ===0 : endZ===1)?2:1);
    }
    check(compare,"logical coverage and state");
    const show=xs=>xs.map(x=>family==="shared-reference"?"("+x[0]+", "+x[1]+")":x).join(", ");
    const proof=en?
      "The two chains have parity "+flipSum(fx)+" and "+flipSum(fz)+" (an odd number of opposite-state links flips the state). "+
      "Initially "+U+" = "+localY(a)+" and "+J+" = "+endZ+". Withdrawing the observation frees "+U+
      " to take both states but leaves "+J+" fixed. "+tail+" Before: {"+show(before)+"}; after: {"+show(after)+"}.":
      "Парність двох ланцюгів: "+flipSum(fx)+" і "+flipSum(fz)+" (непарна кількість протилежних зв’язків змінює стан на протилежний). "+
      "Спочатку "+U+" = "+localY(a)+", а "+J+" = "+endZ+". Після відкликання спостереження "+U+
      " може набути обох станів, але "+J+" не змінюється. "+tail+" До: {"+show(before)+"}; після: {"+show(after)+"}.";
    return {problem:heads+facts+" "+task,answer:proof,answer_exact:{before,after}};
  });
}

function probability(family,g) {
  const sA=6+(g%3), fA=1+(Math.floor(g/3)%4), sB=6+(Math.floor(g/12)%3),
    fB=1+(Math.floor(g/36)%4);
  const prior=1+((g^(g>>3))%6), signA=(g>>1)&1, signB=(g>>3)&1, sel=(g^(g>>2))&1;
  return rowsFor("probability",family,g,(lang,nuisance,decisive)=>{
    const en=lang==="en", ar=(sel^decisive)?8:2,
      distractor=(sel^nuisance)?8:2, otherB=1+(g%3);
    const sign=x=>x?"+":"−";
    // Each row changes a real probability, not just the naming of the changed parameter.
    const rFor=a=>a===signA?ar:distractor;
    const freq=(a,b,record)=>family==="mixture-of-sources"?
        (record<rFor(a)?a:b):
        (record<(b?rFor(a):otherB)?1:0);
    const observed=family==="mixture-of-sources"?signB:0;
    const byEnumeration=(rA,rB)=>{
      let hits=0;
      for(let i=0;i<10;i++)for(let j=0;j<10;j++)for(let k=0;k<10;k++){
        const a=Number(i<rA), b=Number(j<rB);
        if(a===signA&&freq(a,b,k)===observed)hits++;
      }
      return hits;
    };
    const closed=(rA,rB)=>{
      const a=signA?rA:10-rA;
      const b=signB?rB:10-rB;
      return family==="mixture-of-sources"?
        [a,10*ar*Number(signA===signB)+(10-ar)*b]:
        [a,rB*(10-ar)+(10-rB)*(10-otherB)];
    };
    const [a1,b1]=closed(sA,sB), [a0,b0]=closed(fA,fB);
    check(a1*b1===byEnumeration(sA,sB)&&a0*b0===byEnumeration(fA,fB),"probability enumeration");
    const numerator=prior*a1*b1, denominator=numerator+(10-prior)*a0*b0;
    const ex={given_defect:exact(a1*b1,1000),given_no_defect:exact(a0*b0,1000),posterior:exact(numerator,denominator)};
    const priorText=en?
      "Defect prior: "+prior+"/10. Positive rates with / without a defect: measurement A "+sA+"/10 vs "+fA+"/10; fresh measurement "+sB+"/10 vs "+fB+"/10. Measurements are independent given the item's state. ":
      "Початкова ймовірність дефекту: "+prior+"/10. Імовірності позитивного результату з дефектом і без: вимірювання A "+sA+"/10 та "+fA+"/10 відповідно; нове вимірювання "+sB+"/10 та "+fB+"/10 відповідно. За відомого стану виробу вимірювання незалежні. ";
    const rates="A+ → "+rFor(1)+"/10; A− → "+rFor(0)+"/10.";
    let problem, how;
    if(family==="mixture-of-sources"){
      problem=en?
        "Report B copies A with the rate in the table and otherwise uses the fresh measurement. The route choice depends only on A, and is independent of the fresh measurement and the item's state given A. Copy rates: "+rates+
        " The observations are A"+sign(signA)+" and B"+sign(signB)+". ":
        "Звіт B копіює A з імовірністю з таблиці, а інакше бере нове вимірювання. Вибір залежить лише від A; за відомого A він не залежить від нового вимірювання чи стану виробу. Імовірності копіювання: "+rates+
        " Спостерігаємо A"+sign(signA)+" і B"+sign(signB)+". ";
      how=en?
        "Use the A"+sign(signA)+" branch ("+ar+"/10 copy). "+(signA===signB?
          "A copy always matches the observed B sign.":"A copy cannot produce the observed B sign.")+
        " Add the independent-measurement contribution with weight "+(10-ar)+"/10.":
        "Беремо гілку A"+sign(signA)+" (імовірність копіювання "+ar+"/10). "+(signA===signB?
          "Копія завжди має спостережений знак B.":"Копія не може мати спостережений знак B.")+
        " Додаємо внесок нового вимірювання з вагою "+(10-ar)+"/10.";
    } else {
      problem=en?
        "The fresh measurement is B. A recorder sees both signs, and its recording coin depends only on those signs. If B is positive, recording rates are "+rates+" If B is negative, the rate is "+otherB+"/10 for either sign of A. We observed A"+sign(signA)+" and that B was not recorded. ":
        "Нове вимірювання — B. Реєстратор бачить обидва знаки; імовірність запису залежить лише від них. За позитивного B імовірності запису такі: "+rates+" За негативного B імовірність запису "+otherB+"/10 за будь-якого знака A. Спостерігаємо A"+sign(signA)+" і те, що B не записано. ";
      how=en?
        "Sum over the unseen B signs. Given the item's state and observed A sign, weight B+ by its nonrecording rate "+(10-ar)+"/10 and B− by "+(10-otherB)+"/10. Missing B is an observation, not a negative measurement.":
        "Підсумовуємо внески обох можливих знаків B. За кожного стану виробу та спостереженого знака A помножимо ймовірність B+ на ймовірність незапису "+(10-ar)+"/10, а B− на "+(10-otherB)+"/10. Відсутній запис B не є негативним вимірюванням.";
    }
    const mix=x=>{
      if(family==="mixture-of-sources"){
        const fresh=(signB?x:10-x)+"/10";
        return (signA===signB?ar+"/10 + ":"")+times((10-ar)+"/10",fresh);
      }
      return times(x+"/10",(10-ar)+"/10")+" + "+times((10-x)+"/10",(10-otherB)+"/10");
    };
    how+=(en?" Conditional on the observed A sign, the likelihood factors for B with and without a defect are ":
      "За спостереженого знака A внески B для стану з дефектом і без нього: ")+
      mix(sB)+" = "+b1+"/100; "+mix(fB)+" = "+b0+"/100.";
    if(family==="mixture-of-sources"&&signA!==signB) how+=en?
      " The fresh-route weight appears in both likelihoods and cancels in Bayes' ratio.":
      " Вага нового вимірювання входить до обох імовірностей спостережень і скорочується у формулі Баєса.";
    const question=en?"Find the likelihood of the stated observations given a defect and given no defect, then the posterior defect probability. Show the calculation.":
      "Знайдіть імовірності описаних спостережень за наявності й відсутності дефекту та апостеріорну ймовірність дефекту. Покажіть обчислення.";
    const answer=how+(en?" The likelihoods (with and without a defect) are ":" Імовірності спостережень (з дефектом і без): ")+
      times(a1+"/10",b1+"/100")+" = "+ex.given_defect+"; "+times(a0+"/10",b0+"/100")+" = "+ex.given_no_defect+". "+
      (en?"Bayes: ":"За формулою Баєса: ")+"("+times(prior+"/10",ex.given_defect)+") / ("+
      times(prior+"/10",ex.given_defect)+" + "+times((10-prior)+"/10",ex.given_no_defect)+") = "+ex.posterior+".";
    return {problem:priorText+problem+question,answer,answer_exact:ex};
  });
}
const families=[
  ["shared-reference",logic],["and-or-gates",logic],["mixture-of-sources",probability],["informative-nonrecording",probability]
];
function generate(){return families.flatMap(([f,generator])=>range(144).flatMap(g=>generator(f,g)));}

const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
const sha=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
const BASE_TRAIN="034223504ca18e5156cb2bef53d6ff475da9bf09910afbbd51d2c8f097742e59";
const BASE_DEV="3ad108e2236974a774d34320bea9dee8af937063a0e73e8ad4c0c0b22d4ec8f5";
const parse=bytes=>bytes.toString("utf8").trimEnd().split("\n").map(l=>JSON.parse(l));
const norm=prompt=>prompt.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();
const jsonl=rows=>rows.map(x=>JSON.stringify(x)).join("\n")+"\n";
function audit(old,dev,extra) {
  const groups=new Map(), ids=new Set(), prompts=new Set(), coverage={};
  for (const r of [...old,...dev,...extra]) {
    check(!prompts.has(norm(r.problem))&&!ids.has(r.id),"duplicate prompt or row ID");
    prompts.add(norm(r.problem));ids.add(r.id);
  }
  for(const r of extra) {
    check(r.split==="train_candidate"&&r.answer.length>100,"train only, worked answer");
    if(!groups.has(r.group_id))groups.set(r.group_id,[]);
    groups.get(r.group_id).push(r);
  }
  check(groups.size===576&&extra.length===4608,"bad expansion count");
  for(const group of groups.values()) {
    const family=group[0].family;
    const s=coverage[family]??={groups:0,rows:0,english:0,ukrainian:0,decisive_posterior_changed:0,
      decisive_posterior_unchanged:0,pinned_after_rows:0,free_after_rows:0};
    check(group.length===8&&group.every(r=>r.family===family),"incomplete group");
    s.groups++;s.rows+=group.length;
    for (const language of ["en","uk"]){
      s[language==="en"?"english":"ukrainian"]+=4;
      const loc=(n,d)=>{
        const matches=group.filter(r=>r.language===language&&r.control.nuisance===n&&r.control.decisive===d);
        check(matches.length===1,"bad quartet multiplicity");
        return matches[0];
      };
      const labels=(n,d)=>loc(n,d).answer_exact;
      check(same(labels(0,0),labels(1,0))&&same(labels(0,1),labels(1,1))&&!same(labels(0,0),labels(0,1)),
        "mismatched counterfactual or invariant");
      for(const n of bits) {
        if (group[0].topic==="probability") {
          const ratio=x=>x.split("/").map(Number).reduce((a,b)=>a/b);
          const probs=bits.map(d=>labels(n,d));
          check(probs.every(x=>Object.values(x).every(key=>ratio(key)>0&&ratio(key)<1)),"degenerate probability");
          s[probs[0].posterior===probs[1].posterior?"decisive_posterior_unchanged":"decisive_posterior_changed"]++;
        } else {
          for(const d of bits) s[labels(n,d).after.length===1?"pinned_after_rows":"free_after_rows"]++;
        }
      }
    }
    for(const n of bits) for(const d of bits) check(same(
      group.find(r=>r.language==="en"&&r.control.nuisance===n&&r.control.decisive===d).answer_exact,
      group.find(r=>r.language==="uk"&&r.control.nuisance===n&&r.control.decisive===d).answer_exact),"translation mismatch");
  }
  check(Object.values(coverage).every(x=>x.groups===144&&x.rows===1152&&x.english===576&&x.ukrainian===576),"family/language imbalance");
  check(coverage["informative-nonrecording"].decisive_posterior_unchanged===0,"nonrecording does not update posterior");
  check(coverage["mixture-of-sources"].decisive_posterior_unchanged>0,"missing canceling-factor examples");
  check(coverage["and-or-gates"].free_after_rows===coverage["and-or-gates"].pinned_after_rows,"gate shortcut imbalance");
  for(const s of Object.values(coverage)) {
    if(!s.decisive_posterior_changed&&!s.decisive_posterior_unchanged) {
      delete s.decisive_posterior_changed;delete s.decisive_posterior_unchanged;
    }
    if(!s.pinned_after_rows&&!s.free_after_rows){delete s.pinned_after_rows;delete s.free_after_rows;}
  }
  return coverage;
}
const [cmd,dir,out,...rest]=process.argv.slice(2);
check((cmd==="check"&&dir&&!out || cmd==="export"&&dir&&out)&&rest.length===0,
  "Usage: node expand-train.cjs check V1_DIR | export V1_DIR NEW_DIR");
const base=fs.readFileSync(path.join(dir,"train.jsonl")), test=fs.readFileSync(path.join(dir,"public-dev.jsonl"));
check(sha(base)===BASE_TRAIN&&sha(test)===BASE_DEV,"not the pinned initial PR #102 exports");
const old=parse(base), dev=parse(test), extra=generate(), coverage=audit(old,dev,extra);
const added=jsonl(extra), combined=Buffer.concat([base,Buffer.from(added,"utf8")]);
check(old.length===1536&&dev.length===512,"bad base counts");
if(cmd==="check") {
  check(added===jsonl(generate()),"nondeterministic generation");
  let rejected=false;
  try {audit(old,dev,extra.map((r,i)=>i===0?{...r,problem:extra[1].problem}:r));}catch(e){rejected=e.message==="duplicate prompt or row ID";}
  check(rejected,"duplicate mutation not rejected");
  rejected=false;
  try {audit(old,dev,extra.map((r,i)=>i===0?{...r,answer_exact:{broken:true}}:r));}catch(e){rejected=e.message==="mismatched counterfactual or invariant";}
  check(rejected,"counterfactual mutation not rejected");
}
const report=JSON.stringify({admission:"review_candidate_only",retained_train_rows:old.length,
  added_train_rows:extra.length,added_train_groups:576,combined_train_rows:6144,combined_train_groups:768,
  public_dev_rows:dev.length, public_dev_sha256:sha(test), retained_train_sha256:sha(base),
  added_sha256:sha(added), combined_train_sha256:sha(combined),coverage},null,2)+"\n";
if(cmd==="export"){
  fs.mkdirSync(out);
  fs.writeFileSync(path.join(out,"train.jsonl"),combined);
  fs.writeFileSync(path.join(out,"public-dev.jsonl"),test);
  fs.writeFileSync(path.join(out,"EXPANSION.json"),report);
}else process.stdout.write(report);
