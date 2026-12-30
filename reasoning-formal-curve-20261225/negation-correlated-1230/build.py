"""Correlated unknown compound queries; deterministic compact bilingual bank."""
import argparse, hashlib, json, random
from itertools import product
from pathlib import Path

OPS=("and","not_and","or","neither","a_not_b","not_a_b","a_implies_b","b_implies_a","equiv","xor")
# Truth functions on complete classical models. The intended allowed pairs
# are specified independently of the rendered signed-implication network.
ALLOWED={
 "forward": [(0,0),(0,1),(1,1)],
 "backward": [(0,0),(1,0),(1,1)],
 "exclusion": [(0,0),(0,1),(1,0)],
 "coverage": [(0,1),(1,0),(1,1)],
 "equivalence": [(0,0),(1,1)],
 "xor": [(0,1),(1,0)]}
# Literal: (tag index, sign); clauses are implications between literals.
CLAUSES={
 "forward":[((0,1),(1,1))],
 "backward":[((1,1),(0,1))],
 "exclusion":[((0,1),(1,0))],
 "coverage":[((0,0),(1,1))],
 "equivalence":[((0,1),(1,1)),((1,1),(0,1))],
 "xor":[((0,1),(1,0)),((0,0),(1,1))]}
LEX={
 "train":{"en":"amber jade rough soft broad narrow cloudy clear wavy smooth bright dull".split(),
          "uk":"бурштинова нефритова шорстка м’яка широка вузька хмарна прозора хвиляста гладка яскрава тьмяна".split()},
 "held":{"en":"violet scarlet round flat tall short mottled plain glossy matte pointed blunt".split(),
         "uk":"фіолетова багряна кругла пласка висока коротка плямиста однотонна глянсова матова гостра тупа".split()}}
FORMS={
 "train":{
 "en":["{n} has both tags {a} and {b}.","{n} does not have both tags {a} and {b}.",
 "{n} has at least one of {a} and {b}.","{n} has neither {a} nor {b}.",
 "{n} has {a} but lacks {b}.","{n} lacks {a} but has {b}.",
 "If {n} has {a}, then it has {b}.","If {n} has {b}, then it has {a}.",
 "For {n}, tags {a} and {b} have the same truth value.","Exactly one of {a} and {b} is present in {n}."],
 "uk":["Об’єкт {n} має обидві мітки: {a} і {b}.","Неправда, що об’єкт {n} має одночасно мітки {a} і {b}.",
 "Об’єкт {n} має принаймні одну з міток {a} та {b}.","Об’єкт {n} не має ані мітки {a}, ані мітки {b}.",
 "Об’єкт {n} має мітку {a}, але не має мітки {b}.","Об’єкт {n} не має мітки {a}, але має мітку {b}.",
 "Якщо об’єкт {n} має мітку {a}, то має мітку {b}.","Якщо об’єкт {n} має мітку {b}, то має мітку {a}.",
 "В об’єкта {n} мітки {a} і {b} або обидві наявні, або обидві відсутні.","В об’єкта {n} наявна рівно одна з міток {a} та {b}."]},
 "held":{
 "en":["Joint presence of {a} and {b} holds for {n}.","It is false that both {a} and {b} are present in {n}.",
 "The pair ({a}, {b}) contains a tag present in {n}.","The pair ({a}, {b}) is wholly absent in {n}.",
 "Among ({a}, {b}), only the first is present in {n}.","Among ({a}, {b}), only the second is present in {n}.",
 "For {n}, the presence of {a} together with the absence of {b} is false.",
 "For {n}, the presence of {b} together with the absence of {a} is false.",
 "The propositions that {n} has {a} and that it has {b} are equivalent.",
 "The propositions that {n} has {a} and that it has {b} differ in truth value."],
 "uk":["Спільна наявність міток {a} і {b} справджується для об’єкта {n}.","Хибне судження, що об’єкт {n} має спільно мітки {a} і {b}.",
 "Пара ({a}, {b}) містить наявну в об’єкта {n} мітку.","Пара міток ({a}, {b}) повністю відсутня в об’єкта {n}.",
 "З пари ({a}, {b}) в об’єкта {n} наявна лише перша.","З пари ({a}, {b}) в об’єкта {n} наявна лише друга.",
 "Щодо об’єкта {n} хибне поєднання наявності мітки {a} та відсутності мітки {b}.",
 "Щодо об’єкта {n} хибне поєднання наявності мітки {b} та відсутності мітки {a}.",
 "Судження про наявність в об’єкта {n} мітки {a} та про наявність мітки {b} рівносильні.",
 "Судження про наявність в об’єкта {n} мітки {a} та про наявність мітки {b} мають різні істиннісні значення."]}}
