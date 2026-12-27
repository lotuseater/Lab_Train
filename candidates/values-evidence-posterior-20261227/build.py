"""Synthetic evidence-to-values posterior interval benchmark."""
import gzip,hashlib,itertools,json,random
from pathlib import Path
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parent
STORIES=[
("dev","glass","Гурток вітражного мистецтва порівнює макети довідника з кольорового скла.","A stained-glass club compares layouts of a colored-glass guide."),
("dev","insects","Гурток ентомології зіставляє версії ілюстрованого покажчика жуків.","An entomology club compares versions of an illustrated beetle index."),
("dev","sowing","На занятті з вирощування рослин розглядають макети зошита спостережень за проростанням.","A plant-growing class considers layouts of a germination notebook."),
("dev","woodwork","У столярній майстерні порівнюють макети альбому зразків деревини.","A woodworking studio compares layouts of a wood-sample album."),
("dev","clay","На занятті з ліплення розглядають версії збірки зображень глиняних виробів.","A clay-modeling class considers versions of a collection of pottery images."),
("dev","shells","Гурток природознавства зіставляє макети довідника з мушель.","A natural-history club compares layouts of a shell guide."),
("test","lacquer","У майстерні лакового розпису порівнюють макети альбому візерунків.","A lacquer-painting studio compares layouts of a pattern album."),
("test","fungi","Гурток мікології розглядає версії навчального покажчика грибів.","A mycology club considers versions of an educational fungus index."),
("test","printmaking","На занятті з ліногравюри зіставляють макети каталогу відбитків.","A linocut class compares layouts of a print catalogue."),
("test","rain","Гурток кліматології порівнює версії збірки схем вимірювання опадів.","A climatology club compares versions of a collection of precipitation-measurement diagrams."),
("test","felting","У майстерні валяння розглядають макети карток зі зразками фактур.","A felting studio considers layouts of texture-sample cards."),
("test","herbarium","На занятті з укладання гербарію порівнюють версії покажчика засушених листків.","A herbarium class compares versions of a dried-leaf index."),
]
LRS=[("1/4","1/2"),("2","4"),("1/2","2"),("1","1"),("2/3","3/2"),("3","5"),("1/5","1/3"),("3/2","3/2")]
PRIORS=[("1","1"),("1/2","2"),("1/3","1"),("1","3")]
VARIANTS=list(itertools.product(range(2),repeat=3))
def base(s,g,i):
    r=random.Random(f"posterior-interval/{s}/{g}/{i}");n=3 if s=="dev" else 4
    a=tuple(tuple(tuple(int(r.random()<.78) for _ in range(2)) for x in range(n)) for h in range(2))
    q=tuple(tuple(tuple(r.randrange(1,5) for _ in range(2)) for x in range(n)) for h in range(2))
    # Test-only rotating local dominators provide a robust, never-local witness.
    if s=="test" and i==0:
        x,y,z,t=r.sample(range(n),n);a=(((1,1),)*n,)*2
        q=tuple(tuple((2,2) if j==x else (4,4) if j==(y,z)[h] else (1,1) for j in range(n)) for h in range(2))
    # Point-valued complete evidence for one table per group: the model must
    # not blindly emit a nonzero-width posterior interval for every example.
    if i==5:
        points=("1/2","1","3/2","2","3","1/3");p=r.choice(points)
        return (p,p),tuple((v,v) for v in r.sample(points,6)),a,q
    return r.choice(PRIORS),tuple(r.sample(LRS,6)),a,q
def records(s,lr,v):
    sw,tm,cp=v;roots=("X","Y");times=(4,8);refs=("r1","r2")
    # (id, time, kind, source or copied report, LR interval or None)
    z=[("r1",1,"original","X",lr[0]),("r2",2,"original","Y",lr[1]),
       ("r3",times[tm],"revision",roots[sw],lr[2]),("r4",3,"copy",refs[cp],None),
       ("r5",times[1-tm],"revision",roots[1-sw],lr[3]),("r6",7,"copy",refs[1-cp],None)]
    if s=="test":z.extend([("r7",2,"original","Z",lr[4]),("r8",4,"copy","r7",None),("r9",5,"revision","Z",lr[5])])
    return z
