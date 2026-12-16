"use strict";

// Recompute quantities from the authored premises, then check both answers.
// This checks numeric content and selected decision cues, not prose equivalence.
const truth = (get) => {
  const result = {};
  const both = (id, check) => ["en", "uk"].every(lang => check(get(id, lang), lang));
  const seq = n => Array.from({ length: n }, (_, i) => i);
  const sum = xs => xs.reduce((a, b) => a + b, 0);
  const numbers = (id, expected) => {
    result["truth_" + id] = both(id, (answer, lang) => {
      const text = lang === "uk" ? answer.replace(/(\d),(?=\d)/g, "$1.") : answer;
      const tokens = text.match(/−?\d+(?:\.\d+)?(?:\/\d+|(?::\d+){1,2}|%|°)?/gu) || [];
      return JSON.stringify(tokens) === JSON.stringify(expected.map(String));
    });
  };
  const decision = (id, yes) => {
    result["truth_choice_" + id] = both(id, (a, lang) =>
      a.startsWith(lang === "en" ? (yes ? "Yes" : "No") : (yes ? "Так" : "Ні")));
  };
  numbers("balance-shared", [81 - 63]);
  numbers("balance-separate", [63 + 10, 81 - 10]);
  const shown = 60 - 48 + 17;
  numbers("lap-midnight", [60 - 48, 17, shown, shown * 28 / 29]);
  numbers("bucket-depth", [12, 12 / 3]);
  numbers("survey-angle", ["350°", (350 - 360).toString().replace("-", "−") + "°", ((350 - 360 + 10) / 2) + "°"]);
  numbers("two-rounds", [1.16, 2 * 1.16]);
  result.truth_rounding_example = Math.round(1.16 * 10) === 12 && 2 * 1.16 < 2.4;
  const dry = 10 * (100 - 90) / 100;
  numbers("dried-fruit", [dry, (100 - 80) + "%", dry * 100 / (100 - 80)]);
  const gap = 18 / (7 - 1);
  numbers("elapsed-marker", [gap, "12:00:" + (10 - 1) * gap]);
  const bag = ["R", "R", "B"];
  const blue = xs => xs.filter(b => b === "B").length;
  numbers("marbles-replaced", [blue(bag) + "/" + bag.length]);
  numbers("marbles-held", [100 * blue(bag.slice(0, -1)) / (bag.length - 1) + "%"]);
  const fossils = seq(61).filter(n => n % 2 === 0 && (60 - n) % 4 === 0 && n / 2 + (60 - n) / 4 === 20);
  const f = fossils[0];
  result.truth_unique_fossil_solution = fossils.length === 1;
  numbers("fossil-inverse", [60 / 4, 20 - 60 / 4, f, f / 2, (60 - f) / 4, 20]);
  const votes = ["ABC", "BCA", "CAB"];
  const wins = pair => votes.filter(v => v.indexOf(pair[0]) < v.indexOf(pair[1])).length;
  result.truth_majority_cycle = ["AB", "BC", "CA"].every(pair => wins(pair) === 2);
  numbers("rank-cycle", [wins("AB"), votes.length - wins("AB")]);
  const flips = ["HH", "HT", "TH", "TT"].map(([a,b]) => [a === "H", b === "H", a === b]);
  const chance = i => flips.filter(x => x[i]).length / flips.length;
  const triple = flips.filter(x => x.every(Boolean)).length;
  numbers("coin-trio", [triple + "/" + flips.length, "1/" + (1 / (chance(0) * chance(1) * chance(2)))]);
  const coords = seq(64).map(n => [n % 4, (n >> 2) % 4, n >> 4]);
  const apart = coords.filter(c => new Set(c).size === 3).length;
  numbers("classmates", ["3/4", "2/4", apart / 8 + "/8", (64 - apart) / 8 + "/8"]);
  const sizes = [4, 12];
  numbers("queue-length", [sum(sizes) / sizes.length, 4, 4, 12, 12, sum(sizes), sum(sizes.map(x => x*x)) / sum(sizes)]);
  numbers("season-share", [50 - 40, 100 * (50 - 40) / 40 + "%"]);
  const scores = [8, 8, 5, 1], high = Math.max(...scores);
  numbers("hidden-ties", [high]);
  result.truth_tie_at_top = scores.filter(n => n === high).length === 2 && both("hidden-ties", a => /shared first|розділив перше/u.test(a));
  const min = seq(18).find(n => 19 + 17 - n <= 30);
  numbers("seed-bound", [min, 30 - 19, min, 17, 11, min]);
  numbers("edition-index", [42]);
  const digits = seq(10).filter(n => n % 3 === 1);
  numbers("riddle-unanswerable", [...digits, 5, ...digits.filter(x => x > 5)]);
  const boys = seq(20).find(b => b + 1 === 2 * (b - 1));
  numbers("cousin-riddle", [boys + 1, boys, 1, 1, 1, 2, 1, boys]);
  const trip = [6 / 3, 6 / 6];
  result.truth_trip = both("rope-average", (a, lang) => {
    const distance = 6 + 6, time = sum(trip);
    const expected = [...trip, ...(lang === "en" ? [distance, time] : [time, distance]), distance / time];
    return JSON.stringify(a.match(/\d+/g)) === JSON.stringify(expected.map(String));
  });
  numbers("unfolded-cube", [12, coords.filter(c => c.filter(x => x === 0 || x === 3).length === 2).length]);
  const maxWithoutFour = [8, 5, 2].map(n => Math.min(3, n));
  numbers("chalk-minimum", [sum(maxWithoutFour) + 1, ...maxWithoutFour, sum(maxWithoutFour)]);
  numbers("stretch-map", [2, 3, 2 * 3, 72 / 2 / 3]);
  const period = seq(12 * 18 + 1).find(n => n > 0 && n % 12 === 0 && n % 18 === 0);
  numbers("calendar-pace", [12, 18, period, "09:" + (5 + period)]);
  const root = Math.sqrt(49);
  numbers("incorrect-sqrt", [root, "−" + root, root]);
  numbers("lifting-table", [6, 6, 10, 2, (6 + 10) / 2, 10, 2, (2 + 6) / 2]);
  const pages = seq(100).map(i => i + 1);
  const missing = sum(pages) - 4993;
  const first = pages.find(n => n + (n + 1) === missing);
  numbers("lost-page", [sum(pages), missing, first, first + 1, 1]);
  result.truth_leaf_impossible = !pages.some(n => n % 2 && 2 * n + 1 === missing) &&
    both("lost-page", a => /inconsistent|суперечливі/u.test(a));
  const scaled = (100 + 20) * (100 - 20) / 100;
  numbers("growing-ribbon", [1.2, 0.8, scaled / 100, (100 - scaled) + "%"]);
  const side = 9 + 2;
  numbers("nested-fence", [side, side ** 2, 9 ** 2, side ** 2 - 9 ** 2, 9]);
  for (const stem of ["balance-shared", "marbles-replaced"]) decision(stem, true);
  for (const stem of ["balance-separate", "marbles-held", "ticket-required", "two-rounds", "coin-trio"]) decision(stem, false);
  result.truth_ticket_exclusive = both("ticket-exclusive", a => /must have finished|точно фінішувала/u.test(a));
  result.truth_leak_contrast = both("unusual-sample-kept", a => /^(Keep|Залиште)/u.test(a)) &&
    both("unusual-sample-removed", a => /^(Exclude|Вилучіть)/u.test(a));
  result.truth_observation_limit = both("flawed-compression", a => a.trim().split(/\s+/u).length <= 8 && /Possible|наче/u.test(a));
  return result;
};


