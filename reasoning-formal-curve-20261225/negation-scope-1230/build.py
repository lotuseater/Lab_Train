"""Bilingual compound question negation, a complement to Lab_Train #360."""
from itertools import product
from pathlib import Path
from collections import Counter
import argparse, hashlib, json, random

WRITER = "GPT-6.2 Sol"
OPS = ("and", "not_and", "or", "not_or", "neither", "not_a_or_not_b",
       "a_and_not_b", "not_a_and_b", "not_a_and_b_neg", "a_and_not_b_neg")
# Four surface families, 0/1 taught, 2/3 held. Each phrase is a proposition,
# not a question about whether a proposition is *known*.
FORMS = {
 "en": [
 ["{n} has both {a} and {b}.", "{n} does not have both {a} and {b}.",
  "{n} has at least one of {a} and {b}.", "It is not true that {n} has at least one of {a} and {b}.",
  "{n} has neither {a} nor {b}.", "{n} lacks {a}, or lacks {b}, or lacks both.",
  "{n} has {a} but lacks {b}.", "{n} lacks {a} but has {b}.",
  "It is not true that {n} lacks {a} and has {b}.", "It is not true that {n} has {a} and lacks {b}."],
 ["Both properties apply to {n}: {a} and {b}.", "The two properties do not both apply to {n}: {a} and {b}.",
  "At least one property applies to {n}: {a} or {b}.", "No property in this pair applies to {n}: {a}, {b}.",
  "Both properties are absent in {n}: {a} and {b}.", "At least one property is absent in {n}: {a} or {b}.",
  "For {n}, {a} is present and {b} is absent.", "For {n}, {a} is absent and {b} is present.",
  "The combination of absent {a} and present {b} does not apply to {n}.",
  "The combination of present {a} and absent {b} does not apply to {n}."],
 ["Concerning {n}, the statement 'it has {a} and it has {b}' is true.",
  "Concerning {n}, the statement 'it has {a} and it has {b}' is false.",
  "Concerning {n}, the statement 'it has {a} or it has {b}' is true.",
  "Concerning {n}, the statement 'it has {a} or it has {b}' is false.",
  "Concerning {n}, the statement 'it lacks {a} and it lacks {b}' is true.",
  "Concerning {n}, the statement 'it lacks {a} or it lacks {b}' is true.",
  "Concerning {n}, the statement 'it has {a} and it lacks {b}' is true.",
  "Concerning {n}, the statement 'it lacks {a} and it has {b}' is true.",
  "Concerning {n}, the statement 'it lacks {a} and it has {b}' is false.",
  "Concerning {n}, the statement 'it has {a} and it lacks {b}' is false."],
 ["The pair ({a}, {b}) is jointly present in {n}.", "Joint presence of ({a}, {b}) in {n} is denied.",
  "The pair ({a}, {b}) contains a property present in {n}.",
  "The pair ({a}, {b}) contains no property present in {n}.",
  "The pair ({a}, {b}) is jointly absent in {n}.",
  "The pair ({a}, {b}) contains a property absent in {n}.",
  "In the pair ({a}, {b}) for {n}, only the first is present.",
  "In the pair ({a}, {b}) for {n}, only the second is present.",
  "It is false that only the second of ({a}, {b}) is present in {n}.",
  "It is false that only the first of ({a}, {b}) is present in {n}."]],
 "uk": [
 ["Об’єкт {n} має обидві ознаки: {a} та {b}.", "Неправда, що об’єкт {n} має обидві ознаки одночасно: {a} та {b}.",
  "Об’єкт {n} має принаймні одну з ознак: {a} та {b}.", "Неправда, що об’єкт {n} має принаймні одну з ознак: {a} та {b}.",
  "Об’єкт {n} не має ані ознаки {a}, ані ознаки {b}.", "Об’єкт {n} не має ознаки {a} або не має ознаки {b}, або не має обох.",
  "Об’єкт {n} має ознаку {a}, але не має ознаки {b}.", "Об’єкт {n} не має ознаки {a}, але має ознаку {b}.",
  "Неправда, що об’єкт {n} не має ознаки {a} і має ознаку {b}.", "Неправда, що об’єкт {n} має ознаку {a} і не має ознаки {b}."],
 ["Для об’єкта {n} справджуються дві ознаки: {a} та {b}.", "Для об’єкта {n} не справджуються одночасно дві ознаки: {a} та {b}.",
  "Для об’єкта {n} справджується хоча б одна ознака з пари: {a}, {b}.",
  "Жодна з двох ознак не справджується для об’єкта {n}: {a}, {b}.",
  "У об’єкта {n} відсутні обидві ознаки: {a} та {b}.", "У об’єкта {n} відсутня принаймні одна ознака з пари: {a}, {b}.",
  "У об’єкта {n} ознака {a} наявна, а ознака {b} відсутня.", "У об’єкта {n} ознака {a} відсутня, а ознака {b} наявна.",
  "Для об’єкта {n} заперечено поєднання відсутності ознаки {a} та наявності ознаки {b}.",
  "Для об’єкта {n} заперечено поєднання наявності ознаки {a} та відсутності ознаки {b}."],
 ["Щодо об’єкта {n} істинне судження: «має ознаки {a} і {b}».",
  "Щодо об’єкта {n} хибне судження: «має ознаки {a} і {b}».",
  "Щодо об’єкта {n} істинне судження: «має ознаку {a} або ознаку {b}».",
  "Щодо об’єкта {n} хибне судження: «має ознаку {a} або ознаку {b}».",
  "Щодо об’єкта {n} істинне судження: «не має ознаки {a} і не має ознаки {b}».",
  "Щодо об’єкта {n} істинне судження: «не має ознаки {a} або не має ознаки {b}».",
  "Щодо об’єкта {n} істинне судження: «має ознаку {a} і не має ознаки {b}».",
  "Щодо об’єкта {n} істинне судження: «не має ознаки {a} і має ознаку {b}».",
  "Щодо об’єкта {n} хибне судження: «не має ознаки {a} і має ознаку {b}».",
  "Щодо об’єкта {n} хибне судження: «має ознаку {a} і не має ознаки {b}»."],
 ["Пара ознак ({a}, {b}) наявна в об’єкта {n} повністю.",
  "Заперечено спільну наявність пари ознак ({a}, {b}) в об’єкта {n}.",
  "Пара ознак ({a}, {b}) містить хоча б одну наявну в об’єкта {n}.",
  "Пара ознак ({a}, {b}) не містить жодної наявної в об’єкта {n}.",
  "Пара ознак ({a}, {b}) відсутня в об’єкта {n} повністю.",
  "Пара ознак ({a}, {b}) містить хоча б одну відсутню в об’єкта {n}.",
  "З пари ознак ({a}, {b}) в об’єкта {n} наявна тільки перша.",
  "З пари ознак ({a}, {b}) в об’єкта {n} наявна тільки друга.",
  "Хибно, що з пари ознак ({a}, {b}) в об’єкта {n} наявна тільки друга.",
  "Хибно, що з пари ознак ({a}, {b}) в об’єкта {n} наявна тільки перша."]]}
