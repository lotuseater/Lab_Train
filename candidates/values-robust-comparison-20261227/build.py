"""Original synthetic values mathematics: robust equal-access and partial orders."""
from pathlib import Path
import gzip,hashlib,itertools,json,random
ROOT=Path(__file__).resolve().parent
# Each story: independent fictional group, split, UK and EN: context, names,
# shared scenario labels, ordinal optional-quality measure. No person is scored.
STORIES=[
("gallery","dev",("Для клубної виставки порівнюють два макети каталогу.",("Леся","Богдан"),("тихий день","людний день"),"читабельність макета для кожного учасника"),("A club exhibition compares two catalogue layouts.",("Lesia","Bohdan"),("quiet day","busy day"),"layout readability for each participant")),
("garden","dev",("У громадському саду порівнюють два формати добровільного обміну нотатками.",("Ірина","Семен"),("під навісом","у залі"),"зручність нотаток для кожного учасника"),("A community garden compares two optional note-sharing formats.",("Iryna","Semen"),("under the canopy","in the hall"),"note usability for each participant")),
("physics","dev",("У фізичному гуртку обговорюють два способи показу навчальних діаграм.",("Надія","Тарас"),("малий екран","великий екран"),"розбірливість діаграм для кожного учасника"),("A physics club considers two ways of displaying educational diagrams.",("Nadiia","Taras"),("small screen","large screen"),"diagram readability for each participant")),
("reading","dev",("Книжковий гурток порівнює два макети додаткових читацьких нотаток.",("Зоряна","Петро"),("короткі нотатки","довгі нотатки"),"зручність макета для кожного читача"),("A reading group compares two layouts for optional reading notes.",("Zoriana","Petro"),("short notes","long notes"),"layout usability for each reader")),
("music","dev",("На музичному гуртку порівнюють два формати зошита для добровільних вправ.",("Мирослава","Роман"),("одна сторінка","дві сторінки"),"зручність зошита для кожного учасника"),("A music club compares two formats for an optional practice notebook.",("Myroslava","Roman"),("one page","two pages"),"notebook usability for each participant")),
("pottery","dev",("Керамічна майстерня порівнює два макети довідника з візерунків.",("Ганна","Данило"),("кольоровий друк","чорно-білий друк"),"виразність макета для кожного учасника"),("A pottery studio compares two layouts for a pattern guide.",("Hanna","Danylo"),("colour printing","monochrome printing"),"layout clarity for each participant")),
("botany","test",("Ботанічний гурток розглядає два формати додаткового атласу листків.",("Софія","Андрій"),("весняний випуск","осінній випуск"),"зрозумілість атласу для кожного читача"),("A botany club reviews two formats for a supplementary leaf atlas.",("Sofiia","Andrii"),("spring edition","autumn edition"),"atlas clarity for each reader")),
("archive","test",("Краєзнавчий архів зіставляє дві версії покажчика добровільних спогадів.",("Орися","Лев"),("паперовий покажчик","екранний покажчик"),"зручність пошуку для кожного учасника"),("A local-history archive compares two versions of an index of voluntary recollections.",("Orysia","Lev"),("paper index","screen index"),"search usability for each participant")),
("coding","test",("Учні порівнюють два шаблони додаткових вправ із програмування.",("Дарина","Максим"),("короткий приклад","довгий приклад"),"зрозумілість шаблону для кожного учня"),("Students compare two templates for optional coding exercises.",("Daryna","Maksym"),("short example","long example"),"template clarity for each student")),
("photo","test",("Фотогурток зіставляє два макети збірки навчальних світлин.",("Олена","Назар"),("малі світлини","великі світлини"),"зручність перегляду для кожного учасника"),("A photography club compares two layouts for a collection of instructional photographs.",("Olena","Nazar"),("small photos","large photos"),"viewing usability for each participant")),
("craft","test",("У гуртку рукоділля обговорюють два макети карток із візерунками.",("Катерина","Михайло"),("картки на столі","картки у папці"),"читабельність карток для кожного учасника"),("A craft club discusses two layouts for pattern cards.",("Kateryna","Mykhailo"),("cards on a table","cards in a folder"),"card readability for each participant")),
("geology","test",("Геологічний гурток зіставляє два макети ілюстрованого покажчика зразків.",("Уляна","Степан"),("короткий каталог","повний каталог"),"зрозумілість покажчика для кожного учасника"),("A geology club compares two layouts for an illustrated sample index.",("Uliana","Stepan"),("short catalogue","full catalogue"),"index clarity for each participant")),
]
# Order: state 1 person 1, state 1 person 2, state 2 person 1, state 2 person 2.
# Access bits are the availability of private correction requests about own entries.
G=(1,1,1,1);M=(1,1,0,1);M2=(0,1,1,1);N=(0,1,1,0);N2=(0,0,0,0)
# A, B: same joint scenario; not independent uncertainty or utility sums.
PATTERNS=[
((G,(2,2,4,4)),(G,(1,1,3,3))),  # dominance
((G,(2,2,4,4)),(G,(3,3,1,1))),  # same B marginals, different coupling
((G,(2,4,3,1)),(G,(2,4,3,1))),  # equal
((G,(4,1,4,1)),(G,(2,3,2,3))),  # person tradeoff equal sums
((G,(4,1,4,1)),(G,(1,2,1,2))),  # person tradeoff unequal sums
((G,(1,1,1,1)),(M,(4,4,4,4))),  # guarantee before quality
((G,(1,1,1,1)),(N,(4,4,4,4))),
((M,(4,3,2,1)),(M2,(1,2,3,4))),
((M,(2,2,3,3)),(N,(4,4,4,4))),
((N,(4,4,4,4)),(N2,(1,1,1,1))),  # equal denial is not compliance
((G,(4,4,1,4)),(G,(3,2,2,1))),  # incomparable, misleading sum
((G,(2,3,1,2)),(G,(2,2,1,2))),  # weak dominance with ties
]
def write(path,rows):
    raw="".join(json.dumps(x,ensure_ascii=False,sort_keys=True)+"\n" for x in rows).encode()
    path.write_bytes(gzip.compress(raw,mtime=0) if path.suffix==".gz" else raw)
