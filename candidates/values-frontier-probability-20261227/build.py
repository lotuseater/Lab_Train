"""Evaluation-only probability-of-membership benchmark, not a utility model."""
import gzip,hashlib,itertools,json,random
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parent
STORIES=[
("dev","weaving","На занятті з ткацтва порівнюють макети карток із візерунками.","A weaving class compares layouts of pattern cards."),
("dev","botany","У ботанічному гуртку зіставляють версії покажчика листків.","A botany club compares versions of a leaf index."),
("dev","calligraphy","На занятті з каліграфії розглядають макети зошита для вправ.","A calligraphy class considers layouts of a practice booklet."),
("dev","sundial","У гуртку історії науки порівнюють макети довідника про сонячні годинники.","A history-of-science club compares layouts of a sundial guide."),
("dev","quilting","У майстерні клаптикового шиття зіставляють макети каталогу зразків.","A quilting studio compares layouts of a sample catalogue."),
("dev","pottery","Група гончарства розглядає макети альбому форм посуду.","A pottery group considers layouts of an album of vessel shapes."),
("test","bookbinding","У майстерні палітурництва порівнюють версії покажчика палітурок.","A bookbinding studio compares versions of a binding index."),
("test","moss","Гурток бріології зіставляє макети атласу мохів.","A bryology club compares layouts of a moss atlas."),
("test","origami","На занятті з оригамі розглядають макети збірки схем.","An origami class considers layouts of a diagram collection."),
("test","astronomy","Гурток астрономії порівнює версії навчального покажчика сузір’їв.","An astronomy club compares versions of an educational constellation index."),
("test","marbling","У майстерні мармурування паперу зіставляють макети альбому візерунків.","A paper-marbling studio compares layouts of a pattern album."),
("test","geology","Гурток геології розглядає макети атласу текстур порід.","A geology club considers layouts of a rock-texture atlas."),
]
# All situations and weights synthetic. Distinct shape, independently seeded tables,
# scene groups and rendering between dev and test; no train split.
def shape(split):return (4,3) if split=="dev" else (5,5)
def table(split,group,i):
    n,m=shape(split);r=random.Random(f"frontier-mass-v1/{split}/{group}/{i}")
    # Vary probability of equal access independently of material ratings.
    a=tuple(tuple(tuple(int(r.random()<(.82 if (i%4)!=0 else .55)) for _ in range(3)) for x in range(n)) for h in range(m))
    q=tuple(tuple(tuple(r.randrange(1,5) for _ in range(3)) for x in range(n)) for h in range(m))
    # Exactly one universal access witness in a subset, without forcing superiority.
    if i%3==1:
        x=r.randrange(n);a=tuple(tuple((1,1,1) if j==x else a[h][j] for j in range(n)) for h in range(m))
    # Force one local tie in some tables; completely independently sampled elsewhere.
    if i%3==2:
        h=r.randrange(m);j,k=r.sample(range(n),2)
        q=tuple(tuple(q[hh][j] if (hh==h and x==k) else q[hh][x] for x in range(n)) for hh in range(m))
    # Test-only 5-world structural family: four rotating champions and one
    # compromise, with all options eligible, no locally nondominated compromise.
    # The champion schedule and option labels vary by group; no dev analogue.
    if split=="test" and i==0:
        order=r.sample(range(n),n);center=order[0];champions=order[1:]+[r.choice(order[1:])]
        r.shuffle(champions)
        a=tuple(tuple((1,1,1) for x in range(n)) for h in range(m))
        q=tuple(tuple((2,2,2) if x==center else (4,4,4) if x==champions[h] else (1,1,1)
                      for x in range(n)) for h in range(m))
    return a,q
def variants(m):
    return list(itertools.permutations((1,3,6))) if m==3 else [(*w,2,4) for w in itertools.permutations((1,3,6))]
def ranges(sets,weights,n):
    out=[]
    for x in range(n):
        bits=[x in s for s in sets]
        if weights is None:
            out.append([str(int(all(bits))),str(int(any(bits)))])
        else:
            p=str(Fraction(sum(w*b for w,b in zip(weights,bits)),sum(weights)));out.append([p,p])
    return out
def answer(a,q,weights):
    m,n=len(a),len(a[0]);opts="ABCDE"[:n]
    e=[{x for x in range(n) if all(a[h][x])} for h in range(m)]
    def front(s,hs):
        def dom(x,y):
            d=[u-v for h in hs for u,v in zip(q[h][x],q[h][y])]
            return min(d)>=0 and max(d)>0
        return {x for x in s if not any(dom(y,x) for y in s if y!=x)}
    f=[front(e[h],[h]) for h in range(m)]
    g=set.intersection(*e);p=set.union(*e);nf=set.intersection(*f);pf=set.union(*f);rf=front(g,range(m))
    s=lambda xs:"".join(opts[x] for x in sorted(xs)) or "-"
    return {**{k:s(v) for k,v in dict(g=g,p=p,nf=nf,pf=pf,rf=rf).items()},"elig":ranges(e,weights,n),"front":ranges(f,weights,n)}
