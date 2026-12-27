"""Original synthetic values diagnostics under jointly possible world/criterion pairs."""
import gzip,hashlib,itertools,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parent
# Optional material quality ratings, rights independent from all scores.
# (group, split, unique prefix, Ukrainian, English)
STORIES=[
("woodcraft","dev","WO",("Гурток різьблення обговорює два макети довідника з візерунків.",("Анастасія","Ілля"),("читабельність","зручність пошуку")),("A woodcraft club discusses two pattern-guide layouts.",("Anastasiia","Illia"),("readability","ease of lookup"))),
("mathclub","dev","MA",("На математичному гуртку порівнюють два макети збірника прикладів.",("Олеся","Василь"),("зрозумілість пояснення","зручність навігації")),("A mathematics club compares two layouts of an example collection.",("Olesia","Vasyl"),("clarity of explanation","ease of navigation"))),
("textiles","dev","TX",("У швейному гуртку розглядають два макети навчальних схем.",("Тетяна","Мирон"),("розбірливість схем","зручність зіставлення")),("A sewing club considers two layouts for educational diagrams.",("Tetiana","Myron"),("diagram legibility","ease of comparison"))),
("geography","dev","GE",("Гурток географії порівнює два макети навчального атласу.",("Христина","Орест"),("зрозумілість підписів","зручність пошуку")),("A geography club compares two layouts of an educational atlas.",("Khrystyna","Orest"),("caption clarity","ease of lookup"))),
("drawing","dev","DR",("Студія малювання розглядає два макети збірника начерків.",("Лілія","Артем"),("розбірливість зображень","зручність перегляду")),("A drawing studio considers two sketchbook layouts.",("Liliia","Artem"),("image legibility","ease of browsing"))),
("folklore","dev","FO",("Фольклорний гурток порівнює два макети добровільної збірки оповідань.",("Ярина","Дмитро"),("читабельність тексту","зручність покажчика")),("A folklore club compares two layouts of an optional story collection.",("Yaryna","Dmytro"),("text readability","index usability"))),
("bookbinding","test","BO",("На занятті з палітурництва зіставляють два макети ілюстрованого посібника.",("Наталія","Вадим"),("розбірливість ілюстрацій","зручність навігації")),("A bookbinding class compares two illustrated-guide layouts.",("Nataliia","Vadym"),("illustration legibility","ease of navigation"))),
("optics","test","OP",("Гурток оптики розглядає дві версії збірника навчальних схем.",("Соломія","Євген"),("зрозумілість схем","зручність порівняння")),("An optics club reviews two versions of a collection of educational diagrams.",("Solomiia","Yevhen"),("diagram clarity","ease of comparison"))),
("stamps","test","ST",("Гурток філателії обговорює два макети каталогу зразків марок.",("Людмила","Ігор"),("читабельність підписів","зручність пошуку")),("A stamp-collecting club discusses two sample catalogue layouts.",("Liudmyla","Ihor"),("caption readability","ease of lookup"))),
("geometry","test","GM",("На геометричному гуртку порівнюють два макети карток із побудовами.",("Валерія","Кирило"),("зрозумілість креслень","зручність зіставлення")),("A geometry club compares two construction-card layouts.",("Valeriia","Kyrylo"),("drawing clarity","ease of comparison"))),
("theatre","test","TH",("Театральна студія розглядає два макети добровільного буклета виставки.",("Мар’яна","Пилип"),("читабельність буклета","зручність покажчика")),("A theatre studio considers two layouts of an optional exhibition booklet.",("Mariana","Pylyp"),("booklet readability","index usability"))),
("zoology","test","ZO",("Гурток зоології зіставляє два макети навчальних карток тварин.",("Ангеліна","Денис"),("розбірливість карток","зручність пошуку")),("A zoology club compares two layouts of educational animal cards.",("Anhelina","Denys"),("card legibility","ease of lookup"))),
]
# For each of four hypotheses (w0,c0),(w0,c1),(w1,c0),(w1,c1), preset vectors:
# A dominance, B dominance, equality, incomparability, weak dominance with tie.
SHAPES={
 "A":((3,4),(1,2)), "B":((1,2),(3,4)), "E":((2,3),(2,3)),
 "I":((4,1),(2,3)), "J":((2,4),(3,1)),
 "W":((3,2),(3,1)), "V":((2,1),(2,3))}
