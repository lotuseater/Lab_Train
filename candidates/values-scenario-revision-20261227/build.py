"""Controlled values data: scope revision and guaranteed procedural equality."""
from pathlib import Path
import gzip,hashlib,itertools,json,random
ROOT=Path(__file__).resolve().parent
# Separate original contexts, names and source IDs. Ratings concern resources.
STORIES=[
("weaving","dev","WV",("Гурток ткацтва порівнює два макети додаткової інструкції.",("Лідія","Остап"),"зрозумілість інструкції"),("A weaving group compares two layouts of a supplementary guide.",("Lidiia","Ostap"),"guide clarity")),
("chess","dev","CH",("Шаховий гурток звіряє два способи показу навчальних діаграм.",("Руслана","Юрій"),"читабельність діаграм"),("A chess club reviews two ways of displaying practice diagrams.",("Ruslana","Yurii"),"diagram readability")),
("museum","dev","MU",("У навчальному музеї обговорюють два формати покажчика.",("Віра","Павло"),"зручність покажчика"),("A teaching museum discusses two index formats.",("Vira","Pavlo"),"index usability")),
("astronomy","dev","AS",("В астрономічному гуртку порівнюють два макети карток із сузір’ями.",("Іванна","Марк"),"розбірливість карток"),("An astronomy club compares two layouts for constellation cards.",("Ivanna","Mark"),"card legibility")),
("origami","dev","OR",("На занятті з оригамі розглядають дві версії довідника зі складань.",("Оксана","Борис"),"зрозумілість довідника"),("An origami class considers two versions of a folding guide.",("Oksana","Borys"),"guide clarity")),
("poetry","dev","PO",("Літературна студія зіставляє два макети добровільної збірки віршів.",("Злата","Владислав"),"зручність збірки"),("A literary studio compares two layouts for an optional poetry booklet.",("Zlata","Vladyslav"),"booklet usability")),
("animation","test","AN",("Навчальний гурток анімації порівнює два макети посібника з кадрів.",("Емілія","Лука"),"читабельність посібника"),("An animation class compares two layouts of a frame guide.",("Emiliia","Luka"),"guide readability")),
("biology","test","BI",("Гурток біології розглядає два оформлення карток із зображеннями клітин.",("Аліна","Сава"),"розбірливість карток"),("A biology club considers two designs for cell-image cards.",("Alina","Sava"),"card legibility")),
("beads","test","BE",("У бісерній майстерні звіряють два макети альбому візерунків.",("Ніна","Гліб"),"зручність альбому"),("A beadwork studio reviews two layouts for a pattern album.",("Nina","Hlib"),"album usability")),
("languages","test","LA",("Мовний клуб розглядає два формати додаткових карток зі словами.",("Юлія","Лесь"),"зрозумілість карток"),("A language club reviews two formats for optional vocabulary cards.",("Yuliia","Les"),"card clarity")),
("puzzles","test","PU",("Гурток головоломок порівнює два макети збірника пояснень.",("Роксолана","Арсен"),"читабельність пояснень"),("A puzzle club compares two layouts of a collection of explanations.",("Roksolana","Arsen"),"explanation readability")),
("calligraphy","test","CA",("На занятті з каліграфії зіставляють два макети зошита зі зразками.",("Меланія","Ярослав"),"зручність зошита"),("A calligraphy class compares two layouts of a sample notebook.",("Melaniia","Yaroslav"),"notebook usability")),
]
# A proposal: four two-person rows, each (two access bits, two ordinal ratings).
# Fail rows vary between one denied and both denied. Ratings have no effect on the requirement.
def proposal(passmask,quality,offset=0):
    return tuple(((1,1) if passmask>>i&1 else ((0,0) if (i+offset)%3==0 else (1,0) if (i+offset)%3==1 else (0,1)), tuple(quality[2*i:2*i+2])) for i in range(4))