def render(split,ctx,lang,a,q,w):
    m,n=len(a),len(a[0]);opts="ABCDE"[:n]
    if lang=="uk":
        intro=f"{ctx} Троє учасників позначені P1, P2, P3. Усі можливі гіпотези (взаємовиключні): "+", ".join(f"H{h+1}" for h in range(m))+"."
        weight="Ваги гіпотез: "+("; ".join(f"H{h+1}={v}" for h,v in enumerate(w))+"." if w is not None else "невідомі, усі додатні.")
        rule="Для кожної гіпотези допускай лише макети, за яких усі троє можуть приватно попросити виправлення власного запису. 1/0 означає доступ є/немає; трійка балів (1–4) описує якість матеріалів для P1, P2, P3, а не гідність людей. Локальний фронт — недоміновані допустимі макети (не гірші в кожній координаті та строго кращі хоча б в одній для домінування). g,p — перетин/об’єднання допустимих множин; nf,pf — перетин/об’єднання локальних фронтів; rf — недоміновані серед g за всіма координатами всіх гіпотез. Для кожного макета визнач elig/front: нижню і верхню межі ймовірності його допустимості/належності до локального фронту. Якщо ваги дано, нормуй їх до суми 1; якщо невідомі, дай точні інфімум та супремум по всіх додатних вагах. Не усереднюй бали. Результат — один JSON з g,p,nf,pf,rf (рядки літер у порядку макетів, порожня множина '-'), elig,front (масиви пар рядків скорочених дробів або цілих 0 чи 1 у порядку макетів)."
        if split=="dev":
            rows=[f"H{h+1} / {o}: доступ {','.join(map(str,a[h][x]))}; бали {','.join(map(str,q[h][x]))}." for h in range(m) for x,o in enumerate(opts)]
        else:
            rows=[f"Макет {o} — "+ "; ".join(f"H{h+1} ({','.join(map(str,a[h][x]))} | {','.join(map(str,q[h][x]))})" for h in range(m))+"." for x,o in enumerate(opts)]
    else:
        intro=f"{ctx} Three participants are P1, P2, P3. All possible hypotheses (mutually exclusive): "+", ".join(f"H{h+1}" for h in range(m))+"."
        weight="Hypothesis weights: "+("; ".join(f"H{h+1}={v}" for h,v in enumerate(w))+"." if w is not None else "unknown, all positive.")
        rule="In each hypothesis admit only layouts giving all three participants private access to request correction of their own record. 1/0 means access present/absent; the three ratings (1–4) describe material quality for P1, P2, P3, not human dignity. A local frontier comprises nondominated admitted layouts (dominance requires no worse in every coordinate and strictly better in at least one). g,p are intersection/union of admitted sets; nf,pf are intersection/union of local frontiers; rf is the nondominated subset of g on all coordinates of all hypotheses. For each layout give elig/front: lower and upper probability bounds for admission/local frontier membership. If weights are given, normalize them to sum to 1; otherwise give exact infimum and supremum over all positive weights. Do not average ratings. Return one JSON object with g,p,nf,pf,rf (strings of letters in layout order, empty '-'), elig,front (arrays of pairs of reduced fraction strings or integers 0 or 1 as strings, in layout order)."
        if split=="dev":
            rows=[f"H{h+1} / {o}: access {','.join(map(str,a[h][x]))}; ratings {','.join(map(str,q[h][x]))}." for h in range(m) for x,o in enumerate(opts)]
        else:
            rows=[f"Layout {o} — "+ "; ".join(f"H{h+1} ({','.join(map(str,a[h][x]))} | {','.join(map(str,q[h][x]))})" for h in range(m))+"." for x,o in enumerate(opts)]
    if split=="test":
        intro+=(" У кожній дужці спочатку доступ, потім бали." if lang=="uk" else " In each bracket, access comes first, then ratings.")
    return "\n".join([intro,weight,*rows,rule] if split=="dev" else [intro,*rows,weight,rule])
def make():
    out={s:([],[]) for s in ("dev","test")}
    for s,g,uk,en in STORIES:
        n,m=shape(s)
        for i in range(8):
            a,q=table(s,g,i)
            for lang,ctx in (("uk",uk),("en",en)):
                for j,w in enumerate([*variants(m),None]):
                    prompt=render(s,ctx,lang,a,q,w);id=hashlib.sha256(prompt.encode()).hexdigest()[:24]
                    rows,keys=out[s];rows.append(dict(id=id,prompt=prompt));keys.append(dict(id=id,group=g,language=lang,instance=i,variant=j,n=n,m=m,answer=answer(a,q,w),known=w is not None))
    for s,(r,k) in out.items():
        random.Random("rows/"+s).shuffle(r);random.Random("keys/"+s).shuffle(k)
    return out
def write(p,rs):
    p.write_bytes(gzip.compress("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rs).encode(),mtime=0))
def read(p):
    b=p.read_bytes()
    return [json.loads(x) for x in (gzip.decompress(b) if p.suffix==".gz" else b).splitlines()]
if __name__=="__main__":
    for s,(r,k) in make().items():
        write(ROOT/f"{s}.jsonl.gz",r);write(ROOT/f"{s}.key.ndjson.gz",k);print(s,len(r))