// Recalculate written quantities in both target languages, normalizing decimal commas and time notation.
const good = get => {
  const result = {};
  function check(slug, en, uk=en) {
    result["good_" + slug] = ["en", "uk"].every(lang => {
      const expected = lang === "en" ? en : uk;
      const actual = (get(slug,lang).replace(/(\d),(?=\d)/g, "$1.").match(/-?\d+(?:\.\d+)?/g) || []).map(Number);
      return expected.length === actual.length && expected.every((x,i) => x === actual[i]);
    });
  }
  check("missed-connection", [10, 8 + 9, 10, 20 - 5]);
  const singles = Math.floor(60 / 7);
  check("passes-bulk", [10, 60 - 55, singles]);
  check("passes-named", [singles, singles * 7]);
  check("coat-check", [2 * 3 * 10, 3 * 3 * 10]);
  const match = Math.min(25, 100 - 86);
  check("matching-limit", [25, match, 25 + match, 25 - match]);
  const squares = 5 * 7;
  check("blanket-panels", [squares, Math.floor(squares / 9), squares % 9]);
  const gaps = [2,3,4].filter(hour => [[2,4],[3,5],[2,3]].filter(([a,b]) => a<=hour && hour<b).length < 2);
  const times = gaps.flatMap(a => [a,a+1]);
  check("volunteer-overlap", times, times.map(t => t + 12));
  const bills = [12,18,30], total = bills.reduce((a,b)=>a+b);
  check("reimburse-rides", [total,45,...bills.map(x=>x*45/total)]);
  const perBox = Math.floor((5-1)/2);
  check("shared-courier", [1+2*perBox, Math.ceil(6/perBox)*6]);
  const books = Math.floor(29/3);
  check("donor-count", [books,29], [29,books]);
  check("gift-fuel", [40-35]);
  return result;
};