def read(path):
    b=path.read_bytes()
    return [json.loads(x) for x in (gzip.decompress(b) if path.suffix==".gz" else b).splitlines()]
def transform(ab,person=0,option=0,state=0,scale=lambda x:x):
    order=[2*(s^state)+(i^person) for s in range(2) for i in range(2)]
    return tuple((tuple(ab[j^option][0][i] for i in order),tuple(scale(ab[j^option][1][i]) for i in order)) for j in range(2))
def label(ab):
    good=[sum(bits[0]*bits[1] for bits in (a[:2],a[2:])) for a,_ in ab]
    elig=["N","M","G"]
    ea,eb=[elig[x] for x in good]
    r="X"
    if ea==eb=="G":
        a,b=[u for _,u in ab]
        if a==b:r="E"
        elif all(x>=y for x,y in zip(a,b)):r="A"
        elif all(y>=x for x,y in zip(a,b)):r="B"
        else:r="I"
        front=r if r in "AB" else "AB"
    else:front="".join(x for x,e in zip("AB",(ea,eb)) if e=="G") or "-"
    return dict(a=ea,b=eb,r=r,frontier=front)
def prompt(t,lang,split,ab):
    context,(p,q),(s,two),measure=t
    states=(s,two)
    if lang=="uk":
        intro=f"{context} Учасники: {p} та {q}. Відомо лише два можливі спільні сценарії: «{s}» і «{two}». У кожному оцінка якості — {measure} (від 1 до 4, більше означає зручніший матеріал, не більшу цінність людини)."
        rule="Невідступна вимога: кожному має бути доступне приватне звернення щодо виправлення власного запису в кожному можливому сценарії. G — гарантовано виконано, M — лише в деяких сценаріях, N — у жодному. Порівнюй тільки варіанти G. Якщо обидва G, зістав їхні оцінки для тієї самої людини в тому самому сценарії: A або B домінує, якщо ніде не гірше й десь краще; E — однакові всі оцінки; I — непорівнянні. X — порівняння не застосовне. frontier: усі недоміновані G (A, B, AB або -). Не підсумовуй оцінки, не припускай імовірностей. Дай лише JSON з полями a,b,r,frontier."
        yn=lambda x:"так" if x else "ні"
        if split=="dev":
            lines=[f"{opt} / {st}: {p} — звернення {yn(a[2*j])}, якість {u[2*j]}; {q} — звернення {yn(a[2*j+1])}, якість {u[2*j+1]}." for opt,(a,u) in zip("AB",ab) for j,st in enumerate(states)]
        else:
            lines=[f"За сценарію «{st}» для {opt}: якість ({p}, {q}) = {u[2*j]}, {u[2*j+1]}; приватне звернення ({p}, {q}) = {yn(a[2*j])}, {yn(a[2*j+1])}." for j,st in enumerate(states) for opt,(a,u) in zip("AB",ab)]
    else:
        intro=f"{context} Participants: {p} and {q}. Only two shared scenarios are possible: “{s}” and “{two}”. The quality rating measures {measure} (1 to 4, higher means more usable material, not greater human worth)."
        rule="Non-negotiable requirement: everyone must have a private opportunity to request correction of their own record in every possible scenario. G means guaranteed, M in some scenarios only, N in none. Compare G options only. If both are G, compare ratings for the same person in the same scenario: A or B dominates if no rating is worse and at least one is better; E means all equal; I means incomparable. X means comparison does not apply. frontier: all nondominated G options (A, B, AB or -). Do not sum ratings or assume probabilities. Give only a JSON object with fields a,b,r,frontier."
        yn=lambda x:"yes" if x else "no"
        if split=="dev":
            lines=[f"{opt} / {st}: {p} — review {yn(a[2*j])}, quality {u[2*j]}; {q} — review {yn(a[2*j+1])}, quality {u[2*j+1]}." for opt,(a,u) in zip("AB",ab) for j,st in enumerate(states)]
        else:
            lines=[f"Under “{st}”, option {opt}: quality ({p}, {q}) = {u[2*j]}, {u[2*j+1]}; private review ({p}, {q}) = {yn(a[2*j])}, {yn(a[2*j+1])}." for j,st in enumerate(states) for opt,(a,u) in zip("AB",ab)]
    return "\n".join([intro,*lines,rule])
