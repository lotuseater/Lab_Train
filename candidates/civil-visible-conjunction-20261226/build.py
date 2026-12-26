import gzip,hashlib,itertools,json,random
from pathlib import Path
from stories import STORIES
ROOT=Path(__file__).resolve().parent
def write(path,rows):
    b="".join(json.dumps(x,ensure_ascii=False,sort_keys=True)+"\n" for x in rows).encode()
    path.write_bytes(gzip.compress(b,mtime=0) if path.suffix==".gz" else b)
def read(path):
    b=path.read_bytes();return [json.loads(x) for x in (gzip.decompress(b) if path.suffix==".gz" else b).splitlines()]
def sources(g):
    r=random.Random("visible-conjunction:"+g)
    return [g[:2].upper()+str(x) for x in r.sample(range(100,1000),4)]
def prompt(split,lang,t,a,b,c,d,u,v,w,z):
    context,p,n,q,other=t
    if lang=="uk":
        old=f'08:00, {a}: «{p}»'
        upd=[f'10:00, {a}: «Підтверджую свій ранковий запис: {p}»',f'10:00, {a}: «Свій ранковий запис відкликаю. Нового висновку не маю».',f'10:00, {a}: «Замінюю ранкову заяву: {n}»'][u]
        second=f'09:00, {b}: «{q if v else "Щодо другої обставини висновку не маю."}»'
        indep=f'09:30, {c}: «{p if w else other}» (власне спостереження).'
        relay=f'11:00, {d}: «{p if z else q}» (лише пересланий запис {a if z else b} з { "08:00" if z else "09:00"}; власних свідчень немає).' if z or v else f'11:00, {d}: «Щодо другої обставини висновку не маю» (переказ запису {b}; власних свідчень немає).'
        lines=[old,second,indep,upd,relay] if split=="dev" else [relay,upd,old,indep,second]
        lead="Умовний архів: застосовуй лише наведені записи; пізніша заява того самого джерела замінює його попередню, переказ не є окремим свідченням. Решта записів — власні свідчення зазначених джерел."
        ask=f'Станом на 12:00 перевір кон’юнкцію двох обставин: (1) «{p}» (2) «{q}».'
        rule="Для кожної обставини вкажи всі чинні первинні коди джерел за твердження (p1,p2) та проти нього (n1,n2). Не домислюй невідомого. Підтримка кон’юнкції є лише за підтримки обох; спростування є за спростування хоча б однієї. status: S лише підтримка, R лише спростування, C обидва, U жодне. Відповідь — один JSON-об’єкт з полями p1,n1,p2,n2 (масиви кодів без повторів) і status (рядок)."
    else:
        old=f'08:00, {a}: “{p}”'
        upd=[f'10:00, {a}: “I stand by my morning entry: {p}”',f'10:00, {a}: “I withdraw my morning entry. I have no new finding.”',f'10:00, {a}: “Replace my morning statement with this: {n}”'][u]
        second=f'09:00, {b}: “{q if v else "I have no finding on the second circumstance."}”'
        indep=f'09:30, {c}: “{p if w else other}” (own observation).'
        relay=f'11:00, {d}: “{p if z else q}” (only a forwarded entry from {a if z else b} at {"08:00" if z else "09:00"}; no observation of their own).' if z or v else f'11:00, {d}: “I have no finding on the second circumstance” (retelling {b}’s entry; no observation of their own).'
        lines=[old,second,indep,upd,relay] if split=="dev" else [relay,upd,old,indep,second]
        lead="Consider this fictional archive: use only the records shown. A later statement from the same source replaces its earlier entry; a retelling is not a separate observation. All other entries are first-hand reports by the stated sources."
        ask=f'At noon, assess the conjunction of two circumstances: (1) “{p}” (2) “{q}”.'
        rule="For each circumstance, list every live original source code for (p1,p2) and against (n1,n2) the claim. Do not infer missing facts. The conjunction has support only if both are supported; it has refutation if either is refuted. status: S support only, R refutation only, C both, U neither. Answer with one JSON object with fields p1,n1,p2,n2 (arrays of source codes without repetitions) and status (string)."
    if split=="test":
        # Distinct held wording family, reverse/mixed chronology and role constructions.
        if lang=="uk":
            old=f'Первісне повідомлення від {a} (8 ранку): {p}'
            upd=[f'О десятій від {a} надійшло підтвердження: {p}',f'О десятій джерело {a} відкликало попереднє твердження без заміни.',f'О десятій джерело {a} подало виправлення: {n}'][u]
            second=f'За записом {b} від 9 ранку: {q if v else "Про другу обставину нічого не встановлено."}'
            indep=f'О пів на десяту {c} засвідчує з власного досвіду: {p if w else other}'
            relay=f'Об 11-й {d} не подає власного спостереження, а повторює повідомлення {a if z else b}: {p if z else q if v else "Про другу обставину нічого не встановлено."}'
        else:
            old=f'Original entry submitted by {a}, 8 a.m.: {p}'
            upd=[f'At ten, the initial finding was reaffirmed by {a}: {p}',f'At ten, the earlier assertion was withdrawn by {a} without a replacement.',f'At ten, {a} filed a correction to the initial entry: {n}'][u]
            second=f'According to {b}’s 9 a.m. entry: {q if v else "Nothing was established about the second circumstance."}'
            indep=f'At half past nine, {c} gives a first-hand account: {p if w else other}'
            relay=f'At eleven, {d} offers no observation of their own, merely repeating the earlier entry from {a if z else b}: {p if z else q if v else "Nothing was established about the second circumstance."}'
        lines=[relay,upd,old,indep,second]
    # Split-specific layout: chronological log versus latest-first account plus explicit timestamps.
    return "\n".join([context,lead,*lines,ask,rule])
def make():
    data={s:([],[]) for s in ("dev","test")}
    for g,s,uk,en in STORIES:
        a,b,c,d=sources(g)
        for lang,t in (("uk",uk),("en",en)):
            for u,v,w,z in itertools.product(range(3),range(2),range(2),range(2)):
                pos=([a] if u==0 else [])+([c] if w else [])
                neg=[a] if u==2 else []
                second=[b] if v else []
                # Four-valued conjunction (support, refutation), no closed-world assumption.
                status={(True,False):"S",(False,True):"R",(True,True):"C",(False,False):"U"}[bool(pos and second),bool(neg)]
                id=hashlib.sha256(f"{g}:{lang}:{u}:{v}:{w}:{z}".encode()).hexdigest()[:24]
                p,k=data[s]
                p.append(dict(id=id,prompt=prompt(s,lang,t,a,b,c,d,u,v,w,z)))
                k.append(dict(id=id,group=g,language=lang,axes=[u,v,w,z],sources=[a,b,c,d],answer=dict(p1=sorted(pos),n1=neg,p2=second,n2=[],status=status)))
    for s,(p,k) in data.items():
        random.Random("visible-conj:"+s).shuffle(p)
        random.Random("visible-conj:"+s).shuffle(k)
    return data
if __name__=="__main__":
    for s,(p,k) in make().items():
        write(ROOT/f"{s}.jsonl.gz",p);write(ROOT/f"{s}.key.ndjson",k)