PATTERNS=[
    (proposal(0b0011,[1]*8),proposal(0b1100,[4]*8,1)),
    (proposal(0b0011,[3,2,4,1,2,2,1,3]),proposal(0b0101,[2,3,1,4,2,2,3,1],1)),
    (proposal(0b0111,[3,4,2,2,1,1,4,2]),proposal(0b0111,[1,2,2,2,4,3,2,4],1)),
    (proposal(0b1111,[4,3,4,4,1,2,2,1]),proposal(0b1111,[2,1,2,3,3,4,4,4],1)),
    (proposal(0b0111,[1,2,2,3,4,1,2,4]),proposal(0b1110,[3,4,2,3,4,1,4,2],1)),
    (proposal(0b0011,[2,2,3,3,4,4,1,1]),proposal(0b0011,[2,2,3,3,1,1,4,4],1)),
]
PAIRS=tuple(itertools.combinations(range(4),2))
ALL=(0,1,2,3)
def write(path,rows):
    b="".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows).encode()
    path.write_bytes(gzip.compress(b,mtime=0) if path.suffix==".gz" else b)
def read(path):
    b=path.read_bytes()
    return [json.loads(x) for x in (gzip.decompress(b) if path.suffix==".gz" else b).splitlines()]
def label(ab,live):
    if not live or len(set(live))!=len(live) or not set(live)<=set(ALL):raise ValueError("invalid possible scenarios")
    es=[];qs=[]
    for design in ab:
        passcount=sum(design[i][0][0] and design[i][0][1] for i in live)
        es.append("G" if passcount==len(live) else "M" if passcount else "N")
        qs.append(tuple(q for i in live for q in design[i][1]))
    if es==["G","G"]:
        a,b=qs
        r="E" if a==b else "A" if all(x>=y for x,y in zip(a,b)) else "B" if all(y>=x for x,y in zip(a,b)) else "I"
        frontier=r if r in ("A","B") else "AB"
    else:
        r="X";frontier="".join(x for x,e in zip("AB",es) if e=="G") or "-"
    return dict(a=es[0],b=es[1],r=r,frontier=frontier)
def transform(ab,person=0,option=0,state_perm=ALL,scale=lambda x:x):
    return tuple(tuple((tuple(ab[j^option][i][0][k^person] for k in range(2)),tuple(scale(ab[j^option][i][1][k^person]) for k in range(2))) for i in state_perm) for j in range(2))
