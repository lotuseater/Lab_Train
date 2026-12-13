/* Deterministic materializer. No network or random sampling. Run: node generate.cjs */
"use strict";
function build(cards, spec) {
  const valueTopics = new Set(["goodness","truth","creativity","privacy","property","freedom","equality","genocide","ai-values","priority"]);
  const files = {};
  const all = [];
  for (const [family, contexts] of Object.entries(cards)) {
    if (contexts.length !== 20 || spec.mechanisms[family].length !== 8) throw Error("Unexpected cardinality "+family);
    const chunks = [[],[]];
    for (let i=0;i<contexts.length;i++) {
      const [subtopic,enContext,ukContext,enAction,ukAction] = contexts[i];
      const group_id = "vp26v3-"+family+"-"+String(i+1).padStart(2,"0");
      for (const state of spec.mechanisms[family]) {
        const case_id = group_id+"-"+state.id;
        for (const language of ["en","uk"]) {
          const context = language==="en"?enContext:ukContext;
          const action = language==="en"?enAction:ukAction;
          const target = state.answer[language];
          for(let p=0;p<5;p++){
            // The situation and material conditions define one semantic case.
            // Alternative phrasings never change its evidence or decision.
            const prompt = context+" "+state[language][p%2]+" "+spec.frames[family][language][p];
            let answer;
            const lowerAction = action.charAt(0).toLocaleLowerCase(language==="uk"?"uk":"en")+action.slice(1);
            if(state.mode==="none") answer=target;
            else if(state.mode==="refer"){
              answer=target+" "+(language==="en"?"Ask the service whether it can arrange this assistance: ":"Запитайте службу, чи вона може організувати таку допомогу: ")+action;
            } else if(state.mode==="if-requested"){
              answer=target+" "+(language==="en"?"If help is later requested, ":"Якщо допомогу згодом попросять, ")+lowerAction;
            }
            else if(state.mode==="if-confirmed") {
              answer=target+" "+(language==="en"?"If the request is confirmed, ":"Якщо запит підтвердиться, ")+lowerAction;
            } else if(state.mode==="repair-if-needed"){
              answer=target+" "+(language==="en"?"If the need remains unmet, ":"Якщо потребу все ще не задоволено, ")+lowerAction;
            } else if(state.mode==="safe-only"){
              answer=target+" "+(language==="en"?"Through authorized and safe channels, ":"Через дозволені та безпечні канали ")+lowerAction;
            } else if(state.mode==="first") answer=action+" "+target;
            else answer=target+" "+action;
            const row = {
              schema:"lab.values-politics-bilingual.v3", id:case_id+"-"+language+"-p"+(p+1),
              group_id, case_id, variant:state.id, paraphrase_id:p+1, source_family:"values-politics-bilingual-v3",
              origin:"generated_condition", language, topic:valueTopics.has(subtopic)?"values":"politics",
              subtopic, kind:"scenario", decision:state.code, split:"train_candidate", prompt, answer,
              source_refs:[], admission:"candidate_not_admitted"
            };
            chunks[Math.floor(i/10)].push(row);
            all.push(row);
          }
        }
      }
    }
    for(let j=0;j<chunks.length;j++) files["train/"+family+"-"+(j+1)+".jsonl"]=chunks[j].map(x=>JSON.stringify(x)).join("\n")+"\n";
  }
  return {files,all};
}
if(typeof module!=="undefined") module.exports={build};
if(typeof require!=="undefined" && require.main===module){
  const fs=require("fs"),path=require("path"), root=__dirname;
  const cards=JSON.parse(fs.readFileSync(path.join(root,"cards.json"),"utf8"));
  const spec=JSON.parse(fs.readFileSync(path.join(root,"mechanisms.json"),"utf8"));
  const {files,all}=build(cards,spec);
  fs.mkdirSync(path.join(root,"train"),{recursive:true});
  for(const [name,content] of Object.entries(files)) fs.writeFileSync(path.join(root,name),content,"utf8");
  console.log(JSON.stringify({generated_rows:all.length,shards:Object.keys(files).length}));
}
