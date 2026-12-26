"""Fictional scoped notebook candidate, UK/EN. No external data."""
from collections import Counter
from itertools import product
from pathlib import Path
import gzip,hashlib,json,operator,re
ROOT=Path(__file__).resolve().parent
SPLITS=("train","dev","test");LANGS=("en","uk");DIFF=("small","large")
TASKS=("select","compute");OPS={"add":("P + Q",operator.add),"sub":("P - Q",operator.sub),"mul":("P * Q",operator.mul)}
RULE={
 "en":"For this exercise each notebook has its own local definitions of P and Q. Only the owner's signed correction changes the specified symbol in that notebook from its stated time onward; the other symbol stays as before. A withdrawal leaves that symbol undefined, not zero. An unapproved draft and an archival copy do not change any definition. Never borrow a value from the other notebook. The initial entries apply at 09:00; at 12:30 use the valid later version.",
 "uk":"У цій вправі кожен зошит має власні локальні визначення P і Q. Лише підписана автором правка змінює зазначений символ у його зошиті від указаного часу; інший символ лишається без змін. Вилучення залишає символ невизначеним, а не нульовим. Незатверджена чернетка й архівна копія не змінюють визначень. Не переносіть значень з іншого зошита. На 09:00 діють початкові записи; на 12:30 — чинна пізніша версія."
}

def psv(name):return [x.split("|") for x in (ROOT/name).read_text().splitlines() if x and not x.startswith("#")]
def load():
    forms={}
    for fid,split,lang,*v in psv("forms.psv"):
        if len(v)!=7 or (fid,lang) in forms:raise ValueError(fid)
        f=dict(zip(("initial","signed","draft","copy","order","select","compute"),v))
        f["order"]=f["order"].split(",");f["split"]=split
        if set(f["order"])!={"oldA","oldB","signed","draft","copy"}:raise ValueError(fid)
        forms[fid,lang]=f
    bysplit={s:sorted({k[0] for k,f in forms.items() if f["split"]==s}) for s in SPLITS}
    stories={};used={l:set() for l in LANGS};titles={l:set() for l in LANGS}
    for gid,split,domain,op,small,large,et,en,ut,un,ec,uc in psv("stories.psv"):
        nums=dict(small=tuple(map(int,small.split(","))),large=tuple(map(int,large.split(","))))
        if any(len(v)!=5 or len(set(v))!=5 or 0 in v for v in nums.values()):raise ValueError(gid)
        fid=bysplit[split][(int(gid[1:])-1)%len(bysplit[split])]
        for lang,ts,ns,ctx in (("en",et,en,ec),("uk",ut,un,uc)):
            tt=ts.split(";");name=[n.split("~") for n in ns.split(";")]
            if lang=="en":name=[[x[0],x[0]] for x in name]
            if len(tt)!=2 or len(name)!=3 or any(len(x)!=2 for x in name):raise ValueError(gid)
            if set(tt)&titles[lang] or {x[0] for x in name}&used[lang]:raise ValueError("source overlap "+gid)
            titles[lang].update(tt);used[lang].update(x[0] for x in name)
            stories[gid,lang]=dict(gid=gid,split=split,domain=domain,op=op,fid=fid,nums=nums,titles=tt,names=name,context=ctx,lang=lang)
    if len(stories)!=48 or Counter(s["split"] for s in stories.values())!={"train":24,"dev":12,"test":12}:raise ValueError("story count")
    return stories,forms

def selected(nums,owner,slot,edit,scope,time):
    a,b,c,d,k=nums
    vv=[[a,b],[c,d]]
    if time=="current" and owner==scope:vv[owner][slot]=k if edit=="replace" else None
    return tuple(vv[scope])

def computed(op,values):
    return None if None in values else OPS[op][1](*values)

def atom(v):return "?" if v is None else str(v)
def answer(task,op,values):
    return " ".join(map(atom,values)) if task=="select" else atom(computed(op,values))

def render(s,f,nums,owner,slot,edit,scope,time,copy,task):
    a,b,c,d,k=nums;symbol="PQ"[slot]
    e=f"{symbol}={k}" if edit=="replace" else (f"{symbol} withdrawn without replacement" if s["lang"]=="en" else f"{symbol} вилучено без заміни")
    def info(i):
        name,gen=s["names"][i];return dict(author=name,author_g=gen,book=s["titles"][i])
    entries=dict(oldA=f["initial"].format(**info(0),p=a,q=b),oldB=f["initial"].format(**info(1),p=c,q=d),
                 signed=f["signed"].format(**info(owner),edit=e),draft=f["draft"].format(**info(1-owner),edit=e))
    if copy:
        entries["copy"]=f["copy"].format(relay=s["names"][2][0],relay_g=s["names"][2][1],ta=s["titles"][0],tb=s["titles"][1],ax=a,ay=b,bx=c,by=d)
    q=f[task].format(at="09:00" if time=="early" else "12:30",target=s["titles"][scope],foil=s["titles"][1-scope],expr=OPS[s["op"]][0])
    return "\n".join([s["context"],RULE[s["lang"]],*[entries[j] for j in f["order"] if j in entries],q])

def rows():
    stories,forms=load();out=[]
    for (gid,l),s in sorted(stories.items()):
        f=forms[s["fid"],l]
        for diff,owner,slot,edit,scope,time,copy,task in product(DIFF,range(2),range(2),("replace","withdraw"),range(2),("early","current"),(False,True),TASKS):
            nums=s["nums"][diff];vals=selected(nums,owner,slot,edit,scope,time)
            identity="|".join(map(str,(gid,l,diff,owner,slot,edit,scope,time,copy,task)))
            id="csn26-"+hashlib.sha256(identity.encode()).hexdigest()
            out.append(dict(id=id,group_id=gid,language=l,split=s["split"],domain=s["domain"],template=s["fid"],operation=s["op"],
                difficulty=diff,owner=owner,slot=slot,edit=edit,scope=scope,time=time,copy=copy,task=task,
                selected=list(vals),answer=answer(task,s["op"],vals),
                prompt=render(s,f,nums,owner,slot,edit,scope,time,copy,task)))
    assert len(out)==12288 and len({r["id"] for r in out})==len({r["prompt"] for r in out})==len(out)
    return out

def encode(rs):return gzip.compress("".join(json.dumps(r,ensure_ascii=False,separators=(",",":"),sort_keys=True)+"\n" for r in rs).encode(),mtime=0)
if __name__=="__main__":
    rs=rows()
    for s,l in product(SPLITS,LANGS):
        p=ROOT/f"{s}.{l}.jsonl.gz";b=encode([r for r in rs if (r["split"],r["language"])==(s,l)])
        p.write_bytes(b);print(p.name,len(b),hashlib.sha256(b).hexdigest())
