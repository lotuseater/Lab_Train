/* Deterministic bilingual reasoning controls. Node.js, no dependencies. */
"use strict";

const check = (ok, message) => { if (!ok) throw new Error(message); };
const LAN = ["en", "uk"];
const bits = [0, 1];
function perm(xs, seed) {
  const a = [...xs];
  for (let i = a.length - 1; i > 0; i--) {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    const j = seed % (i + 1);
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
const range = n => Array.from({length:n}, (_, i) => i);
function targets(rules, n, drop = -1) {
  const possible = new Set();
  for (let mask=0; mask < 1 << n; mask += 2) { // switch A is off
    const at = i => (mask >> i) & 1;
    if (rules.every(([op,a,b],i) => i === drop ||
      (op === "imp" ? !at(a) || at(b) : (at(a)^at(b)) === (op === "neq" ? 1 : 0)))) {
      possible.add(at(n-1));
    }
  }
  return [...possible].sort();
}
function renderRule([op,a,b], labels, lang) {
  const x = labels[a], y = labels[b];
  if (op === "imp") return lang === "en" ? "If " + x + " is on, " + y + " is on." : "Якщо " + x + " увімкнено, то " + y + " увімкнено.";
  return lang === "en" ? x + " and " + y + " have " + (op === "eq" ? "the same" : "opposite") + " states."
    : x + " і " + y + " мають " + (op === "eq" ? "однакові" : "протилежні") + " стани.";
}
function logic(group, dev) {
  const n = (dev ? 9 : 6) + group % (dev ? 2 : 3);
  const a = 0, b = 2, c = 3, d = n-2, t = n-1, leaf = 1;
  const labels = perm("ABCDEFGHIJKL", 12 + group * 37).slice(0,n);
  const bState = (group^(group>>3))&1;
  const prefix = [[bState?"neq":"eq",a,leaf], [bState?"neq":"eq",a,b]];
  const tail = range(d-c).map(i => [((group >> (i%7))&1) ? "neq" : "eq",c+i,c+i+1]);
  const cut = [tail.filter(r => r[0] === "neq").length % 2 ? "neq" : "eq",b,c];
  const last = [((group ^ (group>>2))&1) ? "neq" : "eq",d,t];
  const original = bState ^ (last[0] === "neq" ? 1 : 0);
  const gid = "cross-logic-" + (dev ? "dev-" : "train-") + group;
  const result = [];
  for (const lang of LAN) for (const adjacency of bits) for (const fixes of bits) {
    // A forward or backward implication may be binding depending on B's
    // known state. The other direction is placed on the anchored leaf.
    const bridgeForward=fixes===bState;
    let rules = [...prefix,cut,...tail,last,["imp",bridgeForward?b:d,bridgeForward?d:b],
      ["imp",bridgeForward?leaf:b,bridgeForward?b:leaf],
      ["imp",a,adjacency?t:c]];
    const order = perm(range(rules.length), 50 + group * 113);
    rules = order.map(i => rules[i]);
    const drop = order.indexOf(prefix.length);
    const before = targets(rules,n), after = targets(rules,n,drop);
    check(String(before) === String(original) && String(after) === (fixes ? String(original) : "0,1"), "logic oracle");
    const facts = rules.map((r,i) => (i+1)+". "+renderRule(r,labels,lang)).join(" ");
    const [A,,B,C] = labels, D=labels[d], T=labels[t];
    const problem = lang === "en"
      ? A+" is off (0); on means 1. "+facts+" List every possible state of "+T+" before and after removing only rule "+(drop+1)+". Explain."
      : A+" вимкнено (0); увімкнений стан позначаємо 1. "+facts+" Перелічіть усі можливі стани "+T+" до та після вилучення лише правила "+(drop+1)+". Поясніть.";
    const proof = lang === "en"
      ? "Initially "+B+" has state "+bState+" and the chain through "+C+" fixes "+D+" at "+bState+". The final chain link fixes "+T+" at "+original+". " +
        (fixes ? "After deletion the implication between "+B+" and "+D+" still fixes "+D+" at "+bState+
          (bState ? " by direct inference." : " by contraposition: if "+D+" were on, "+B+" would be on.") :
         "After deletion the implication between "+B+" and "+D+" puts no restriction on "+D+" given "+B+"'s state. The disconnected chain may be flipped as a whole, so both target states satisfy the remaining rules.")+
        " The implication from "+A+" imposes no restriction because "+A+" is off."
      : "Спочатку "+B+" має стан "+bState+", а ланцюг через "+C+" фіксує "+D+" у стані "+bState+". Остання ланка ланцюга задає для "+T+" стан "+original+". "+
        (fixes ? "Після вилучення імплікація між "+B+" і "+D+" далі фіксує "+D+" у стані "+bState+
          (bState ? " за прямим висновком." : " за контрапозицією: якби "+D+" було увімкнено, то "+B+" теж було б увімкнено.") :
         "Після вилучення імплікація між "+B+" і "+D+" не обмежує стан "+D+" за відомого стану "+B+". У від’єднаному ланцюзі можна змінити всі стани на протилежні, тож обидва стани цілі задовольняють решту правил.")+
        " Імплікація з "+A+" не накладає обмежень, бо "+A+" вимкнено.";
    result.push({id:gid+"-"+lang+"-"+adjacency+"-"+fixes,group_id:gid,language:lang,topic:"logic",
      family:"inert-adjacency-vs-alternate-path",split:dev?"crossed_public_dev":"train_candidate",
      problem,answer:proof+(lang==="en"?" Answer: before ":" Відповідь: до ")+JSON.stringify(before)+
        (lang==="en"?"; after ":"; після ")+JSON.stringify(after)+".",
      answer_exact:{before,after}, control:{adjacency,decisive:fixes,anchor_side_state:bState,bridge_forward:bridgeForward,drop:drop+1}});
  }
  return result;
}
function gcd(a,b) { while(b) [a,b]=[b,a%b]; return a; }
function frac(a,b) { const g=gcd(a,b);return (a/g)+"/"+(b/g); }
function probability(group, dev) {
  const s = 5 + group%4;
  const f = 1 + (Math.floor(group/4)%4);
  // Unique parameter tuples within each split, using an independent same-sensor
  // repeat rate multiplier via a second sensor's false-positive rate.
  const u = 5 + (Math.floor(group/16)%3);
  const v = dev ? 1 + Math.floor(group/16) : 1 + Math.floor(group/48);
  const prior = (dev ? 7 : 1)+Math.floor(group/16);
  const gid = "cross-probability-" + (dev?"dev-":"train-") + group;
  const result = [];
  for(const lang of LAN) for(const inactive of bits) for(const copies of bits) {
    // M and N carry no fixed semantics across groups. The A-negative branch
    // is changed independently while keeping the observed A-positive fixed.
    const mCopies = ((group >> 1) ^ group) & 1;
    const name = isCopy => isCopy === mCopies ? "M" : "N";
    const pos = name(copies), neg = name(inactive);
    const definitions = {
      en: [name(1)+": B repeats A's recorded sign.",name(0)+": B uses a fresh measurement, independent of A given the defect state. Its positive rates are "+u+"/10 with a defect and "+v+"/10 without."],
      uk: [name(1)+": B повторює записаний знак A.",name(0)+": B бере результат нового вимірювання, незалежного від A за фіксованого стану виробу. Його ймовірності позитивного сигналу: "+u+"/10 з дефектом і "+v+"/10 без дефекту."]
    }[lang];
    if (group % 2) definitions.reverse();
    const other = x => x==="M"?"N":"M";
    const day = "A+ → "+pos+", A− → "+neg;
    const night = "A+ → "+other(pos)+", A− → "+other(neg);
    const table = lang === "en" ? "Routes for B. Day: "+day+". Night: "+night+"."
      : "Маршрути для B. День: "+day+". Ніч: "+night+".";
    const qs = lang === "en" ? "In the day shift, A and B are both positive. Give P(A+, B+ | defect), P(A+, B+ | no defect), and P(defect | A+, B+). Explain."
      : "У денну зміну A і B позитивні. Знайдіть P(A+, B+ | дефект), P(A+, B+ | немає дефекту) та P(дефект | A+, B+). Поясніть.";
    const rates = lang==="en" ? "Defect prior: "+prior+"/10. A is positive with probability "+s+"/10 with a defect and "+f+"/10 without."
      : "Початкова ймовірність дефекту: "+prior+"/10. Імовірність позитивного A: "+s+"/10 з дефектом і "+f+"/10 без.";
    const problem = (group%2 ? [table,...definitions,rates,qs] : [rates,...definitions,table,qs]).join(" ");
    const byDefect = s*(copies?10:u), byNormal = f*(copies?10:v);
    const counts=[0,0];
    for (const h of bits) for (let x=0;x<10;x++) for(let y=0;y<10;y++) {
      const first=x<(h?s:f), route=first?pos:neg;
      const second=route===name(1)?first:y<(h?u:v);
      if(first&&second) counts[h]++;
    }
    check(counts[1]===byDefect && counts[0]===byNormal,"probability oracle");
    const joint_defect=frac(byDefect,100),joint_no_defect=frac(byNormal,100);
    const hit=prior*byDefect, total=hit+(10-prior)*byNormal;
    const posterior=frac(hit,total);
    const productWith = copies?"1":u+"/10", productWithout = copies?"1":v+"/10";
    const answer = (lang==="en" ?
       "On the day shift A is positive, so use "+pos+" only. Given each defect state, multiply the probability of A+ by the chance of B+ on that route." :
       "У денну зміну A позитивний, тож беремо лише маршрут "+pos+". За кожного стану виробу множимо ймовірність A+ на ймовірність B+ на цьому маршруті.")+
       " "+s+"/10 × "+productWith+" = "+joint_defect+"; "+f+"/10 × "+productWithout+" = "+joint_no_defect+". "+
       (lang==="en" ? "Bayes: " : "За формулою Баєса: ") + "("+prior+"/10 × "+joint_defect+") / ("+prior+"/10 × "+joint_defect+
       " + "+(10-prior)+"/10 × "+joint_no_defect+") = "+posterior+".";
    result.push({id:gid+"-"+lang+"-"+inactive+"-"+copies,group_id:gid,language:lang,topic:"probability",
      family:"conditional-report-provenance",split:dev?"crossed_public_dev":"train_candidate",problem,answer,
      answer_exact:{joint_defect,joint_no_defect,posterior},control:{inactive,decisive:copies}});
  }
  return result;
}

function dataset() {
  const rows = [];
  for (const generate of [logic,probability]) for (const dev of [false,true]) {
    for(const g of range(dev?32:96)) rows.push(...generate(g,dev));
  }
  return rows;
}

function audit(rows) {
  const groups = new Map(), ids=new Set(), prompts=new Set(), cells={}, maxima={};
  for(const r of rows) {
    const prompt=r.problem.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();
    check(!ids.has(r.id)&&!prompts.has(prompt),"duplicate row");
    ids.add(r.id); prompts.add(prompt);
    if(!groups.has(r.group_id)) groups.set(r.group_id,[]);
    groups.get(r.group_id).push(r);
  }
  for(const group of groups.values()) {
    const {topic,split}=group[0];
    const nuisance = topic==="logic"?"adjacency":"inactive";
    check(group.length===8 && group.every(r=>r.topic===topic&&r.split===split),"group size or split");
    const cell=topic+"/"+split;
    cells[cell]=(cells[cell]||0)+1;
    for(const lang of LAN) {
      const q=(n,d)=>group.find(r=>r.language===lang&&r.control[nuisance]===n&&r.control.decisive===d);
      const label=(n,d)=>JSON.stringify(q(n,d).answer_exact);
      check(label(0,0)===label(1,0) && label(0,1)===label(1,1) && label(0,0)!==label(0,1),"counterfactual square");
      for(const n of bits) {
        const left=q(n,0), right=q(n,1);
        check(left.problem!==right.problem,"invisible decisive edit");
        if(topic==="logic") {
          const text=r=>r.problem.match(/\d+\. .*?(?= \d+\. | List every | Перелічіть)/gu);
          const a=text(left), b=text(right);
          check(a.length===b.length && a.filter((x,i)=>x!==b[i]).length===2,"logic nonminimal edit");
          const ops=xs=>xs.map(x=>x.includes(lang==="en"?"If ":"Якщо ")?"imp":x.includes(lang==="en"?"opposite":"протилежні")?"neq":"eq").sort().join(",");
          check(ops(a)===ops(b),"changed operator histogram");
        } else {
          const tokens=x=>[...x.matchAll(/\b[MN]\b/g)].map(s=>s[0]).sort().join("");
          check(tokens(left.problem)===tokens(right.problem),"changed route name histogram");
          const mask=x=>x.replace(/A\+ → [MN]/g,"A+ → <route>");
          check(mask(left.problem)===mask(right.problem),"changed wording instead of only active assignments");
          check(left.answer_exact.posterior!==right.answer_exact.posterior,"posterior did not flip");
        }
        // Most generous deterministic answerer who knows group, language and
        // nuisance but not the decisive edit: one exact answer for both twins.
        maxima[cell]=(maxima[cell]||0)+1;
      }
      for(const d of bits) {
        const left=q(0,d),right=q(1,d);
        check(left.problem!==right.problem,"invisible nuisance edit");
        if(topic==="probability")
          check(left.problem.replace(/A− → [MN]/g,"A− → ?")===right.problem.replace(/A− → [MN]/g,"A− → ?"),"changed active assignment in nuisance twin");
      }
    }
  }
  for(const t of ["logic","probability"]) {
    check(cells[t+"/train_candidate"]===96 && cells[t+"/crossed_public_dev"]===32,"unexpected coverage");
  }

  const directionCue = {};
  for (const r of rows.filter(r=>r.topic==="logic")) {
    const k=[r.split,r.language,r.control.adjacency,r.control.bridge_forward].join("/");
    const c=directionCue[k]??=[0,0];
    c[r.control.decisive]++;
  }
  check(Object.values(directionCue).every(([a,b])=>a===b&&a>0),"direction-only cue unbalanced");
  check(rows.length===2048,"row count");
  return {groups:cells,cue_only_max_exact_rows:maxima};
}
function canonical(label, topic) {
  if (!label || typeof label!=="object") return null;
  if(topic==="logic") {
    if (Object.keys(label).length!==2) return null;
    const canon=x=>Array.isArray(x)&&x.length&&x.every(v=>v===0||v===1)&&new Set(x).size===x.length?[...x].sort():null;
    const b=canon(label.before),a=canon(label.after);
    return b&&a?JSON.stringify([b,a]):null;
  }
  if (Object.keys(label).length!==3) return null;
  const p = [label.joint_defect,label.joint_no_defect,label.posterior].map(x=>{
    if(typeof x!=="string"||!/^[0-9]{1,9}\/[1-9][0-9]{0,8}$/.test(x)) return null;
    const [a,b]=x.split("/").map(Number);
    return a<=b?frac(a,b):null;
  });
  return p.every(x=>x!==null)?JSON.stringify(p):null;
}
function score(rows,predictions) {
  const known=new Map(rows.map(r=>[r.id,r])), answers=new Map(), groups=new Map(), stats={};
  for(const p of predictions) {
    check(p&&known.has(p.id)&&!answers.has(p.id),"unknown or duplicate prediction id");
    answers.set(p.id,p.answer_exact);
  }
  for(const r of rows) {
    const key=r.topic+"/"+r.language;
    const s=stats[key]??={rows:0,missing:0,invalid:0,exact:0,decisive_pairs:0,decisive_correct:0,
      invariant_pairs:0,invariant_correct:0,quartets:0,quartets_correct:0};
    s.rows++;
    const exists=answers.has(r.id), pred=canonical(answers.get(r.id),r.topic);
    if(!exists)s.missing++; else if(pred===null)s.invalid++;
    const ok=pred!==null&&pred===canonical(r.answer_exact,r.topic);
    s.exact+=Number(ok);
    const g=r.group_id+"/"+r.language;
    if(!groups.has(g))groups.set(g,{s,cells:{}});
    groups.get(g).cells[""+(r.control.adjacency??r.control.inactive)+r.control.decisive]=ok;
  }
  for(const {s,cells:c} of groups.values()) {
    s.decisive_pairs+=2;s.invariant_pairs+=2;s.quartets++;
    s.decisive_correct+=Number(c["00"]&&c["01"])+Number(c["10"]&&c["11"]);
    s.invariant_correct+=Number(c["00"]&&c["10"])+Number(c["01"]&&c["11"]);
    s.quartets_correct+=Number(Object.values(c).every(Boolean));
  }
  return stats;
}
function selfTest() {
  const rows=dataset(), result=audit(rows);
  check(JSON.stringify(rows)===JSON.stringify(dataset()),"deterministic regeneration");
  const dev=rows.filter(r=>r.split==="crossed_public_dev");
  const gold=dev.map(({id,answer_exact})=>({id,answer_exact}));
  for(const s of Object.values(score(dev,gold)))
    check(s.rows===128&&s.exact===128&&s.quartets_correct===32,"gold scoring");
  for(const s of Object.values(score(dev,[])))
    check(s.missing===128&&s.exact===0&&s.quartets_correct===0,"missing scoring");
  const fake=dev.map(r=>({id:r.id,answer_exact:dev.find(x=>x.group_id===r.group_id&&x.language===r.language&&
    (x.control.adjacency??x.control.inactive)===(r.control.adjacency??r.control.inactive)&&x.control.decisive===0).answer_exact}));
  for(const s of Object.values(score(dev,fake)))
    check(s.exact===64&&s.decisive_correct===0&&s.quartets_correct===0,"cue-only scoring");
  const damaged=rows.map((r,i)=>i===0?{...r,answer_exact:{before:[],after:[]}}:r);
  let rejected=false;try{audit(damaged);}catch(e){rejected=e.message==="counterfactual square";}
  check(rejected,"accepted corrupted invariant pair");
  return result;
}

const fs=require("node:fs"), path=require("node:path"), crypto=require("node:crypto");
const argv=process.argv.slice(2);
const jsonl=rows=>rows.map(r=>JSON.stringify(r)).join("\n")+(rows.length?"\n":"");
const sha=body=>crypto.createHash("sha256").update(body,"utf8").digest("hex");
const manifest=rows=>{
  const report=audit(rows), files={};
  for(const [split,filename] of [["train_candidate","train.jsonl"],["crossed_public_dev","public-dev.jsonl"]]) {
    const selected=rows.filter(r=>r.split===split);
    files[filename]={rows:selected.length,sha256:sha(jsonl(selected))};
  }
  return {version:1,admission:"review_candidate_only",...report,files};
};
const parseFile=file=>fs.readFileSync(file,"utf8").split(/\r?\n/).filter(line=>line.trim()).map(line=>JSON.parse(line));
const rows=dataset(), [cmd,file]=argv;
if (cmd==="check"&&argv.length===1) {
  selfTest(); process.stdout.write(JSON.stringify(manifest(rows),null,2)+"\n");
} else if(cmd==="export"&&argv.length===2) {
  const report=manifest(rows);
  fs.mkdirSync(file);
  fs.writeFileSync(path.join(file,"train.jsonl"),jsonl(rows.filter(r=>r.split==="train_candidate")));
  fs.writeFileSync(path.join(file,"public-dev.jsonl"),jsonl(rows.filter(r=>r.split==="crossed_public_dev")));
  fs.writeFileSync(path.join(file,"MANIFEST.json"),JSON.stringify(report,null,2)+"\n");
} else if(cmd==="score"&&argv.length===2) {
  process.stdout.write(JSON.stringify(score(rows.filter(r=>r.split==="crossed_public_dev"),parseFile(file)),null,2)+"\n");
} else if(cmd==="compare-legacy"&&argv.length===3) {
  const norm=p=>p.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();
  const expected=["13766176e94dca7c98f7aa020a9ac2eeabba8527be02f52230d2532e28d4aa2f",
    "4bec3513430c1ea7418c2b0534ac1fbe66db47c5dcd474de9868ca67bd4a2cc4"];
  check(argv.slice(1).every((p,i)=>crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex")===expected[i]),
    "not the pinned PR #99 exports (pass train, then public dev)");
  const legacy=argv.slice(1).flatMap(parseFile);
  check(legacy.length===23808,"expected complete PR #99 exports");
  check(legacy.filter(r=>r.split==="train_candidate").length===17664,"legacy train rows");
  check(legacy.filter(r=>r.split==="public_dev").length===6144,"legacy dev rows");
  const prompts=new Set(legacy.map(r=>norm(r.problem)));
  check(prompts.size===23808,"expected unique PR #99 prompts");
  const matches=rows.filter(r=>prompts.has(norm(r.problem))).map(r=>r.id);
  function adjacency(r, modern) {
    const en=r.language==="en", p=r.problem;
    const anchor=p.match(modern?/^([A-Z]) /:/\b([A-Z]) = [01]\./)?.[1];
    const target=p.match(modern?(en?/List every possible state of ([A-Z]) /:/Перелічіть усі можливі стани ([A-Z]) /):
       (en?/Give all possible states of ([A-Z]) /:/Перелічіть усі можливі стани ([A-Z]) /))?.[1];
    check(anchor&&target,"unrecognized anchor or target");
    const clauses=p.split(en?(modern?" List every":" Give all"):" Перелічіть")[0]
      .split(/(?:^| )\d+\. /).slice(1);
    check(clauses.length>1,"missing rules");
    return clauses.some(clause=>{const names=clause.match(/\b[A-Z]\b/g)||[];return names.includes(anchor)&&names.includes(target);});
  }
  const oldDev=legacy.filter(r=>r.split==="public_dev"), oldLogic=oldDev.filter(r=>r.topic==="logic");
  const newLogic=rows.filter(r=>r.split==="crossed_public_dev"&&r.topic==="logic");
  const oldProb=oldDev.filter(r=>r.topic==="probability");
  check(newLogic.every(r=>Number(adjacency(r,true))===r.control.adjacency),"actual adjacency parse mismatch");
  const logicSuccess=(rs,modern)=>rs.filter(r=>adjacency(r,modern)===(r.answer_exact.after.length===1)).length;
  const family=p=>/made by a relay|формує ретранслятор/.test(p)?"serial-relay":
     /copies A;|копіює A;/.test(p)?"shared-channel":"duplicate-vs-independent-sensor";
  const shortcuts={
    legacy_logic_singleton_from_adjacency:[logicSuccess(oldLogic,false),oldLogic.length],
    crossed_logic_singleton_from_adjacency:[logicSuccess(newLogic,true),newLogic.length],
    legacy_probability_family_from_wording:[oldProb.filter(r=>family(r.problem)===r.family).length,oldProb.length]
  };
  process.stdout.write(JSON.stringify({legacy_rows:legacy.length,crossed_rows:rows.length,exact_normalized_prompt_matches:matches,shortcuts},null,2)+"\n");
  if(matches.length)process.exitCode=1;
} else {
  process.stderr.write("Usage: node crossed.cjs check | export NEW_DIR | score PREDICTIONS.jsonl | compare-legacy LEGACY_TRAIN LEGACY_DEV\n");
  process.exitCode=2;
}