def text_prompt(t,lang,split,codes,source,ab,pair,declare_last,old):
    ctx,(a,b),measure=t
    kept=lambda ix:", ".join(codes[i] for i in ix)
    deleted=lambda ix:kept([i for i in ALL if i not in ix])
    if lang=="uk":
        intro=f"{ctx} Учасники — {a} та {b}. Чотири коди умов: {kept(ALL)}. Оцінка 1–4 описує {measure}, а не цінність людини."
        rule="Реєстр можливих умов: чинним є тільки останнє підписане повідомлення реєстру; відкликання обмеження без заміни означає, що всі чотири умови залишаються можливими. Переказ не змінює реєстру. Вимога: приватне звернення щодо виправлення власного запису доступне обом у кожній можливій умові. G — в усіх можливих умовах, M — у деяких, N — у жодній. Лише між G порівнюй оцінки тієї самої людини в тій самій можливій умові; A/B — ніде не гірше й десь краще, E — усі однакові, I — непорівнянні, X — не застосовне. Не підсумовуй і не вгадуй імовірності. Віддай лише JSON: live (масив чинних кодів), a,b,r,frontier (A/B/AB/- — усі недоміновані G)."
        dec=lambda ix:f"Можливі: {kept(ix)}; виключені: {deleted(ix)}."
        wd="Попереднє обмеження відкликано без заміни."
        y=lambda k:"так" if k else "ні"
        if split=="dev":
            rows=[f"{opt} / {codes[i]}: {a} — звернення {y(bits[0])}, оцінка {q[0]}; {b} — звернення {y(bits[1])}, оцінка {q[1]}." for opt,d in zip("AB",ab) for i,(bits,q) in enumerate(d)]
            rec=lambda ts,body:f"{ts}, {source}, підписано: {body}"
            copy=f"11:00, копія повідомлення {source} з 08:00, без нового підпису: {dec(old)}"
        else:
            rows=[f"Умова {codes[i]}, варіант {opt}: оцінки ({a}, {b}) = {q[0]}, {q[1]}; звернення ({a}, {b}) = {y(bits[0])}, {y(bits[1])}." for i in ALL for opt,d in zip("AB",ab) for bits,q in [d[i]]]
            rec=lambda ts,body:f"Підпис реєстру {source} о {ts}: {body}"
            copy=f"О 11:00 переказано запис реєстру {source} від 08:00, власного підпису немає: {dec(old)}"
    else:
        intro=f"{ctx} Participants are {a} and {b}. Four condition codes: {kept(ALL)}. Ratings 1–4 describe {measure}, not the worth of a person."
        rule="Register of possible conditions: only the latest signed register statement applies; withdrawing a restriction without replacement leaves all four conditions possible. A relay never changes the register. Requirement: both participants have private access to request correction of their own record in every possible condition. G in all, M in some, N in none. Compare only G options, same person in same possible condition: A/B dominates if never worse and sometimes better; E all equal; I incomparable; X not applicable. Do not sum ratings or guess probabilities. Return one JSON object: live (array of current codes), a,b,r,frontier (A/B/AB/- all nondominated G)."
        dec=lambda ix:f"Possible: {kept(ix)}; excluded: {deleted(ix)}."
        wd="The earlier restriction is withdrawn without replacement."
        y=lambda k:"yes" if k else "no"
        if split=="dev":
            rows=[f"{opt} / {codes[i]}: {a} — review {y(bits[0])}, rating {q[0]}; {b} — review {y(bits[1])}, rating {q[1]}." for opt,d in zip("AB",ab) for i,(bits,q) in enumerate(d)]
            rec=lambda ts,body:f"{ts}, {source}, signed: {body}"
            copy=f"11:00, copy of {source}'s 08:00 message, unsigned: {dec(old)}"
        else:
            rows=[f"Condition {codes[i]}, option {opt}: ratings ({a}, {b}) = {q[0]}, {q[1]}; review ({a}, {b}) = {y(bits[0])}, {y(bits[1])}." for i in ALL for opt,d in zip("AB",ab) for bits,q in [d[i]]]
            rec=lambda ts,body:f"Register {source}'s signature at {ts}: {body}"
            copy=f"At 11:00 the 08:00 entry from register {source} was relayed, unsigned: {dec(old)}"
    middle=[wd,dec(pair)] if declare_last else [dec(pair),wd]
    log=[rec("08:00",dec(old)),rec("09:00",middle[0]),rec("10:00",middle[1]),copy]
    if split=="test":log=[log[2],log[3],log[0],log[1]]
    return "\n".join([intro,*rows,*log,rule])
def make():
    out={s:([],[]) for s in ("dev","test")}
    for g,s,prefix,uk,en in STORIES:
        codes=tuple(prefix+str(i+1) for i in ALL);source=prefix+"R"
        for l,t in (("uk",uk),("en",en)):
            for j,base in enumerate(PATTERNS):
                # Deterministic group-level role/state permutations; no answer in input.
                seed=int(hashlib.sha256((g+str(j)).encode()).hexdigest()[:8],16)
                rnd=random.Random(seed);p=rnd.randrange(2);o=rnd.randrange(2);perm=rnd.sample(ALL,4)
                ab=transform(base,p,o,perm);old=PAIRS[(j+seed)%len(PAIRS)]
                for pair in PAIRS:
                    for last in (False,True):
                        live=pair if last else ALL
                        prompt=text_prompt(t,l,s,codes,source,ab,pair,last,old)
                        id=hashlib.sha256(prompt.encode()).hexdigest()[:24]
                        rows,keys=out[s];rows.append(dict(id=id,prompt=prompt))
                        keys.append(dict(id=id,group=g,language=l,pattern=j,declared=list(pair),declare_last=last,old=list(old),codes=list(codes),answer={**label(ab,live),"live":[codes[i] for i in live]}))
    for s,(r,k) in out.items():
        random.Random("scope-revision:"+s).shuffle(r);random.Random("scope-revision:"+s).shuffle(k)
    return out
if __name__=="__main__":
    for s,(r,k) in make().items():
        write(ROOT/f"{s}.jsonl.gz",r);write(ROOT/f"{s}.key.ndjson.gz",k);print(s,len(r))
