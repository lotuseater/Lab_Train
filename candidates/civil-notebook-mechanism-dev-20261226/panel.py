"""Derived dev-only mechanism views of #204, no new independent stories."""
from pathlib import Path
from collections import Counter,defaultdict
import gzip,hashlib,json,re,sys
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parent.parent
SRC=ROOT.parent/"civil-scoped-notebooks-20261226"
def verify_sources():
    for line in (ROOT/"SOURCES.tsv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        p,h=line.split("\t");v=(REPO/p).read_bytes()
        if hashlib.sha1(f"blob {len(v)}\0".encode()+v).hexdigest()!=h:raise ValueError("source drift "+p)
verify_sources()
sys.path.insert(0,str(SRC))
from build import OPS,load,atom
from inverse_check import inverse
from score import canonical as old_canonical
STORIES,FORMS=load()
AXES=("group_id","language","difficulty","owner","slot","edit","scope","time","copy")
NO_SCOPE=tuple(k for k in AXES if k!="scope")
ARM=("trace","supplied","missing_scope")
CLARIFY={"en":"clarify","uk":"уточніть"}
# Two dev form families; source records stay byte-identical.
TRACE={
("d1","en"):"At {at}, read notebook «{target}», not «{foil}». Select P and Q, then evaluate {expr}. Output exactly three space-separated values: P, Q, result (integer or ? for an undefined value). If the requested notebook is not identified, output only clarify.",
("d1","uk"):"На {at} прочитайте зошит «{target}», а не зошит «{foil}». Визначте P і Q, потім обчисліть {expr}. Подайте рівно три значення через пробіл: P, Q, результат (ціле число або ? для невизначеного значення). Якщо потрібний зошит не зазначено, подайте лише уточніть.",
("d2","en"):"Using «{target}» as of {at}, excluding «{foil}», state the selected P and Q and calculate {expr}. Reply P Q result as three space-separated integers or ? where undefined. If the notebook is unspecified, reply only clarify.",
("d2","uk"):"За зошитом «{target}» станом на {at}, не за зошитом «{foil}», визначте P і Q та обчисліть {expr}. Відповідь — P Q результат: три значення через пробіл, ціле число або ? за відсутності визначення. Якщо зошит не вказано, напишіть лише уточніть."}
MISSING={
("d1","en"):"At {at}, read the requested notebook. Select P and Q, then evaluate {expr}. Output exactly three space-separated values: P, Q, result (integer or ? for an undefined value). If the requested notebook is not identified, output only clarify.",
("d1","uk"):"На {at} прочитайте потрібний зошит. Визначте P і Q, потім обчисліть {expr}. Подайте рівно три значення через пробіл: P, Q, результат (ціле число або ? для невизначеного значення). Якщо потрібний зошит не зазначено, подайте лише уточніть.",
("d2","en"):"Using the requested notebook as of {at}, state the selected P and Q and calculate {expr}. Reply P Q result as three space-separated integers or ? where undefined. If the notebook is unspecified, reply only clarify.",
("d2","uk"):"За потрібним зошитом станом на {at} визначте P і Q та обчисліть {expr}. Відповідь — P Q результат: три значення через пробіл, ціле число або ? за відсутності визначення. Якщо зошит не вказано, напишіть лише уточніть."}
SUP={
"en":"For this arithmetic-only exercise, the values have already been selected: P={p}; Q={q}. Compute {expr}. Reply with one signed integer or ? if either supplied value is undefined.",
"uk":"У цій суто арифметичній вправі значення вже вибрано: P={p}; Q={q}. Обчисліть {expr}. Подайте одне ціле число або ?, якщо хоча б одне з поданих значень невизначене."}
def k(r,keys=AXES):return tuple(r[x] for x in keys)
def did(arm,identity):
    return "cnmd-"+hashlib.sha256(json.dumps([arm,identity],ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def original():
    verify_sources()
    rs=[]
    for lang in ("en","uk"):
        rr=[json.loads(l) for l in gzip.open(SRC/f"dev.{lang}.jsonl.gz","rt")]
        if len(rr)!=1536 or any(r["split"]!="dev" or r["language"]!=lang for r in rr):raise ValueError("not dev")
        rs+=rr
    if len({r["id"] for r in rs})!=3072:raise ValueError("duplicate source IDs")
    out={}
    for r in rs:
        ident=k(r);d=out.setdefault(ident,{})
        if r["task"] in d:raise ValueError("duplicate task")
        inv=inverse(r["prompt"])
        if any(r[x]!=v for x,v in inv.items()):raise ValueError("source inverse mismatch")
        d[r["task"]]=r
    if len(out)!=1536 or any(set(p)!={"select","compute"} for p in out.values()):raise ValueError("pair coverage")
    return out
def arithmetic(op,vals):
    a,b=vals
    if a is None or b is None:return None
    if op=="add":return a+b
    if op=="sub":return a-b
    if op=="mul":return a*b
    raise ValueError("op")
def verify_supplied(prompt):
    m=re.findall(r"\b([PQ])=(\?|[+-]?[0-9]+)",prompt)
    expr=[k for k,(v,_) in OPS.items() if v in prompt]
    if len(m)!=2 or [x[0] for x in m]!=["P","Q"] or len(expr)!=1:raise ValueError("supplied grammar")
    vals=tuple(None if a=="?" else int(a) for _,a in m)
    return vals,expr[0],arithmetic(expr[0],vals)
def build_panel():
    old=original();trace=[];supplied={};missing={};worlds=[]
    for ident,rr in sorted(old.items()):
        sel,calc=rr["select"],rr["compute"];s=STORIES[sel["group_id"],sel["language"]]
        prefix=sel["prompt"].rsplit("\n",1)[0]
        if calc["prompt"].rsplit("\n",1)[0]!=prefix:raise ValueError("source pair context differs")
        scope=sel["scope"];l=sel["language"];op=sel["operation"];f=sel["template"];at="09:00" if sel["time"]=="early" else "12:30"
        vals=tuple(sel["selected"]);value=arithmetic(op,vals)
        if old_canonical("compute",calc["answer"])!=(value,):raise ValueError("old arithmetic mismatch")
        q=TRACE[f,l].format(at=at,target=s["titles"][scope],foil=s["titles"][1-scope],expr=OPS[op][0])
        p=prefix+"\n"+q;inv=inverse(p)
        if tuple(inv["selected"])!=vals or inv["answer"]!=atom(value) or inv["scope"]!=scope or inv["task"]!="compute":raise ValueError("trace inverse mismatch")
        tid=did("trace",ident)
        trace.append(dict(id=tid,prompt=p))
        # Unique supplied inputs are deduplicated globally by language, expression and values.
        sp=SUP[l].format(p=atom(vals[0]),q=atom(vals[1]),expr=OPS[op][0]);sid=did("supplied",sp)
        if verify_supplied(sp)!=(vals,op,value):raise ValueError("supplied inverse mismatch")
        if sid in supplied and supplied[sid]["prompt"]!=sp:raise ValueError("supplied ID collision")
        supplied[sid]=dict(id=sid,prompt=sp)
        mid=did("missing_scope",k(sel,NO_SCOPE))
        mp=prefix+"\n"+MISSING[f,l].format(at=at,expr=OPS[op][0])
        if re.findall(r"«[^»]+»",mp.splitlines()[-1]):raise ValueError("scope leaked")
        if mid in missing and missing[mid]["prompt"]!=mp:raise ValueError("scope twins differ outside query")
        missing[mid]=dict(id=mid,prompt=mp)
        # Require the two original scoped versions to resolve different value tuples.
        mate=dict(sel);mate["scope"]=1-scope
        if tuple(old[k(mate)]["select"]["selected"])==vals:raise ValueError("ambiguous scope lacks value contrast")
        worlds.append(dict(**{x:sel[x] for x in AXES},template=f,operation=op,selected=list(vals),result=value,
                           trace=tid,supplied=sid,missing_scope=mid,old_select=sel["id"],old_compute=calc["id"]))
    panels={"trace":trace,"supplied":list(supplied.values()),"missing_scope":list(missing.values())}
    for arm,rs in panels.items():
        if len({x["id"] for x in rs})!=len(rs) or len({x["prompt"] for x in rs})!=len(rs):raise ValueError("duplicate derived prompt "+arm)
    if len(trace)!=1536 or len(missing)!=768:raise ValueError("derived coverage")
    return panels,worlds
def write_panel(arm,path):
    rs,_=build_panel()
    with Path(path).open("x",encoding="utf-8") as f:
        for r in rs[arm]:f.write(json.dumps(r,ensure_ascii=False)+"\n")
if __name__=="__main__":
    import argparse
    a=argparse.ArgumentParser();a.add_argument("arm",choices=ARM);a.add_argument("output");p=a.parse_args();write_panel(p.arm,p.output)