LEX = {
 "train": {"en": "red green round square smooth rough striped plain".split(),
           "uk": "червона зелена кругла квадратна гладка шорстка смугаста однотонна".split()},
 "held": {"en": "purple orange oval triangular glossy matte dotted checked".split(),
          "uk": "фіолетова помаранчева овальна трикутна глянсова матова крапчаста картата".split()}}
# Distinct labels are independent attributes, not mutually exclusive categories.
INSTRUCTION = {
 "en": "Treat property labels as independent tags, not mutually exclusive physical attributes. Use only the given facts and rules. 'Or' is inclusive. Evaluate the whole proposition: true if all compatible worlds satisfy it, false if all deny it, otherwise unknown. Reply exactly true, false or unknown.",
 "uk": "Сприймайте назви ознак як незалежні мітки, а не взаємовиключні фізичні властивості. Використовуйте лише подані факти та правила. «Або» включає випадок обох. Оцініть ціле судження: true, якщо воно істинне в усіх сумісних світах, false, якщо в усіх хибне, інакше unknown. Дайте рівно одне слово."}

def neg(x): return -x
def strong(a,b):
    return [min(a,b), neg(min(a,b)), max(a,b), neg(max(a,b)), min(-a,-b),
            max(-a,-b), min(a,-b), min(-a,b), -min(-a,b), -min(a,-b)]
def label(x): return {-1:"false",0:"unknown",1:"true"}[x]

