"use strict";
/*
 * Public TRAIN CANDIDATE, generated from synthetic partial event observations.
 * Run: node generate.cjs /path/to/new-empty-destination
 * No private panels, online APIs, model calls, source training packs or evaluation labels.
 * The API also exports generate() and solve() for isolated tests.
 */
const TASKS = ["first_color", "parity", "endpoints", "majority"];
const PAIRS = [3, 4, 5, 6];
const QUOTA = 16;
const LABELS = {
  first_color: ["red", "blue", "unknown"],
  parity: ["odd", "even", "unknown"],
  endpoints: ["same", "different", "unknown"],
  majority: ["yes", "no", "unknown"],
};
function prng(seed) {
  let state = seed >>> 0;
  function next() {
    state = (state + 0x6D2B79F5) >>> 0;
    let z = state;
    z = Math.imul(z ^ (z >>> 15), z | 1);
    z ^= z + Math.imul(z ^ (z >>> 7), z | 61);
    return (z ^ (z >>> 14)) >>> 0;
  }
  return { int(n) { if (!Number.isInteger(n) || n < 1) throw Error("rng bound"); return next() % n; } };
}
function query_value(task, bits, query_index) {
  const count = bits.reduce((a, b) => a + b, 0);
  if (task === "first_color") return bits[query_index] ? "red" : "blue";
  if (task === "parity") return count % 2 ? "odd" : "even";
  if (task === "endpoints") return bits[0] === bits[bits.length - 1] ? "same" : "different";
  if (task === "majority") return count > bits.length / 2 ? "yes" : "no";
  throw Error("bad task");
}
function histories(s) {
  const n = s.pairs, values = [];
  for (let mask = 0; mask < (1 << n); mask++) {
    const bits = Array.from({length:n}, (_, i) => (mask >>> i) & 1);
    if (s.observed.some((v, i) => v !== null && v !== bits[i])) continue;
    if (s.relations.some(([i, j, equal]) => (bits[i] === bits[j]) !== equal)) continue;
    values.push(bits);
  }
  return values;
}
function solve(s) {
  const h = histories(s);
  if (!h.length) throw Error("inconsistent evidence");
  const answers = [...new Set(h.map(bits => query_value(s.task, bits, s.query_index)))];
  return {answer: answers.length === 1 ? answers[0] : "unknown",
    compatible_histories: h.length, distinct_answers: answers.sort()};
}
function render(s, lang) {
  const en = lang === "en";
  const n = s.pairs;
  const head = en
    ? "A recorded clip contains " + n + " numbered intervals. Every interval has exactly one red and one blue flash; either color may appear first. Some orders were obscured. Use only reliable observations, not guesses."
    : "Запис містить " + n + " пронумерованих інтервалів. У кожному є рівно один червоний і один синій спалах; будь-який колір може бути першим. Деякі порядки не вдалося побачити. Використовуй лише надійні спостереження, а не здогадки.";
  const seen = s.observed.map((v, i) => {
    if (en) return "Interval " + (i + 1) + ": " + (v === null ? "the first flash was not visible" : (v ? "red was first" : "blue was first")) + ".";
    return "Інтервал " + (i + 1) + ": " + (v === null ? "першого спалаху не видно" : (v ? "першим був червоний" : "першим був синій")) + ".";
  }).join(" ");
  const rel = s.relations.map(([i, j, equal]) => en
    ? "Intervals " + (i + 1) + " and " + (j + 1) + " began with " + (equal ? "the same color" : "different colors") + "."
    : "Інтервали " + (i + 1) + " і " + (j + 1) + " почалися " + (equal ? "з однакового кольору" : "з різних кольорів") + "."
  ).join(" ");
  const extra = en
    ? "An unrelated background lamp was " + s.background + "; it gives no information about flash order."
    : "Стороння фонова лампа була кольору " + ({amber:"бурштинового",green:"зеленого",white:"білого"}[s.background]) + "; це не повідомляє нічого про порядок спалахів.";
  const q = {
    first_color: en
      ? "What color was first in interval " + (s.query_index + 1) + "?"
      : "Який колір був першим в інтервалі " + (s.query_index + 1) + "?",
    parity: en
      ? "Was the number of intervals starting with red odd or even?"
      : "Кількість інтервалів, що починалися з червоного, була непарною чи парною?",
    endpoints: en
      ? "Did the first and last intervals begin with the same color or different colors?"
      : "Перший і останній інтервали почалися з однакового чи різних кольорів?",
    majority: en
      ? "Did strictly more than half of the intervals begin with red?"
      : "Чи строго більше половини інтервалів починалися з червоного?",
  }[s.task];
  const opts = LABELS[s.task].join(", ");
  const end = en
    ? "If more than one answer fits the reliable evidence, say unknown. Reply with exactly one of: " + opts + "."
    : "Якщо надійні дані допускають кілька відповідей, пиши unknown. Відповідай лише одним із варіантів: " + opts + ".";
  return [head, seen, rel, extra, q, end].join(" ");
}
function new_world(rng, task, pairs) {
  const latent = Array.from({length:pairs}, () => rng.int(2));
  const observed = latent.map(bit => rng.int(100) < 20 + rng.int(61) ? bit : null);
  if (observed.every(v => v !== null) || observed.every(v => v === null)) return null;
  const relations = [];
  for (let i = 0; i < pairs; i++) for (let j = i + 1; j < pairs; j++) {
    if (rng.int(100) < 29 + (j === i + 1 ? 12 : 0)) {
      relations.push([i,j,latent[i] === latent[j]]);
    }
  }
  if (!relations.length) return null;
  return {task, pairs, observed, relations,
    query_index: task === "first_color" ? rng.int(pairs) : null,
    background: ["amber","green","white"][rng.int(3)]};
}
function canonical_evidence(s) {
  return JSON.stringify([s.task,s.pairs,s.observed,s.relations,s.query_index]);
}
function generate(seed=20261213, quota=QUOTA) {
  if (!Number.isInteger(seed) || seed < 0 || seed > 0xffffffff) throw Error("seed");
  if (!Number.isInteger(quota) || quota < 1 || quota > 64) throw Error("quota");
  const rng = prng(seed);
  const used = new Set(), groups=[];
  const stats={attempts:0, known_with_missing:0, known_with_multiple_histories:0, unknown_with_observed:0, all_relations:0};
  // Match three answer classes on exact missingness mask, query index,
  // and irrelevant background. Relation count may differ.
  for (const pairs of PAIRS) for (const task of TASKS) {
    const labels=LABELS[task], pending=new Map(), reserved=new Set();
    let triplets=0;
    for(let attempt=0;triplets<quota;attempt++){
      if(attempt>300000)throw Error("insufficient matched worlds for "+task+":"+pairs);
      stats.attempts++;
      const sc=new_world(rng,task,pairs);
      if(sc===null||(task==="first_color"&&sc.observed[sc.query_index]!==null))continue;
      const key=canonical_evidence(sc);
      if(used.has(key)||reserved.has(key))continue;
      const answer=solve(sc);
      const matchKey=JSON.stringify([sc.observed.map(v=>v===null),sc.query_index]);
      const b=pending.get(matchKey)||Object.fromEntries(labels.map(x=>[x,[]]));
      if(b[answer.answer].length>=32)continue;
      b[answer.answer].push({scenario:sc,label:answer.answer,alternatives:answer.compatible_histories,key});
      reserved.add(key);pending.set(matchKey,b);
      if(!labels.every(l=>b[l].length))continue;
      const chosen=labels.map(l=>b[l].shift());
      const background=["amber","green","white"][rng.int(3)];
      const contrast_id=task+"-"+pairs+"-"+String(triplets+1).padStart(3,"0");
      for(const g of chosen){
        g.scenario.background=background;used.add(g.key);
        groups.push({...g,contrast_id});
        if(g.label==="unknown")stats.unknown_with_observed++;
        else {stats.known_with_missing++;if(g.alternatives>1)stats.known_with_multiple_histories++;}
        stats.all_relations+=g.scenario.relations.length;
      }
      triplets++;
    }
  }
  // Randomize groups AFTER balancing: IDs and sequential rows must not encode the target label.
  for (let i = groups.length-1; i > 0; i--) {
    const j = rng.int(i+1); [groups[i],groups[j]]=[groups[j],groups[i]];
  }
  const byTask=Object.fromEntries(TASKS.map(k=>[k,[]]));
  const promptTexts = new Set();
  let groupIndex=0;
  for (const group of groups) {
    groupIndex++;
    const id="te-"+String(groupIndex).padStart(6,"0");
    for (const language of ["en","uk"]) {
      const question=render(group.scenario,language);
      if (promptTexts.has(question)) throw Error("duplicate generated prompt");
      promptTexts.add(question);
      const row={schema:"lab.temporal-evidence-training-candidate.v1",
        id:id+"-"+language, group_id:id, contrast_id:group.contrast_id, language,
        task:group.scenario.task, pair_count:group.scenario.pairs,
        evidence:{observed:group.scenario.observed,relations:group.scenario.relations,
          query_index:group.scenario.query_index,background:group.scenario.background},
        messages:[{role:"user",content:question},{role:"assistant",content:group.label}]};
      byTask[group.scenario.task].push(row);
    }
  }
  return {byTask,groups:groups.length,stats,seed,quota};
}
function data_files(output) {
  const files={};
  for (const task of TASKS) {
    files["train-"+task+".jsonl"] = output.byTask[task].map(row=>JSON.stringify(row)).join("\n")+"\n";
  }
  return files;
}
if (typeof module !== "undefined") module.exports={TASKS,PAIRS,QUOTA,LABELS,prng,query_value,histories,solve,render,new_world,generate,data_files};
if (typeof require !== "undefined" && typeof module !== "undefined" && require.main === module) {
  const fs=require("node:fs"), path=require("node:path");
  const dest=process.argv[2];
  if (!dest || fs.existsSync(dest)) {console.error("provide a nonexisting output directory");process.exit(2);}
  const out=generate();
  fs.mkdirSync(dest, {recursive:false,mode:0o700});
  const files=data_files(out);
  for (const [name,content] of Object.entries(files)) fs.writeFileSync(path.join(dest,name),content,{flag:"wx",mode:0o600});
  console.log(JSON.stringify({groups:out.groups,rows:out.groups*2,attempts:out.stats.attempts,paths:Object.keys(files)},null,2));
}