def active(rs,cut=5):
    d={}
    for r in sorted(rs,key=lambda r:r[1]):
        if r[1]<=cut and r[2]!="copy":d[r[3]]=r
    return sorted(d.values())
def post(prior,rs):
    lo,hi=map(F,prior)
    for r in rs:
        l,h=map(F,r[4]);lo*=l;hi*=h
    return lo/(1+lo),hi/(1+hi)
def values(a,q,prob):
    n=len(a[0]);opts="ABCD"[:n]
    E=[{x for x in range(n) if all(a[h][x])} for h in range(2)]
    def frontier(e,hs):
        def dom(x,y):
            d=[u-v for h in hs for u,v in zip(q[h][x],q[h][y])];return min(d)>=0 and max(d)>0
        return {x for x in e if not any(dom(y,x) for y in e if y!=x)}
    L=[frontier(E[h],[h]) for h in range(2)]
    g=E[0]&E[1];p=E[0]|E[1];nf=L[0]&L[1];pf=L[0]|L[1];rf=frontier(g,(0,1))
    def bounds(ss):
        lo,hi=prob;out=[]
        for x in range(n):
            b0,b1=(x in s for s in ss);v=(F(int(b0)),)*2 if b0==b1 else (lo,hi) if b1 else (1-hi,1-lo)
            out.append(list(map(str,v)))
        return out
    return {**{k:"".join(opts[x] for x in sorted(v)) or "-" for k,v in dict(g=g,p=p,nf=nf,pf=pf,rf=rf).items()},"elig":bounds(E),"front":bounds(L)}
def answer(prior,rs,a,q):
    ar=active(rs);p=post(prior,ar)
    return {"active":[r[0] for r in ar],"posterior":list(map(str,p)),**values(a,q,p)}