def generate():
    for split in ("train","held"):
        names = ["Aven","Beren","Caden","Dorin"] if split=="train" else ["Eris","Fenn","Gavin","Halen"]
        families = [0,1] if split=="train" else [2,3]
        seq=0
        for fam,depth,rep,pa,pb in product(families,(1,2),range(2),(-1,0,1),(-1,0,1)):
            rng=random.Random(9834000+(0 if split=="train" else 100000)+seq)
            # Same world is used by all query forms and languages.
            n=names[seq%4]+str(seq+101)
            m=names[(seq+1)%4]+str(seq+501)
            perm=list(range(8));rng.shuffle(perm)
            a,b=perm[0],perm[1]
            lane_a=[perm[2],perm[3],a][-depth-1:]
            lane_b=[perm[4],perm[5],b][-depth-1:]
            facts=[];rules=[]
            for lane,status in [(lane_a,pa),(lane_b,pb)]:
                rules += list(zip(lane,lane[1:]))
                # Negative evidence requires a backwards inference through the same
                # number of rules; unknown has a matched distractor fact.
                if status==-1:
                    rules[-depth:]=[(y,x) for x,y in rules[-depth:]]
                    facts.append((n,lane[0],False))
                elif status==1:
                    facts.append((n,lane[0],True))
                else:
                    facts.append((m,lane[0],True))
                facts.append((m,lane[-1],True))
            facts.append((n,perm[6],True))
            facts.append((m,perm[7],False))
            # Check no duplicate clauses; both proof lanes independent.
            assert len(set(facts))==len(facts) and len(set(rules))==len(rules)
            ev=[("fact",*x) for x in facts]+[("rule",*x) for x in rules]
            rng.shuffle(ev)
            for lang in ("en","uk"):
                L=LEX[split][lang]
                sentences=[]
                for s in ev:
                    if s[0]=="fact":
                        _,who,t,positive=s
                        if lang=="en": sentences.append(f"{who} {'has' if positive else 'lacks'} tag {L[t]}.")
                        else: sentences.append(f"Об’єкт {who} {'має' if positive else 'не має'} мітку «{L[t]}».")
                    else:
                        _,x,y=s
                        if lang=="en": sentences.append(f"Every object with tag {L[x]} has tag {L[y]}.")
                        else: sentences.append(f"Кожен об’єкт із міткою «{L[x]}» має мітку «{L[y]}».")
                prefix=" ".join(sentences)+"\n"+INSTRUCTION[lang]+"\n"
                for op,form,truth in zip(OPS,FORMS[lang][fam],strong(pa,pb)):
                    q=form.format(n=n,a=(L[a] if lang=="en" else f"«{L[a]}»"),b=(L[b] if lang=="en" else f"«{L[b]}»"))
                    wid=f"{split}-{seq:03d}"
                    yield dict(id=f"{wid}/{lang}/{op}",split=split,group_id=wid,
                               language=lang, family=fam, depth=depth,
                               op=op, target=n, tags=[L[a],L[b]],
                               atomic=[label(pa),label(pb)],prompt=prefix+q+"\nAnswer:",answer=label(truth))
            seq+=1

def main():
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);arg=p.parse_args()
    arg.out.mkdir(parents=True,exist_ok=True)
    rows=list(generate()); stats={}
    for split in ("train","held"):
        selected=[r for r in rows if r["split"]==split]
        # Compact content: one copy of shared evidence per world/language.
        # Flattening exactly reconstructs the original individual prompts.
        packed=[]
        for i in range(0,len(selected),len(OPS)):
            part=selected[i:i+len(OPS)]
            meta={k:v for k,v in part[0].items() if k not in ("id","prompt","answer","op")}
            prefix=part[0]["prompt"].rsplit("\n",2)[0]+"\n"
            assert all(r["prompt"].rsplit("\n",2)[0]+"\n"==prefix for r in part)
            queries=[dict(id=r["id"],op=r["op"],question=r["prompt"].rsplit("\n",2)[1],answer=r["answer"]) for r in part]
            packed.append(dict(**meta,prefix=prefix,queries=queries))
        for i in range(0,len(packed),24):
            part=packed[i:i+24]
            files={f"{split}-{i//24:02d}.jsonl":part}
            if split=="held":
                files={f"held-input-{i//24:02d}.jsonl":[dict(group_id=r["group_id"],language=r["language"],prefix=r["prefix"],queries=[dict(id=q["id"],question=q["question"]) for q in r["queries"]]) for r in part],
                       f"held-key-{i//24:02d}.jsonl":[{**{k:v for k,v in r.items() if k not in ("prefix","queries")},"queries":[{k:v for k,v in q.items() if k!="question"} for q in r["queries"]]} for r in part]}
            for name,records in files.items():
                raw="".join(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n" for r in records).encode()
                (arg.out/name).write_bytes(raw)
                stats[name]={"groups":len(records),"queries":sum(len(r["queries"]) for r in records),"sha256":hashlib.sha256(raw).hexdigest()}
    (arg.out/"MANIFEST.json").write_text(json.dumps({"writer":WRITER,"license":"CC0-1.0","source":["BOARD 9834","Lab_Train#360"],"files":stats},indent=2)+"\n")
if __name__=="__main__":main()