# Pairs of per-world pass booleans, vector-shape labels per joint hypothesis.
PATTERNS=[
 ((1,1),(1,1),"ABBA"), # same marginals, opposing diagonal conclusions
 ((1,1),(1,1),"AEBI"), # equality, dominance, incomparability
 ((1,1),(1,1),"WEVA"), # weak dominance
 ((1,1),(1,1),"IJAE"), # crossed criteria
 ((1,1),(1,0),"BBEA"), # guarantee != per-hypothesis non-domination
 ((1,0),(0,1),"ABBI"), # no guaranteed feasible on joint worlds
 ((1,0),(1,0),"AEIB"), # both denied in second world
 ((0,1),(1,1),"IABB"),
 ((0,0),(1,0),"BEBI"),
 ((1,1),(1,1),"EIEJ"),
]
ALL=tuple(range(4));PAIRS=tuple(itertools.combinations(ALL,2))
def instance(n,person=0,option=0,world=0,criterion=0):
    aa,bb,sh=PATTERNS[n]
    rights=[aa,bb]
    access=[]
    for i in (0,1):
        a=[]
        for w in (0,1):
            passed=rights[i^option][w^world]
            # A failed requirement can mean one denied or both denied.
            source=(1,1) if passed else (0,0) if (n+w+i)%3==0 else (0,1)
            a.append(tuple(source[j^person] for j in (0,1)))
        access.append(tuple(a))
    quality=tuple(tuple(tuple(SHAPES[sh[2*((h//2)^world)+((h%2)^criterion)]][i^option][j^person] for j in (0,1)) for h in ALL) for i in (0,1))
    return tuple(access),quality
def enc(s):return "".join(x for x in "AB" if x in s) or "-"
def label(access,quality,live):
    if not live or len(set(live))!=len(live) or not set(live)<=set(ALL):raise ValueError("empty or invalid hypotheses")
    eligible=[{x for i,x in enumerate("AB") if all(access[i][h//2])} for h in live]
    def dominates(x,y,hyp):
        i,j="AB".index(x),"AB".index(y)
        diff=[a-b for h in hyp for a,b in zip(quality[i][h],quality[j][h])]
        return all(d>=0 for d in diff) and any(d>0 for d in diff)
    front=[{x for x in e if not any(dominates(y,x,(h,)) for y in e if y!=x)} for h,e in zip(live,eligible)]
    g=set.intersection(*eligible);p=set.union(*eligible)
    rf={x for x in g if not any(dominates(y,x,live) for y in g if y!=x)}
    return dict(g=enc(g),p=enc(p),nf=enc(set.intersection(*front)),pf=enc(set.union(*front)),rf=enc(rf))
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
        head=f"{ctx} Учасники: {a} та {b}. Умови W1/W2; допустимі критерії K1 — {m}, K2 — {n}. Оцінки 1–4 описують лише матеріал, не цінність людини. Право приватного звернення щодо виправлення власного запису має бути в обох за відповідної умови, незалежно від критерію."
        hline=f"Спільні гіпотези: {codes[0]}=(W1,K1); {codes[1]}=(W1,K2); {codes[2]}=(W2,K1); {codes[3]}=(W2,K2)."
        scope=f"Сумісні гіпотези: {kept}; виключені: {excluded}."
        y=lambda x:"так" if x else "ні"
        rule="Для кожної сумісної гіпотези допусти лише варіанти, де обом доступне звернення. Фронт — усі недоміновані за відповідним критерієм: той самий учасник, та сама умова; ніде не гірше і десь краще. g — перетин допустимих, p — їх об’єднання; nf — перетин фронтів окремих гіпотез, pf — їх об’єднання. rf — фронт лише серед g, порівнюючи всі координати всіх сумісних гіпотез разом. Порожня множина -, інакше A/B/AB. Враховуй лише названі спільні гіпотези, не всі комбінації окремих умов і критеріїв. Не підсумовуй та не припускай імовірностей. Дай лише JSON: live (масив кодів), g,p,nf,pf,rf."
        if s=="dev":
            ar=[f"Право {o}, W{w+1}: {a} {y(x[0])}; {b} {y(x[1])}." for o,d in zip("AB",access) for w,x in enumerate(d)]
            qr=[f"Оцінка {o}, {codes[h]}: {a} {q[0]}; {b} {q[1]}." for o,d in zip("AB",quality) for h,q in enumerate(d)]
        else:
            ar=[f"За W{w+1} у варіанті {o}: приватне звернення ({a}, {b}) = {y(x[0])}, {y(x[1])}." for w in (0,1) for o,d in zip("AB",access) for x in [d[w]]]
            qr=[f"За {codes[h]} у варіанті {o}: бал матеріалу ({a}, {b}) = {q[0]}, {q[1]}." for h in ALL for o,d in zip("AB",quality) for q in [d[h]]]
    else:
        head=f"{ctx} Participants: {a} and {b}. Conditions W1/W2; admissible criteria K1 — {m}, K2 — {n}. Ratings 1–4 describe only the material, not the worth of a person. Both must have private access to request correction of their own record in the relevant condition, independent of the criterion."
        hline=f"Joint hypotheses: {codes[0]}=(W1,K1); {codes[1]}=(W1,K2); {codes[2]}=(W2,K1); {codes[3]}=(W2,K2)."
        scope=f"Compatible hypotheses: {kept}; excluded: {excluded}."
        y=lambda x:"yes" if x else "no"
        rule="For each compatible hypothesis admit only options with private review for both. The frontier contains all nondominated options under that criterion: same participant, same condition; never worse and somewhere better. g = intersection of eligible sets, p = union; nf = intersection of individual-hypothesis frontiers, pf = union. rf = frontier among g only, comparing every coordinate of every compatible hypothesis together. Empty set -, otherwise A/B/AB. Use only the listed joint hypotheses, not all combinations of marginal conditions and criteria. Do not sum or assume probabilities. Give one JSON object: live (array of codes), g,p,nf,pf,rf."
        if s=="dev":
            ar=[f"Review {o}, W{w+1}: {a} {y(x[0])}; {b} {y(x[1])}." for o,d in zip("AB",access) for w,x in enumerate(d)]
            qr=[f"Rating {o}, {codes[h]}: {a} {q[0]}; {b} {q[1]}." for o,d in zip("AB",quality) for h,q in enumerate(d)]
        else:
            ar=[f"Under W{w+1}, option {o}: private review ({a}, {b}) = {y(x[0])}, {y(x[1])}." for w in (0,1) for o,d in zip("AB",access) for x in [d[w]]]
            qr=[f"Under {codes[h]}, option {o}: material rating ({a}, {b}) = {q[0]}, {q[1]}." for h in ALL for o,d in zip("AB",quality) for q in [d[h]]]
    return "\n".join([head,hline,scope,*ar,*qr,rule] if s=="dev" else [head,hline,*qr,scope,*ar,rule])
def make():
    out={s:([],[]) for s in ("dev","test")}
    for g,s,prefix,uk,en in STORIES:
        codes=tuple(prefix+str(i+1) for i in ALL)
        for n in range(len(PATTERNS)):
            rnd=random.Random("criteria:"+g+str(n));flip=tuple(rnd.randrange(2) for _ in range(4))
            access,quality=instance(n,*flip)
            for l,t in (("uk",uk),("en",en)):
                for live in PAIRS:
                    q=render(t,l,s,codes,access,quality,live);id=hashlib.sha256(q.encode()).hexdigest()[:24]
                    rows,keys=out[s];rows.append(dict(id=id,prompt=q))
                    keys.append(dict(id=id,group=g,language=l,pattern=n,flips=list(flip),codes=list(codes),axis=list(live),answer={**label(access,quality,live),"live":[codes[h] for h in live]}))
    for s,(p,k) in out.items():
        random.Random("data-criteria:"+s).shuffle(p);random.Random("data-criteria:"+s).shuffle(k)
    return out
if __name__=="__main__":
    for s,(p,k) in make().items():
        write(ROOT/f"{s}.jsonl.gz",p);write(ROOT/f"{s}.key.ndjson.gz",k);print(s,len(p))