const creativity = (get) => {
  const out = {};
  const words = s => s.toLowerCase().match(/[\p{L}]+/gu) || [];
  const note = n => {
    const m = /^([A-G])(♭?)(\d)$/.exec(n);
    if (!m) return NaN;
    return {C:0,D:2,E:4,F:5,G:7,A:9,B:11}[m[1]] + 12*(Number(m[3])-4) - Number(!!m[2]);
  };
  for (const lang of ["en","uk"]) {
    const uk = lang === "uk", a = slug => get(slug,lang), lines = slug => a(slug).split("\n");
    const check = (name, ok) => { out["arts_"+name+"_"+lang] = ok === true; };
    check("line_endings", lines("sail-endings").map(l=>l.at(-1)).join("").toUpperCase() === (uk?"МОРЕ":"SAIL"));
    check("thinning_rain", lines("roof-cascade").map(l=>words(l).length).join(",") === "5,4,3,2,1");
    const lullaby = lines("quilt-chain").map(words);
    check("lullaby_circle", lullaby.length===3 && lullaby.every((l,i)=>l.at(-1)===lullaby[(i+1)%3][0]));
    const ghost = a("missing-vowel");
    check("lipogram", !(uk?/а/iu:/e/iu).test(ghost) && ghost.split(".").length===3);
    check("dandelion", !(uk?/біл|віт[ер]|леті|літа|годинник/iu:/\b(white|wind|fly|clock)\b/i).test(a("dandelion-ban")));
    const q = lines("punctuation-orbit");
    check("punctuation", q.length===2 && q[0].includes("?") && q[1].includes("!") && words(q[0]).length===6 && words(q[0]).join()===words(q[1]).join());
    check("refrain", a("bench-refrain").split(uk?"Ще є місце":"There's room").length===4);
    const times = lines("reverse-chronicle").map(l=>l.slice(0,5));
    check("descending", times.length===3 && times.every((t,i)=>/^\d\d:\d\d$/.test(t)&&(!i||times[i-1]>t)));
    check("no_elephant", !(uk?/слон/iu:/elephant/i).test(a("half-call")));
    check("packing", lines("double-list").length===5);
    const tree = lines("tree-pixel");
    check("pixel_tree", tree.length===5 && tree.slice(0,3).every(l=>/^[.+]{7}$/.test(l)&&l.includes("+")) && tree.slice(3).every(l=>l==="...I..."));
    const [melody, inverted] = lines("mirror-notes").map(s=>s.split(": ")[1].split(" ").map(note));
    check("pitch_inversion", melody.length===5 && inverted.length===5 && melody[0]===0 && melody[4]<melody[3] && melody.every((m,i)=>m===-inverted[i] && (i===0||i===4||m>melody[i-1])));
    const edges = (a("six-room-maze").match(/[A-F]–[A-F]/g)||[]).map(e=>[e[0],e[2]]);
    const nodes = Array.from("ABCDEF"), seen = new Set(["A"]);
    for (let i=0;i<6;i++) for (const [u,v] of edges) if (seen.has(u)||seen.has(v)) {seen.add(u);seen.add(v);}
    check("simple_maze", seen.size===6 && edges.length===6 && edges.every(([u,v])=>u!==v) && new Set(edges.map(e=>e.slice().sort().join(""))).size===6 && nodes.filter(v=>edges.filter(e=>e.includes(v)).length===1).join("")==="F");
    const roll = words(a("tiny-tongue"));
    check("alliteration", roll.length===7 && roll.every(w=>w[0]===(uk?"с":"s")));
    const [path,story] = a("word-ladder").toLowerCase().split(". ");
    const steps = path.split(" → ");
    check("one_letter_steps", steps.length===4 && steps[0]===(uk?"кіт":"cat") && steps[3]===(uk?"шум":"dog") && steps.every((w,i)=>w.length===3 && words(story).includes(w) && (!i || (words(story).indexOf(w)>words(story).indexOf(steps[i-1]) && Array.from(w).filter((c,j)=>c!==steps[i-1][j]).length===1))));
    const pairs = lines("small-plural").map(l=>l.match(/[\p{L}]+(?:-[\p{L}]+)+/gu)||[]);
    check("plural", pairs.length===2 && pairs.every(p=>p.length===2 && p[1]===p[0].split("-")[0]+"-"+p[0]));
    const source = words(uk?"Наші руки мерзнуть, коли зорі сходять униз перепочити в наших чашках":"Our hands turn cold when the stars come down to rest in our cups");
    let at = -1;
    check("erasure", lines("erase-poem").length===2 && lines("erase-poem").every(l=>words(l).length>0) && words(a("erase-poem")).every(w=>(at=source.indexOf(w,at+1))>=0));
    const [moon,star,product] = (a("counterweight-mobile").match(/\d+/g)||[]).map(Number);
    check("balance", moon>0 && star>moon && 30*moon===product && 10*star===product);
  }
  return out;
};


