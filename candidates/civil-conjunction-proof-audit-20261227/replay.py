"""Auxiliary verifier for the six fixed DEV wording families of #221.

No import from fixture builder, gold axes or expected labels in the replay.
Not a general semantic parser. Any unrecognized semantic phrase fails closed.
"""
import gzip,hashlib,itertools,json,re
from pathlib import Path
from collections import Counter
from dataclasses import dataclass
ROOT=Path(__file__).resolve().parent
PARENT=ROOT.parent/"civil-visible-conjunction-20261226"
PIN={
    "dev.jsonl.gz":"bdfe8fb2885c1208cfad6924c96bdaeb522ca3d72293d4a33cd818db65eb4c95",
    "dev.key.ndjson":"74b71c12537fae0ff249e2e5e45b508aa79b979b83d74ab124d645fecf93564c"}
FIELDS=("p1","n1","p2","n2")
# Manual semantic inventory: query's first claim -> explicit opposite, unrelated finding.
# Phrases are from the pinned dev wording, not generated from gold data.
SEM={
"Зразок залишався вологим.":("Зразок був сухим.","Чашку поставили на тацю."),
"The sample was still moist.":("The sample was dry.","The dish was placed on a tray."),
"Авторка дозволила показати саме цей плакат.":("Авторка відмовилася дозволити показ цього плаката.","Плакат надруковано на цупкому папері."),
"The artist gave permission to display this particular poster.":("The artist declined permission to display this poster.","The poster was printed on thick paper."),
"Марта сама погодилася на участь.":("Марта прямо відмовилася від участі.","Ноти лежали біля фортепіано."),
"Marta herself agreed to take part.":("Marta explicitly declined to take part.","The scores were next to the piano."),
"На випаленій плитці є тріщина.":("На випаленій плитці тріщини немає.","Плитка має прямокутну форму."),
"The fired tile has a crack.":("The fired tile has no crack.","The tile is rectangular."),
"Учасниця отримала місце за тією самою чергою, що й решта.":("Для цієї учасниці застосували іншу чергу, ніж для решти.","Стіл для рослин був біля навісу."),
"The participant was assigned a place under the same queue rule as everyone else.":("A different queue rule was applied to this participant.","The plant table was near the canopy."),
"Тон було записано двічі.":("Тон не було записано двічі.","Підставку позначили синьою стрічкою."),
"The tone was recorded twice.":("The tone was not recorded twice.","The stand was marked with blue tape.")}
FORMS={
"uk":dict(q=r"Станом на 12:00 перевір кон’юнкцію двох обставин: \(1\) «([^»]+)» \(2\) «([^»]+)»\.",
         rec=r"(\d\d:\d\d), ([A-Z]{2}\d{3}): «([^»]+)»(.*)",
         own=" (власне спостереження).", affirm="Підтверджую свій ранковий запис: ",
         withdraw="Свій ранковий запис відкликаю. Нового висновку не маю",
         correction="Замінюю ранкову заяву: ", silent="Щодо другої обставини висновку не маю.",
         copy=r" \(лише пересланий запис ([A-Z]{2}\d{3}) з (\d\d:\d\d); власних свідчень немає\)\.",
         silentcopy=r" \(переказ запису ([A-Z]{2}\d{3}); власних свідчень немає\)\."),
"en":dict(q=r"At noon, assess the conjunction of two circumstances: \(1\) “([^”]+)” \(2\) “([^”]+)”\.",
         rec=r"(\d\d:\d\d), ([A-Z]{2}\d{3}): “([^”]+)”(.*)",
         own=" (own observation).", affirm="I stand by my morning entry: ",
         withdraw="I withdraw my morning entry. I have no new finding.",
         correction="Replace my morning statement with this: ", silent="I have no finding on the second circumstance.",
         copy=r" \(only a forwarded entry from ([A-Z]{2}\d{3}) at (\d\d:\d\d); no observation of their own\)\.",
         silentcopy=r" \(retelling ([A-Z]{2}\d{3})’s entry; no observation of their own\)\.")}
def check(cond,msg):
    if not cond:raise ValueError(msg)
def read_pinned(name):
    b=(PARENT/name).read_bytes()
    check(hashlib.sha256(b).hexdigest()==PIN[name],"pinned DEV digest mismatch")
    if name.endswith(".gz"):b=gzip.decompress(b)
    return [json.loads(x) for x in b.splitlines()]
@dataclass(frozen=True)
class Ledger:
    sources:frozenset
    facts:frozenset # (field,source)
    relay:str
    replaced:str
    history:frozenset