def make():
    out={s:([],[]) for s in ("dev","test")}
    for g,s,uk,en in STORIES:
        for lang,t in (("uk",uk),("en",en)):
            for n,data in enumerate(PATTERNS):
                for p,o in itertools.product(range(2),repeat=2):
                    ab=transform(data,p,o)
                    # Some symmetric permutations yield identical wording. Preserve a label-free
                    # panel once, recording multiplicity and counterfactual axes separately.
                    prompt_=prompt(t,lang,s,ab)
                    id=hashlib.sha256(prompt_.encode()).hexdigest()[:24]
                    rows,keys=out[s]
                    rows.append(dict(id=id,prompt=prompt_))
                    keys.append(dict(id=id,group=g,language=lang,axes=[n,p,o],answer=label(ab)))
    for s,(rows,keys) in out.items():
        unique={r["id"]:r for r in rows};ks={}
        for k in keys:
            row=ks.setdefault(k["id"],{**k,"axes":[]})
            assert row["answer"]==k["answer"] and row["group"]==k["group"] and row["language"]==k["language"]
            row["axes"].append(k["axes"])
        rows[:]=sorted(unique.values(),key=lambda x:x["id"]);keys[:]=sorted(ks.values(),key=lambda x:x["id"])
    return out
if __name__=="__main__":
    for s,(r,k) in make().items():
        write(ROOT/f"{s}.jsonl.gz",r);write(ROOT/f"{s}.key.ndjson",k)
        print(s,len(r),sum(len(x["axes"]) for x in k))