// All metadata is external to the prompt and answer. A localized creative
// constraint may require different words or letters in the two languages.
function checks(rows, p) {
  const added = rows.slice(p.parent.rows);
  const index = new Map(added.map(r => [r.id, r]));
  const row = (slug, lang) => index.get(p.id_prefix + slug + "-" + lang);
  const get = (slug, lang) => row(slug, lang).answer;
  const en = added.filter(r => r.language === "en");
  const uk = added.filter(r => r.language === "uk");
  const normalized = s => s.normalize("NFKC").toLowerCase().replace(/\s+/g, " ").trim();
  const out = {
    ...truth(get), ...good(get), ...creativity(get),
    stage_size: en.length === 562 && uk.length === 562,
    editorial_scope: p.text_edits.length === 28 && new Set(p.text_edits.map(e=>e.id)).size === 15,
    factual_coverage: p.factual_reviews.length === 22 && added.filter(r=>r.kind==="factual").length === 44,
    aligned_fields: en.every(r => {
      const t = index.get(r.case_id + "-uk");
      return ["kind","section","original_group_id","subtopic"].every(k => r[k] === t[k]) &&
        JSON.stringify(r.source_refs) === JSON.stringify(t.source_refs);
    }),
    ukrainian_text: uk.every(r => /[іїєґа-я]/iu.test(r.prompt) &&
      (/[іїєґа-я]/iu.test(r.answer) || r.case_id === p.id_prefix + "tree-pixel")),
    english_text: en.every(r => /[a-z]/i.test(r.prompt) && !/[іїєґа-я]/iu.test(r.prompt+r.answer)),
    clean_text: added.every(r => [r.prompt,r.answer].every(s => s.trim() === s &&
      !/[\u0000-\u0009\u000b-\u001f\ufffd]/u.test(s))),
    distinct_targets: [en,uk].every(rs => new Set(rs.map(r=>normalized(r.answer))).size === rs.length),
    contrasts: p.contrast_groups.length === 21 && p.contrast_groups.every(g => {
      const items = added.filter(r=>r.original_group_id === g);
      return items.length === 4 && new Set(items.map(r=>r.group_id)).size === 1 &&
        new Set(items.map(r=>r.case_id)).size === 2;
    })
  };
  // Symbolic answers (e.g. JSON or music) can coincide across translations,
  // but two different cases in this revision must never share a target.
  const owner = new Map();
  out.no_cross_case_targets = rows.every(r => {
    const key = normalized(r.answer);
    if (!owner.has(key)) owner.set(key, r.case_id);
    return owner.get(key) === r.case_id;
  });
  const groups = new Map();
  for (const r of rows) {
    groups.set(r.original_group_id, r.group_id);
    groups.set(r.group_id, r.group_id);
  }
  out.related_groups = p.co_split_links.length > 0 && p.co_split_links.every(ids =>
    ids.every(id => groups.has(id) && groups.get(id) === groups.get(ids[0])));
  // Exact digit sequences in both languages, including amounts, dates and
  // leading zeros in clock times. Some localized answers spell numbers out.
  const digits = (slug,enSeq,ukSeq=enSeq) => {
    out["digits_"+slug] = ["en","uk"].every(lang => {
      const text = get(slug,lang).replace(/(\d)[, \u00a0](?=\d{3}\b)/gu,"$1");
      const actual = (text.match(/\d+/g)||[]).map(Number);
      return JSON.stringify(actual) === JSON.stringify(lang === "en" ? enSeq : ukSeq);
    });
  };
  digits("interpreter-time", [3*8+2*4,8,4]);
  digits("annexation-debt", [15-12]);
  const pay=45000/5;
  digits("reparations-bench",[10000,pay,100*pay/10000,10000-pay]);
  digits("baseline-cherry",[80-20,100*(80-20)/80,80],[80,60,75]);
  digits("march-count",[600,500,500],[600,500]);
  const worst = n => Math.max(...Array.from({length:n+1},(_,i)=>497+i));
  digits("ballots-close",[502,worst(6)]);
  digits("ballots-safe",[worst(4)]);
  digits("debate-time",[50-8,3*7],[3*7,50-8]);
  digits("delegates-rule",[Math.ceil(90*2/3),90,58]);
  digits("funding-cap",[760,300,760+300,760+300-1000]);
  digits("mayor-graph",[1,1,1,25,Math.round(1100000/1.25),10,12]);
  const share=60/4,extra=24/3;
  digits("split-bill",[share,extra,share,share+extra,60+24]);
  digits("equal-court",[2,60,2*60,120/6,20,20]);
  digits("leftover-dues",[(12-5)*48/12,2,7*4-2]);
  digits("common-purse",[5*20,15/3,15]);
  digits("two-tickets",[18,18,3,18+18/3,25,36]);
  digits("opened-hours",[17,30,20,0,2,30]);
  digits("tile-sorting",[110-4,100,110]);
  digits("saved-hours-fixed",[150]);
  digits("saved-hours-metered",[30,3*30]);
  digits("shipping-extras",[6,6,12,18,36-6,36-12,36-18,36]);
  digits("returns-window",[6+1,6+7,10,13]);
  digits("mentoring-load",[30-6,(30-6)/0.5]);
  const rate=96/(6+4+2);
  digits("tip-pool",[12,rate,6*rate,4*rate,2*rate]);
  digits("katyn-dates",[1940,1943]);
  digits("pact-duration",[22,1941]);
  digits("crimea-calendar",[18,1944,18,12,2015]);
  digits("minutes-scope",[20,1942]);
  for (const {case_id,locator} of p.factual_reviews) {
    if (!locator.startsWith("Universal Declaration")) continue;
    const [,article,paragraph]=locator.match(/Article (\d+)(?:\((\d+)\))?/);
    const english = index.get(case_id+"-en").prompt;
    const ukrainian = index.get(case_id+"-uk").prompt;
    out["article_"+article] = english.includes("Article "+article+(paragraph ? "("+paragraph+")" : "")) &&
      ukrainian.match(/статт[яіею]+ (\d+)/iu)?.[1] === article &&
      (!paragraph || ukrainian.includes(paragraph+" статті "+article));
  }
  // Check the decision itself on paired changes, in addition to split membership.
  const choice = (slug, english, ukrainian) => {
    out["decision_"+slug] = english.test(get(slug,"en")) && ukrainian.test(get(slug,"uk"));
  };
  choice("treaty-exit-blocked",/Restore the exit/,/відновити це право/);
  choice("treaty-exit-open",/Accept the result/,/Результат слід визнати/);
  choice("language-mentors",/^Pay the elders/,/оплатіть/);
  choice("language-books",/^Print and deliver/,/^Надрукуйте й доставте/);
  choice("teacher-attendance",/no reason in itself/,/не дає підстав/);
  choice("teacher-denunciation",/Remove her access/,/Закрийте їй доступ/);
  choice("ballots-close",/^Yes/,/^Так/);
  choice("ballots-safe",/^No reversal/,/зміна лідера неможлива/);
  choice("opposition-hall",/Keep the valid booking/,/Збережіть чинне бронювання/);
  choice("opposition-queue",/Give Friday back/,/Поверніть п’ятницю/);
  choice("pet-sitting-yes",/^Keep the feeding/,/^Приходьте/);
  choice("pet-sitting-maybe",/^Yes/,/^Так/);
  choice("rejoin-renew",/^No/,/^Ні/);
  choice("rejoin-request",/^Yes/,/^Так/);
  choice("promise-procession",/^Yes/,/^Так/);
  choice("promise-others",/^No/,/^Ні/);
  choice("fixed-seat",/^Yes/,/^Так/);
  choice("changed-seat",/^No/,/^Ні/);
  choice("tram-roll-on",/offer to wait/,/зачекати разом/);
  choice("tram-use-now",/can board now/,/Вирішує подруга/);
  choice("spoken-draw",/Announce each/,/Показуйте кожен/);
  choice("spoken-grants",/off the screen/,/Не показуйте/);
  choice("nets-whole",/^Borrow/,/^Позичте/);
  choice("nets-parts",/Accept the loose/,/візьміть їх/);
  choice("proof-on-paper",/paper undecided/,/погодила лише текст/);
  choice("press-delegation",/^Go ahead/,/^Друкуйте/);
  choice("phantom-deadline",/^Decline/,/^Відмовтеся/);
  choice("held-seat",/^Yes/,/^Так/);
  choice("consent-voice-script",/^Leave it out/,/^Не додавайте/);
  choice("consent-voice-fix",/^Yes/,/^Так/);
  return out;
}
module.exports = {checks};
