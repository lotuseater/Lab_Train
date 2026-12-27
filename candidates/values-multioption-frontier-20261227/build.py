"""Three-option values mathematics, with exact frontiers and dominance witnesses."""
import gzip,hashlib,itertools,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OPTIONS="ABC";ALL=tuple(range(4));PAIRS=tuple(itertools.combinations(ALL,2))
# New fictional scenes, different names/code prefixes, no human-worth rating.
STORIES=[
("ceramics","dev","CE",("Гурток розпису кераміки порівнює три макети довідника з орнаментів.",("Валентина","Яків"),("читабельність","зручність пошуку")),("A ceramic-painting group compares three ornament-guide layouts.",("Valentyna","Yakiv"),("readability","ease of lookup"))),
("printing","dev","PR",("У друкарській майстерні розглядають три макети додаткового зошита зі шрифтами.",("Алла","Віктор"),("розбірливість","зручність зіставлення")),("A printing studio considers three layouts of an optional type-sample notebook.",("Alla","Viktor"),("legibility","ease of comparison"))),
("mineral","dev","MI",("Гурток мінералогії зіставляє три версії ілюстрованого покажчика.",("Оксана","Віталій"),("зрозумілість ілюстрацій","зручність навігації")),("A mineralogy club compares three versions of an illustrated index.",("Oksana","Vitalii"),("illustration clarity","ease of navigation"))),
("dance","dev","DA",("Танцювальний гурток розглядає три макети зошита з нотатками про ритм.",("Єлизавета","Ростислав"),("читабельність нотаток","зручність покажчика")),("A dance group reviews three layouts of a rhythm-notes booklet.",("Yelyzaveta","Rostyslav"),("note readability","index usability"))),
("embroidery","dev","EM",("У вишивальній майстерні порівнюють три макети навчальних карток.",("Беата","Любомир"),("розбірливість схем","зручність пошуку")),("An embroidery studio compares three layouts of educational cards.",("Beata","Liubomyr"),("diagram legibility","ease of lookup"))),
("birds","dev","BD",("Гурток спостереження за птахами зіставляє три макети навчального атласу.",("Влада","Адам"),("зрозумілість зображень","зручність навігації")),("A birdwatching club compares three layouts of an educational atlas.",("Vlada","Adam"),("image clarity","ease of navigation"))),
("mosaic","test","MS",("У мозаїчній майстерні обговорюють три макети альбому зі зразками.",("Елеонора","Лук’ян"),("читабельність схем","зручність порівняння")),("A mosaic studio discusses three layouts of a sample album.",("Eleonora","Lukian"),("diagram readability","ease of comparison"))),
("weather","test","WE",("Гурток метеорології розглядає три макети навчальних схем хмар.",("Лариса","Аркадій"),("зрозумілість схем","зручність пошуку")),("A meteorology club considers three layouts of educational cloud diagrams.",("Larysa","Arkadii"),("diagram clarity","ease of lookup"))),
("paper","test","PA",("У паперовій майстерні зіставляють три макети довідника з декоративних зразків.",("Клавдія","Северин"),("розбірливість зразків","зручність покажчика")),("A papercraft studio compares three layouts of a decorative sample guide.",("Klavdiia","Severyn"),("sample legibility","index usability"))),
("history","test","HI",("Гурток історії порівнює три макети додаткової збірки хронологій.",("Рената","Гнат"),("читабельність хронологій","зручність навігації")),("A history club compares three layouts of a supplementary chronology booklet.",("Renata","Hnat"),("chronology readability","ease of navigation"))),
("lettering","test","LE",("На занятті з летерингу обговорюють три макети карток зі зразками літер.",("Ліана","Маркіян"),("розбірливість літер","зручність зіставлення")),("A lettering class discusses three layouts of letter-sample cards.",("Liana","Markiian"),("letter legibility","ease of comparison"))),
("diatoms","test","DI",("Гурток мікроскопії розглядає три макети покажчика навчальних зображень водоростей.",("Естер","Станіслав"),("зрозумілість зображень","зручність пошуку")),("A microscopy club reviews three layouts of an index of educational algae images.",("Ester","Stanislav"),("image clarity","ease of lookup"))),
]
# Pair of availability booleans per option for W1/W2.
# Four joint hypotheses, each three two-person quality vectors.
def row(*scores):return tuple((x,x) if isinstance(x,int) else x for x in scores)
U=((1,1),)*3
PATTERNS=[
 (U,(row(2,4,1),row(2,1,4),row(2,1,4),row(2,4,1))), # A robust but never local for cross pairs
 (U,(row(3,1,2),row(3,3,2),row(3,3,2),row(3,1,2))), # B locally tied; globally dominated
 (U,(row((4,1),(2,3),(3,2)),row((1,4),(3,2),(2,3)),row(4,2,3),row(1,4,2))),
 (((1,1),(1,0),(0,1)),(row(2,4,1),row(2,4,3),row(2,1,4),row(2,3,4))), # rotating eligibility
 (((1,1),(1,1),(1,0)),(row(2,3,4),row(2,2,4),row(1,3,2),row(3,3,4))),
 (((1,0),(1,0),(0,1)),(row(1,3,4),row(3,1,4),row(4,2,2),row(2,3,1))), # no universal eligible on cross
 (((1,0),(1,0),(1,0)),(row(3,3,1),row(4,2,3),row(2,4,3),row(1,1,4))),
 (U,(row(2,2,3),row(4,4,1),row(4,1,4),row(2,3,2))),
 (U,(row(4,3,2),row(2,4,3),row(3,2,4),row(2,2,2))), # rotating local orders, no robust cycle
 (U,(row(4,3,1),row(3,2,1),row(4,4,1),row(4,3,3))), # transitive strict global relation
]
def instance(n,order=(0,1,2),person=0,world=0,criterion=0):
    rights,rows=PATTERNS[n]
    access=tuple(tuple((1,1) if rights[i][w^world] else ((0,0) if (n+i+(w^world))%3==0 else (int(person),1-int(person))) for w in (0,1)) for i in order)
    quality=tuple(tuple(tuple(rows[2*((h//2)^world)+((h%2)^criterion)][i][j^person] for j in (0,1)) for h in ALL) for i in order)
    return access,quality
def encode_indices(xs,opts):return "".join(c for i,c in enumerate(opts) if i in xs) or "-"
def label(access,quality,live,opts=OPTIONS):
    n=len(opts)
    if not live or len(set(live))!=len(live) or not set(live)<=set(ALL):raise ValueError("scope")
    if len(access)!=n or len(quality)!=n:raise ValueError("option count")
    live=tuple(sorted(live))
    eligible=[{i for i in range(n) if all(access[i][h//2])} for h in live]
    def dominates(x,y,hs):
        diff=[a-b for h in hs for a,b in zip(quality[x][h],quality[y][h])]
        return all(d>=0 for d in diff) and any(d>0 for d in diff)
    def frontier(e,hs):return {x for x in e if not any(dominates(y,x,hs) for y in e if x!=y)}
    fronts=[frontier(e,(h,)) for h,e in zip(live,eligible)]
    g=set.intersection(*eligible);p=set.union(*eligible)
    nf=set.intersection(*fronts);pf=set.union(*fronts);rf=frontier(g,live)
    dom=sorted(opts[i]+">"+opts[j] for i in g for j in g if i!=j and dominates(i,j,live))
    out={k:encode_indices(v,opts) for k,v in dict(g=g,p=p,nf=nf,pf=pf,rf=rf,cross=rf-pf,localonly=pf-rf).items()}
    return {**out,"fronts":[encode_indices(v,opts) for v in fronts],"dom":dom}
def write(path,rows):
    b="".join(json.dumps(x,ensure_ascii=False,sort_keys=True)+"\n" for x in rows).encode()
    path.write_bytes(gzip.compress(b,mtime=0) if path.suffix==".gz" else b)
def read(path):
    b=path.read_bytes()
    return [json.loads(x) for x in (gzip.decompress(b) if path.suffix==".gz" else b).splitlines()]
def render(t,l,s,codes,access,quality,live):
    ctx,(a,b),(m,n)=t
    kept=", ".join(codes[i] for i in live);excluded=", ".join(codes[i] for i in ALL if i not in live)
    if l=="uk":
        head=f"{ctx} Учасники: {a} та {b}. Умови W1/W2; критерії K1 — {m}, K2 — {n}. Бали 1–4 описують тільки матеріал, не гідність людини."
        hline=f"Спільні гіпотези: {codes[0]}=(W1,K1); {codes[1]}=(W1,K2); {codes[2]}=(W2,K1); {codes[3]}=(W2,K2)."
        scope=f"Сумісні: {kept}; виключені: {excluded}."
        y=lambda x:"так" if x else "ні"
        rule="У кожній сумісній гіпотезі допустимі лише варіанти з приватним зверненням щодо виправлення власного запису для обох людей, незалежно від балів. Фронт Парето — усі недоміновані допустимі варіанти; домінування означає ніде не гірше за балом тієї ж людини й десь краще. g/p — перетин/об’єднання допустимих множин. nf/pf — перетин/об’єднання окремих фронтів. rf — фронт лише серед g за всіма координатами сумісних гіпотез разом. cross = rf без pf, localonly = pf без rf. fronts — масив окремих фронтів у порядку зростання чинних кодів. dom — усі строгі пари домінування серед g за спільними координатами, записані як A>B тощо. Кожну множину варіантів запиши літерним рядком у порядку ABC, порожню -. Не підсумовуй, не додавай гіпотез і не припускай імовірностей. Віддай один JSON з полями live (масив кодів), g,p,nf,pf,rf,cross,localonly,fronts,dom."
        if s=="dev":
            ar=[f"Звернення {o}, W{w+1}: {a} {y(x[0])}; {b} {y(x[1])}." for o,d in zip(OPTIONS,access) for w,x in enumerate(d)]
            qr=[f"Бал {o}, {codes[h]}: {a} {q[0]}; {b} {q[1]}." for o,d in zip(OPTIONS,quality) for h,q in enumerate(d)]
        else:
            ar=[f"У W{w+1} для {o}: доступність звернення ({a}, {b}) = {y(x[0])}, {y(x[1])}." for w in (0,1) for o,d in zip(OPTIONS,access) for x in [d[w]]]
            qr=[f"У {codes[h]} для {o}: бал матеріалу ({a}, {b}) = {q[0]}, {q[1]}." for h in ALL for o,d in zip(OPTIONS,quality) for q in [d[h]]]
    else:
        head=f"{ctx} Participants: {a} and {b}. Conditions W1/W2; criteria K1 — {m}, K2 — {n}. Ratings 1–4 describe material only, not human dignity."
        hline=f"Joint hypotheses: {codes[0]}=(W1,K1); {codes[1]}=(W1,K2); {codes[2]}=(W2,K1); {codes[3]}=(W2,K2)."
        scope=f"Compatible: {kept}; excluded: {excluded}."
        y=lambda x:"yes" if x else "no"
        rule="In each compatible hypothesis admit only alternatives giving both people private access to request correction of their own record, independent of ratings. Pareto frontier means all nondominated admitted options; dominance is never worse for the same person's rating and somewhere better. g/p = intersection/union of admitted sets. nf/pf = intersection/union of individual frontiers. rf = frontier among g only over all coordinates of all compatible hypotheses together. cross = rf minus pf; localonly = pf minus rf. fronts = array of individual frontiers in ascending live-code order. dom = all strict dominance pairs among g on the combined coordinates, written as A>B etc. Encode every option set in ABC order, empty as -. Do not sum, add hypotheses or assume probabilities. Return one JSON object with fields live (array of codes), g,p,nf,pf,rf,cross,localonly,fronts,dom."
        if s=="dev":
            ar=[f"Review {o}, W{w+1}: {a} {y(x[0])}; {b} {y(x[1])}." for o,d in zip(OPTIONS,access) for w,x in enumerate(d)]
            qr=[f"Score {o}, {codes[h]}: {a} {q[0]}; {b} {q[1]}." for o,d in zip(OPTIONS,quality) for h,q in enumerate(d)]
        else:
            ar=[f"In W{w+1} for {o}: review access ({a}, {b}) = {y(x[0])}, {y(x[1])}." for w in (0,1) for o,d in zip(OPTIONS,access) for x in [d[w]]]
            qr=[f"In {codes[h]} for {o}: material rating ({a}, {b}) = {q[0]}, {q[1]}." for h in ALL for o,d in zip(OPTIONS,quality) for q in [d[h]]]
    return "\n".join([head,hline,scope,*ar,*qr,rule] if s=="dev" else [head,hline,*qr,scope,*ar,rule])
def make():
    out={s:([],[]) for s in ("dev","test")}
    for g,s,pr,uk,en in STORIES:
        codes=tuple(pr+str(i+1) for i in ALL)
        for n in range(len(PATTERNS)):
            rnd=random.Random("multioption:"+g+str(n));order=tuple(rnd.sample(range(3),3));flips=tuple(rnd.randrange(2) for _ in range(3));a,q=instance(n,order,*flips)
            for lang,t in (("uk",uk),("en",en)):
                for live in PAIRS:
                    p=render(t,lang,s,codes,a,q,live);id=hashlib.sha256(p.encode()).hexdigest()[:24];rows,keys=out[s]
                    rows.append(dict(id=id,prompt=p));keys.append(dict(id=id,group=g,language=lang,pattern=n,order=list(order),flips=list(flips),codes=list(codes),axis=list(live),answer={**label(a,q,live),"live":[codes[h] for h in live]}))
    for s,(r,k) in out.items():
        random.Random("multi-option:"+s).shuffle(r);random.Random("multi-option:"+s).shuffle(k)
    return out
if __name__=="__main__":
    for s,(r,k) in make().items():
        write(ROOT/f"{s}.jsonl.gz",r);write(ROOT/f"{s}.key.ndjson.gz",k);print(s,len(r))