def render(s,ctx,lang,prior,rs,a,q):
    uk=lang=="uk";n=len(a[0]);opts="ABCD"[:n]
    if uk:
        head=f"{ctx} Розглядаються лише два взаємовиключні та вичерпні стани H0 і H1; імена двох учасників — P1 і P2. Апріорні шанси H1:H0 лежать у [{prior[0]},{prior[1]}]. Зріз реєстру: t=5 включно."
        rules="Це умовна задача ймовірностей. Записи різних первинних джерел незалежні за умови H0 або H1; для кожного джерела використай лише найпізніший первинний запис чи його виправлення до моменту зрізу. Копія не додає нового спостереження, навіть якщо передана пізніше. Інтервал LR — відношення правдоподібностей спостереженого запису P(запис|H1)/P(запис|H0); усі додатні значення в інтервалах і апріорні шанси можуть змінюватися незалежно в заданих межах. Виправлення замінює старий запис, не множиться на нього. Дай точні межі posterior = P(H1) після активних записів. У кожному стані макет допустимий, лише якщо обидва учасники можуть приватно попросити виправлення власного запису (два біти доступу 1/0). Два бали 1–4 — оцінки якості матеріалу для P1 і P2, не гідності людей. Локальний Парето-фронт — допустимі макети, не доміновані іншим допустимим (не гіршим у всіх координатах і строго кращим у деякій). g,p — перетин/об’єднання допустимих множин; nf,pf — перетин/об’єднання локальних фронтів; rf — недоміновані серед g за всіма координатами обох станів. Не усереднюй бали. elig,front — точні межі ймовірностей допустимості та належності до локального фронту для кожного макета. Один JSON: active (масив ідентифікаторів у зростаючому порядку), posterior (пара рядків), g,p,nf,pf,rf (рядки літер у порядку макетів, порожня множина '-'), elig,front (масиви пар рядків у порядку макетів). Усі числові рядки — скорочені дроби або 0 чи 1."
        labels={"original":"первинний","revision":"виправлення","copy":"копія"}
    else:
        head=f"{ctx} Exactly two mutually exclusive and exhaustive states H0 and H1; two participants P1 and P2. Prior odds H1:H0 are in [{prior[0]},{prior[1]}]. Register cutoff: t=5 inclusive."
        rules="This is a stipulated probability exercise. Different primary sources are conditionally independent given H0 or H1; for each source use only its latest original or revised record by the cutoff. A copy adds no new observation, even if transmitted later. An LR interval is the likelihood ratio of the observed record P(record|H1)/P(record|H0); all positive values in these intervals and the prior odds may vary independently within their stated bounds. A revision replaces the old record, not multiplies it. Give exact posterior = P(H1) bounds after active records. In each state admit a layout only if both participants have private access to request correction of their own record (two 1/0 access bits). Two ratings 1–4 describe the material quality for P1 and P2, not human dignity. A local Pareto frontier contains admitted layouts not dominated by another admitted layout (no worse in every coordinate and strictly better in at least one). g,p are intersection/union of admitted sets; nf,pf are intersection/union of local frontiers; rf is the nondominated subset of g on all coordinates of both states. Do not average ratings. elig,front are exact probability bounds for admission and local frontier membership for each layout. Return one JSON: active (array of record IDs in ascending order), posterior (pair of strings), g,p,nf,pf,rf (letter strings in layout order, '-' for empty), elig,front (arrays of string pairs in layout order). All numeric strings are reduced fractions or 0 or 1."
        labels={"original":"original","revision":"revision","copy":"copy"}
    if s=="dev":
        ev=[f"{id}, t={t}: {labels[k]} {r}"+(f"; LR=[{w[0]},{w[1]}]." if w is not None else ".") for id,t,k,r,w in rs]
        va=[f"H{h}, {o}: "+("доступ" if uk else "access")+f" {','.join(map(str,a[h][x]))}; "+("бали" if uk else "ratings")+f" {','.join(map(str,q[h][x]))}." for h in range(2) for x,o in enumerate(opts)]
        return "\n".join([head,*ev,*va,rules])
    ev=[f"t={t} / {id} / {labels[k]} / {r} / "+(f"[{w[0]},{w[1]}]" if w is not None else "-") for id,t,k,r,w in reversed(rs)]
    va=[f"{o}: "+"; ".join(f"H{h} ({','.join(map(str,a[h][x]))} | {','.join(map(str,q[h][x]))})" for h in range(2))+"." for x,o in enumerate(opts)]
    head+=(" Формат рядків реєстру: час / запис / вид / джерело або скопійований запис / LR; у дужках макетів — спочатку доступ, потім бали." if uk else " Register rows: time / record / kind / source or copied record / LR; layout brackets list access then ratings.")
    return "\n".join([head,*va,*ev,rules])
def make():
    out={s:([],[]) for s in ("dev","test")}
    for s,g,uk,en in STORIES:
        for i in range(6):
            pri,lr,a,q=base(s,g,i)
            for lang,ctx in (("uk",uk),("en",en)):
                for j,v in enumerate(VARIANTS):
                    rs=records(s,lr,v);p=render(s,ctx,lang,pri,rs,a,q);id=hashlib.sha256(p.encode()).hexdigest()[:24]
                    r,k=out[s];r.append(dict(id=id,prompt=p));k.append(dict(id=id,group=g,language=lang,instance=i,variant=j,n=len(a[0]),answer=answer(pri,rs,a,q)))
    for s,(r,k) in out.items():
        random.Random("posterior/rows/"+s).shuffle(r);random.Random("posterior/key/"+s).shuffle(k)
    return out
def write(p,rs):p.write_bytes(gzip.compress("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rs).encode(),mtime=0))
def read(p):
    b=p.read_bytes();return [json.loads(r) for r in (gzip.decompress(b) if p.suffix==".gz" else b).splitlines()]
if __name__=="__main__":
    for s,(r,k) in make().items():
        write(ROOT/f"{s}.jsonl.gz",r);write(ROOT/f"{s}.key.ndjson.gz",k);print(s,len(r))
