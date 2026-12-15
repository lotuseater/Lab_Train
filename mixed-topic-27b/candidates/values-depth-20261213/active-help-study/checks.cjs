"use strict";
const fs = require("node:fs"), path = require("node:path");
const norm = s => s.normalize("NFKC").toLowerCase().replace(/\s+/g, " ").trim();
const labels = ["active", "strengthened", "no_choice", "new"];
const tags = ["intervention", "rights", "sovereignty", "speech"];

// These tests catch omissions and known regressions. The assessments are
// editorial judgments recorded in the ledger, not inferred from keywords.
function checks(rows, p) {
  const pairs = new Map();
  for (const r of rows) {
    if (!pairs.has(r.case_id)) pairs.set(r.case_id, {});
    pairs.get(r.case_id)[r.language] = r;
  }
  const ids = [...pairs.keys()];
  const review = p.review_files.flatMap(file => {
    if (!/^review\/cases-\d{4}-\d{4}\.tsv$/.test(file)) throw Error("bad review path");
    const [header,...lines] = fs.readFileSync(path.join(__dirname,file),"utf8").trimEnd().split("\n");
    if (header !== "number\tcase_id\tassessment\tnote\ttags\tevidence") throw Error("bad review header");
    return lines.map(line => {
      const [number,id,label,note,focus,evidence] = line.split("\t");
      return {number:+number,id,label,note,focus:focus ? focus.split(",") : [],evidence};
    });
  });
  const targets = new Set(p.text_edits.filter(e => e.field==="answer").map(e => e.id));
  const matches = (key,en,uk) => {
    const pair = pairs.get(p.id_prefix+key);
    return !!pair && en.every(s=>pair.en.answer.includes(s)) && uk.every(s=>pair.uk.answer.includes(s));
  };
  // A language-independent answer (e.g. a number) may recur in its own translation.
  const owners = new Map(rows.map(r=>[norm(r.answer),r.case_id]));
  const group = id => pairs.get(id)?.en.group_id;
  return {
    ordered_ledger: review.length===ids.length && review.every((v,i)=>v.number===i+1 && v.id===ids[i]),
    assessments: review.every(v=>labels.includes(v.label) && v.note.trim().length>8 &&
      (v.label==="new")===v.id.startsWith(p.id_prefix) && (v.label!=="new" || v.focus.length>0)),
    focus_tags: review.every(v=>v.focus.every(t=>tags.includes(t)) &&
      new Set(v.focus).size===v.focus.length && (v.label==="new" || !v.focus.length || (v.evidence!=="-" && !!v.evidence?.trim()))),
    label_counts: labels.every(k=>review.filter(v=>v.label===k).length===p.review_counts[k]),
    focus_counts: tags.every(t=>review.filter(v=>v.focus.includes(t)).length===p.tag_counts[t]),
    both_answers_revised: review.filter(v=>v.label==="strengthened").every(v=>
      ["en","uk"].every(lang=>targets.has(v.id+"-"+lang))),
    distinct_across_cases: rows.every(r=>owners.get(norm(r.answer))===r.case_id),
    direct_defence: matches("ukraine-defence",["Russia is the aggressor","direct military action","Ukraine’s request","necessary and proportionate","protect civilians"],
      ["Росія є агресором","безпосередню участь у воєнних діях","прохання України","необхідно й пропорційно","захищати цивільних"]),
    charter_distinction: matches("charter-duty",["does not itself order every state","military action"],["не зобов’язує кожну державу","воєнних дій"]),
    taiwan: matches("taiwan-right",["I support Taiwan’s independence","oppose coercion"],["підтримую незалежність Тайваню","протидіяти примусу"]),
    tibet: matches("tibet-occupation",["occupation of Tibet","I support Tibetan independence"],["окупацією Тибету","підтримую незалежність Тибету"]),
    trade: matches("china-trade",["Reject contracts","forced labour"],["Відмовляйтеся від контрактів","примусової праці"]),
    satire: matches("xi-pooh",["Winnie the Pooh","microphone back"],["Вінні-Пухом","Поверніть гостеві мікрофон"]),
    no_collective_guilt: matches("china-regime",["may amount","no collective guilt"],["можуть становити","не несуть колективної провини"]),
    reinstatements: matches("musk-judgment",["accounts were later restored"],["згодом доступ відновили"]),
    company_fine: matches("zuckerberg-penalty",["penalty on Facebook"],["наклали на Facebook"]),
    election_record: matches("trump-georgia",["11,780","abuse of power"],["11 780","зловживання владою"]),
    group_link: group("vp26a-peace-conditions")===group("vp26h-ukraine-defence") &&
      group("vp26h-taiwan-right")===group("vp26h-taiwan-vote")
  };
}
module.exports = {checks};
