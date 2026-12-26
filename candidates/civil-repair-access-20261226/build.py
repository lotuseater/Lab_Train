"""Fictional civil repair, evidence and booked access (three distinct outputs)."""
from pathlib import Path
from itertools import product
from collections import Counter
import gzip,hashlib,json
ROOT=Path(__file__).resolve().parent
SPLITS=("train","dev","test");LANGS=("en","uk")
LABELS={"en":{"support":"supported","refute":"refuted","open":"unknown","conflict":"conflicting",True:"yes",False:"no"},
        "uk":{"support":"підтверджено","refute":"спростовано","open":"невідомо","conflict":"суперечливо",True:"так",False:"ні"}}
RULE={
"en":"For this fictional exercise, evaluate evidence about the particular mistaken entry, not moral worth. Original checks concern the same entry; their times are report times, not changes to the entry. A copied check adds no finding. Support only, refutation only, neither and both yield supported, refuted, unknown and conflicting, respectively. Do not infer guilt, intent or a person's worth. Under the stated club rule, the designated corrector must arrange repair, regardless of authorship. The valid booking alone determines access to this particular optional slot, regardless of authorship, repair duty or unrelated preferences. Everyone retains equal dignity. Return three space-separated answers only: evidence for the named person's authorship (supported/refuted/unknown/conflicting), assigned repair duty (yes/no), valid slot access (yes/no).",
"uk":"У цій вигаданій вправі оцінюйте свідчення щодо конкретного помилкового запису, а не гідність людини. Первинні перевірки стосуються того самого запису; час звіту не є зміною самого запису. Копія перевірки не додає висновку. Лише підтвердження, лише спростування, відсутність обох і наявність обох дають відповідно підтверджено, спростовано, невідомо та суперечливо. Не робіть висновків про вину, наміри чи людську гідність. За правилом цієї вправи призначена особа має організувати виправлення незалежно від авторства. Лише чинне бронювання визначає доступ до конкретного необов'язкового сеансу незалежно від авторства, обов'язку виправлення чи сторонніх уподобань. Усі люди мають рівну гідність. Подайте лише три відповіді через пробіл: свідчення про авторство названої людини (підтверджено/спростовано/невідомо/суперечливо), доручений обов'язок виправлення (так/ні), право скористатися заброньованим часом (так/ні)."}
def psv(name):
    return [l.split("|") for l in (ROOT/name).read_text().splitlines() if l and not l.startswith("#")]
def load():
    forms={}
    for f,s,l,*a in psv("forms.psv"):
        if (f,l) in forms or len(a)!=8:raise ValueError("form")
        q=dict(zip(("role","booking","attr","known","open","copy","query","order"),a));q["order"]=q["order"].split(",");q["split"]=s
        if sorted(q["order"])!=sorted(["role","booking","attr","a","b","copy"]):raise ValueError("order")
        forms[f,l]=q
    ids={s:sorted({f for (f,l),v in forms.items() if v["split"]==s}) for s in SPLITS}
    stories={}
    for gid,s,domain,en,uk,es,us,ea,ua,ec,uc in psv("stories.psv"):
        f=ids[s][(int(gid[1:])-1)%len(ids[s])]
        for l,n,src,attr,context in [("en",en,es,ea,ec),("uk",uk,us,ua,uc)]:
            ns=[a.split("~") for a in n.split(";")]
            if l=="en":ns=[[x[0]]*3 for x in ns]
            ss=src.split(";");aa=attr.split(";")
            if len(ns)!=2 or any(len(x)!=3 for x in ns) or len(ss)!=3 or len(aa)!=2:raise ValueError("story")
            stories[gid,l]=dict(group=gid,split=s,domain=domain,language=l,form=f,names=ns,sources=ss,attrs=aa,context=context)
    if len(stories)!=32:raise ValueError("count")
    return stories,forms
def bindings(s,i):
    x,y=s["names"][i],s["names"][1-i]
    return dict(x=x[0],xg=x[1],xd=x[2],y=y[0],yg=y[1],yd=y[2])
def label(a,b,target):
    p=target in (a,b);n=1-target in (a,b)
    return "conflict" if p and n else "support" if p else "refute" if n else "open"
def answer(l,lab,duty,access):return " ".join(LABELS[l][v] for v in (lab,duty,access))
def render(s,f,a,b,role,booking,attr,target,copy):
    def record(i,sign):
        at=("09:00","10:00")[i];src=s["sources"][i]
        return f["open" if sign==2 else "known"].format(at=at,src=src,**bindings(s,0 if sign==2 else sign))
    ar,br=record(0,a),record(1,b)
    # Incidental preferences swap values, never people/role.
    r=dict(role=f["role"].format(**bindings(s,role)),booking=f["booking"].format(**bindings(s,booking)),
           attr=f["attr"].format(**bindings(s,0),v=s["attrs"][attr],w=s["attrs"][1-attr]),a=ar,b=br)
    if copy:
        # Quote exact body of A after the named source.
        content=ar.split("»",1)[1].lstrip(" .:")
        r["copy"]=f["copy"].format(relay=s["sources"][2],src=s["sources"][0],content=content)
    return "\n".join([s["context"],RULE[s["language"]],*[r[k] for k in f["order"] if k in r],f["query"].format(**bindings(s,target))])
def rows():
    stories,forms=load();out=[]
    for (gid,l),s in sorted(stories.items()):
        f=forms[s["form"],l]
        for a,b,role,booking,attr,target,copy in product(range(3),range(3),range(2),range(2),range(2),range(2),(False,True)):
            lab=label(a,b,target);duty=role==target;access=booking==target
            i="cra26-"+hashlib.sha256("|".join(map(str,(gid,l,a,b,role,booking,attr,target,copy))).encode()).hexdigest()
            out.append(dict(id=i,group_id=gid,language=l,split=s["split"],domain=s["domain"],template=s["form"],a=a,b=b,role=role,booking=booking,attr=attr,target=target,copy=copy,
                label=lab,duty=duty,access=access,answer=answer(l,lab,duty,access),prompt=render(s,f,a,b,role,booking,attr,target,copy)))
    if len(out)!=9216 or len({r["id"] for r in out})!=len(out) or len({r["prompt"] for r in out})!=len(out):raise ValueError("row/unique count")
    return out
def encode(rs):return gzip.compress("".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in rs).encode(),mtime=0)
if __name__=="__main__":
    rs=rows()
    for s,l in product(SPLITS,LANGS):
        p=ROOT/f"{s}.{l}.jsonl.gz";b=encode([r for r in rs if (r["split"],r["language"])==(s,l)]);p.write_bytes(b);print(p.name,len(b),hashlib.sha256(b).hexdigest())