def replay(prompt):
    lines=prompt.splitlines()
    check(len(lines)==9,"unexpected layout")
    forms=[(l,f,re.fullmatch(f["q"],lines[7])) for l,f in FORMS.items()]
    matched=[(l,f,m) for l,f,m in forms if m]
    check(len(matched)==1,"query grammar")
    l,f,m=matched[0];p,q=m.groups()
    expected={
        "uk":("da9d9603eeb98ca9bccb9dc709e310fa2bf38d9bac09f349efe2e78774266fe0","b7752ee56bd89fe2fe8c6f4f1f34fea937cfc4c45b20097cdfc2dd9fa866e468"),
        "en":("fe6eb7a954da7cd38a02f23ccc129d45c9f5f3f524f19209e4cac0804c597729","ff29bcbe22d7ebb1bd1bdb4949327f71843ad7ae98cedac36a8f6c8a03ea9e84")}
    check(tuple(hashlib.sha256(lines[i].encode()).hexdigest() for i in (1,8))==expected[l],"changed archive rule")
    check(p in SEM and q!=p,"unrecognized semantics")
    neg,neutral=SEM[p]
    records={}
    for line in lines[2:7]:
        r=re.fullmatch(f["rec"],line);check(r is not None,"record grammar")
        t,src,body,suffix=r.groups()
        check(t not in records,"ambiguous version")
        records[t]=(src,body,suffix)
    check(set(records)=={"08:00","09:00","09:30","10:00","11:00"},"time coverage")
    a,old,suffix=records["08:00"];check(old==p and suffix=="","initial assertion")
    b,bbody,suffix=records["09:00"];check(bbody in (q,f["silent"]) and suffix=="","second")
    c,cbody,suffix=records["09:30"];check(cbody in (p,neutral) and suffix==f["own"],"independent")
    u,ubody,suffix=records["10:00"];check(u==a,"update changes source")
    d,dbody,dsuffix=records["11:00"];check(len({a,b,c,d})==4,"reused source")
    forward=re.fullmatch(f["copy"],dsuffix);silence=re.fullmatch(f["silentcopy"],dsuffix)
    if forward:
        src,t=forward.groups()
        check(t in ("08:00","09:00") and records[t][0]==src and records[t][1]==dbody,"false copy reference")
    else:
        check(silence is not None and silence.group(1)==b and bbody==f["silent"] and dbody.rstrip(".")==bbody.rstrip("."),"unrecognized relay")
    facts=set()
    if ubody==f["affirm"]+p and suffix=="":facts.add(("p1",a))
    elif ubody==f["correction"]+neg and suffix=="":facts.add(("n1",a))
    else: check(ubody==f["withdraw"] and suffix==("." if l=="uk" else ""),"unrecognized replacement")
    if bbody==q:facts.add(("p2",b))
    if cbody==p:facts.add(("p1",c))
    return Ledger(frozenset({a,b,c,d}),frozenset(facts),d,a,frozenset({("p1",a)}))
def closure(facts):
    # Independent formula: derive support and refutation proof families first.
    ps1={x for f,x in facts if f=="p1"};ps2={x for f,x in facts if f=="p2"}
    support=bool(list(itertools.product(ps1,ps2)))
    refute=any(f in ("n1","n2") for f,_ in facts)
    return {(False,False):"U",(True,False):"S",(False,True):"R",(True,True):"C"}[support,refute]
def subsets(facts):
    xs=sorted(facts)
    for n in range(len(xs)+1):
        for x in itertools.combinations(xs,n):yield frozenset(x)
def minimal_witnesses(facts):
    """Minimal subsets giving both actual bits; no proof of an absent bit by itself."""
    target=closure(facts)
    valid=[s for s in subsets(facts) if closure(s)==target]
    return frozenset(s for s in valid if not any(t < s for t in valid))
def answer(facts,status=None):
    return {**{f:sorted(x for k,x in facts if f==k) for f in FIELDS},"status":closure(facts) if status is None else status}
def unique_pairs(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d
def evaluate(ledger,raw):
    """Pinned prompt replay supplies the complete evidence universe."""
    gold=closure(ledger.facts)
    try:
        a=json.loads(raw,object_pairs_hook=unique_pairs)
        check(isinstance(a,dict) and set(a)==set((*FIELDS,"status")) and isinstance(a["status"],str) and a["status"] in ("S","R","U","C"),"answer shape")
        for f in FIELDS:
            v=a[f];check(isinstance(v,list) and all(isinstance(x,str) and x in ledger.sources for x in v) and len(v)==len(set(v)),"source list")
    except (TypeError,ValueError):return {"valid":False,"final":False,"exact":False,"joint":False,"live_subset":False,"closure_same":False,"witness_joint":False,"present_witness":False,"minimal":False,"absence_requires_replay":False,"false_atom":False}
    proposed=frozenset((f,x) for f in FIELDS for x in a[f]);final=a["status"]==gold
    live=proposed<=ledger.facts;exact=proposed==ledger.facts;same=closure(proposed)==gold
    witness=live and same and final
    return dict(valid=True,final=final,exact=exact,joint=exact and final,live_subset=live,
                closure_same=same,witness_joint=witness,present_witness=witness and gold!="U",
                minimal=witness and proposed in minimal_witnesses(ledger.facts),
                absence_requires_replay=witness and gold!="C",false_atom=not live)
def load_dev():
    prompts=read_pinned("dev.jsonl.gz");keys=read_pinned("dev.key.ndjson")
    kg={k["id"]:k for k in keys}
    check(len(prompts)==len(keys)==len(kg)==288 and len({r["id"] for r in prompts})==288,"coverage")
    out=[]
    for r in prompts:
        k=kg[r["id"]];ledger=replay(r["prompt"])
        check(ledger.sources==frozenset(k["sources"]) and answer(ledger.facts)==k["answer"],"independent replay disagrees")
        out.append((r,k,ledger))
    return out
def score_predictions(rows,preds):
    lookup={}
    for x in preds:
        check(set(x)=={"id","raw"} and x["id"] not in lookup,"prediction ID/schema")
        lookup[x["id"]]=x["raw"]
    check(set(lookup)=={p["id"] for p,k,l in rows},"prediction coverage")
    by={}
    for p,k,l in rows:
        r=evaluate(l,lookup[p["id"]])
        for key in ("total","group:"+k["group"],"language:"+k["language"],"gold:"+closure(l.facts)):
            c=by.setdefault(key,Counter());c["n"]+=1;c.update(r)
            c["exact_final_"+str(int(r["exact"]))+str(int(r["final"]))]+=1
    return {k:dict(v) for k,v in sorted(by.items())}
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("predictions",type=Path);a=p.parse_args()
    print(json.dumps(score_predictions(load_dev(),[json.loads(x) for x in a.predictions.read_text().splitlines()]),indent=2))