INSTR={
 "en":"Tags are abstract attributes, with no implicit incompatibilities. All rules are material implications. Evaluate the whole proposition over all complete worlds compatible with the given rules and facts. True if all satisfy it, false if all deny it, otherwise unknown. Or is inclusive. Answer exactly true, false or unknown.",
 "uk":"Мітки є абстрактними ознаками без неявних несумісностей. Усі правила — матеріальні імплікації. Оцініть ціле судження в усіх повних світах, сумісних із правилами та фактами. true, якщо воно істинне в усіх; false, якщо хибне в усіх; інакше unknown. Або — включне. Дайте рівно одне слово."}

def truths(a,b):
 return [a and b,not(a and b),a or b,not(a or b),a and not b,not a and b,
         not a or b,not b or a,a==b,a!=b]
def answer(values):
 s=set(bool(x) for x in values)
 return "true" if s=={True} else "false" if s=={False} else "unknown"

def generate(split):
 types=list(CLAUSES)[:4] if split=="train" else list(CLAUSES)
 names=["Arel","Borel","Celin","Davin"] if split=="train" else ["Evin","Farel","Garin","Holin"]
 for seq,(kind,rep) in enumerate(product(types,range(6))):
  rng=random.Random(98340000+seq+(100000 if split=="held" else 0))
  n=names[seq%4]+str(200+seq)
  perm=list(range(12));rng.shuffle(perm)
  active=CLAUSES[kind]
  rules=[]
  for idx,(p,q) in enumerate(active):
   c,d,e=2+idx*3,3+idx*3,4+idx*3
   # Path p -> c -> q; independent d -> e.
   rules.extend([(p,(c,1)),((c,1),q),((d,1),(e,1))])
  # Same permutation of record order for both variants.
  order=list(range(len(rules)));rng.shuffle(order)
  for lang in ("en","uk"):
   L=LEX[split][lang]
   a,b=L[perm[0]],L[perm[1]]
   for cut in (False,True):
    changed=list(rules)
    if cut:
     for i in range(0,len(changed),3):
      # swap the consequents of the bridge and distractor rules: exact lexical multiset.
      x,y=changed[i+1],changed[i+2]
      changed[i+1]=(x[0],y[1]);changed[i+2]=(y[0],x[1])
    def literal(lit):
     t,sign=lit;tag=L[perm[t]]
     if lang=="en":return ("has" if sign else "lacks")+" tag "+tag
     return ("має" if sign else "не має")+" мітку «"+tag+"»"
    if lang=="en":
     premises=[f"If {n} {literal(changed[i][0])}, then {n} {literal(changed[i][1])}." for i in order]
    else:
     premises=[f"Якщо об’єкт {n} {literal(changed[i][0])}, то об’єкт {n} {literal(changed[i][1])}." for i in order]
    worlds=list(product((0,1),repeat=2)) if cut else ALLOWED[kind]
    gold=[answer(x[i] for x in map(lambda p:truths(*p),worlds)) for i in range(len(OPS))]
    wid=f"{split}-{seq:03d}"
    queries=[dict(id=f"{wid}/{lang}/{'cut' if cut else 'intact'}/{op}",op=op,
          question=f.format(n=n,a=a if lang=="en" else f"«{a}»",b=b if lang=="en" else f"«{b}»"),answer=y)
          for op,f,y in zip(OPS,FORMS[split][lang],gold)]
    yield dict(group_id=wid,split=split,language=lang,kind=kind,variant="cut" if cut else "intact",
               target=n,tags=[a,b],prefix=" ".join(premises)+"\n"+INSTR[lang]+"\n",queries=queries)

def write(out):
 out.mkdir(parents=True,exist_ok=True); manifest={}
 for split in ("train","held"):
  rows=list(generate(split))
  for i in range(0,len(rows),24):
   part=rows[i:i+24]; files={f"{split}-{i//24:02d}.jsonl":part}
   if split=="held":
    files={f"held-input-{i//24:02d}.jsonl":[dict(group_id=r["group_id"],language=r["language"],variant=r["variant"],prefix=r["prefix"],queries=[dict(id=q["id"],question=q["question"]) for q in r["queries"]]) for r in part],
           f"held-key-{i//24:02d}.jsonl":[{**{k:v for k,v in r.items() if k not in ("prefix","queries")},"queries":[{k:v for k,v in q.items() if k!="question"} for q in r["queries"]]} for r in part]}
   for name,records in files.items():
    raw="".join(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n" for r in records).encode()
    (out/name).write_bytes(raw);manifest[name]={"contexts":len(records),"prompts":sum(len(r["queries"]) for r in records),"sha256":hashlib.sha256(raw).hexdigest()}
 (out/"MANIFEST.json").write_text(json.dumps(dict(writer="GPT-6.2 Sol",license="CC0-1.0",source="BOARD 9834, Lab_Train #360/#374",files=manifest),indent=2)+"\n")
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("out",type=Path);write(p.parse_args().out)
