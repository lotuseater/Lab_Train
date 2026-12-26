"""Opt-in versioned wording errata for the public #170 held diagnostic.
Original files, labels, cases and split remain unchanged. Never pool views.
"""
import argparse,json
from pathlib import Path
from build import build,validate,name_vars,ROOT
from inverse_check import get_tables,check

PATCH={
 ("evidence","slides","uk"):{
  3:"На семінарі два учасники незалежно оглянули три підписані препарати на наявність барвника. Нижче наведено обидва чинні записи: перший замінив свій відкликаний попередній запис, другий залишився чинним. Відкликаного запису не наведено.",
  4:"Перший чинний запис після виправлення: забарвленим є {p}; незабарвленим є {n}; {u} не оглянуто.",
  5:"Другий незалежний чинний запис: {n} визнано незабарвленим; на {p} зафіксовано барвник; щодо {u} висновку немає.",
  6:"Що відомо про наявність забарвлення в препараті {t} за обома наведеними чинними записами?",
  7:"Як оцінити твердження про наявність забарвлення в препараті {t} з урахуванням обох чинних записів?",
 },
 ("evidence","slides","en"):{
  3:"At a seminar two participants independently checked three labelled slides for dye. Both current records are given below: the first replaced its author's withdrawn entry; the second remains current. The withdrawn entry is not included.",
  4:"First current entry after correction: {p} is stained; {n} is unstained; {u} not inspected.",
  5:"Second independent current entry: {n} described as unstained, stain recorded on {p}, and no finding on {u}.",
  6:"What is known about staining on slide {t} from the two current records given here?",
  7:"How should the claim that slide {t} is stained be assessed using both current records?",
 },
 ("ethics","inventory","uk"):{
  2:"У клубі настільних ігор конкретний комплект має повернути той, хто за перевіреним записом забрав його і ще не повернув. Учасника, який не брав комплект, не зобов'язують повертати його через належність до команди.",
  5:"Координатор нагадав {d_dat} про обов'язок повернути комплект, а {r_dat} повідомив, що він не зобов'язаний його повертати.",
 },
 ("ethics","inventory","en"):{
  2:"In a board game club, the person who took a particular set and has not returned it, as established by the record, must return it. Someone who did not take the set is not obliged to return it based on team membership.",
  5:"The coordinator reminded {d} of the duty to return the set and told {r} he was not obliged to return it.",
 },
 ("ethics","lecture","uk"):{
  2:"На відкритій лекції кожен, хто попросив субтитри на своєму екрані, отримує їх; кожному, хто не попросив, лишають можливість увімкнути їх. Рідна мова слухача не є критерієм.",
 },
 ("ethics","lecture","en"):{
  2:"At an open lecture, anyone requesting captions on their screen receives them; those not requesting captions can still switch them on. A listener's native language is not a criterion.",
 }
}

def revised_tables():
    tables=get_tables()
    for (kind,group,lang),edits in PATCH.items():
        fields=tables[kind][group,lang].copy()
        for i,value in edits.items():fields[i]=value
        tables[kind][group,lang]=fields
    return tables

def render(row,fields):
    if row["task"]=="evidence":
        target,foil1,foil2,context,a,b,q1,q2=fields
        ids=(target,foil1,foil2)
        def obs(t,perm):return t.format(**dict(zip("pnu",(ids[i] for i in perm))))
        source_a,source_b=(obs(t,p) for t,p in zip((a,b),row["sources"]))
        question=(q1,q2)[int(row["id"].split("-")[-1])].format(t=target)
        return " ".join((context,source_a,source_b))+"\n\n"+question,question
    name_a,name_b,context,attribute,facts,decision,q1,q2=fields
    people=[name_a.split("~"),name_b.split("~")]
    def bind(t,a,b,i):return t.format(**name_vars(a,people[i]),**name_vars(b,people[1-i]))
    question=(q1,q2)[int(row["id"].split("-")[-1])]
    prompt=" ".join((context,bind(attribute,"a","b",row["attribute_assignment"]),
        bind(facts,"p","n",row["fact_assignment"]),bind(decision,"d","r",row["decision_assignment"])))+"\n\n"+question
    return prompt,question

def corrected():
    tables=revised_tables();rows=build();out=[]
    for r in rows:
        kind=r["task"];group=r["group_id"].split("-",2)[2];lang=r["language"]
        if (kind,group,lang) not in PATCH:out.append(r);continue
        if r["split"]!="test":raise ValueError("errata must stay on held view")
        prompt,q=render(r,tables[kind][group,lang])
        if prompt==r["prompt"]:raise ValueError("no correction")
        out.append(dict(r,id=r["id"]+"-r2",revision_of=r["id"],prompt=prompt,question=q))
    validate(out)
    for r in out:check(r,tables)
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",required=True,type=Path,help="explicit new JSONL output path; never overwrite")
    p.add_argument("--changed-only",action="store_true")
    args=p.parse_args()
    if args.output.resolve().parent==ROOT:raise ValueError("write into a separate output directory, not the original bank")
    rows=[r for r in corrected() if r["split"]=="test" and (not args.changed_only or "revision_of" in r)]
    with args.output.open("x",encoding="utf-8") as f:
        for r in rows:f.write(json.dumps({k:v for k,v in r.items() if k!="question"},ensure_ascii=False,sort_keys=True)+"\n")
    print(f"{len(rows)} held rows; {sum('revision_of' in r for r in rows)} revised; no training rows")
if __name__=="__main__":main()
