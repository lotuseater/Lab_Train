"""Independently authored public UK/EN quantitative retention panel."""
from collections import Counter
from fractions import Fraction
from pathlib import Path
from string import Formatter
import gzip, hashlib, json

ROOT=Path(__file__).resolve().parent
OPS={"boundary":3,"unitdiff":2,"pp":2,"relative":2,"rate":2,"ceil":2,"mean":4,"overlap":4}
FACTORS={"cm:mm":10,"l:ml":1000,"m:cm":100,"kg:g":1000,"g:mg":1000,"km:m":1000}
WORLDS=("base","changed","irrelevant")
LANGS=("en","uk")
SPLITS=("dev","test")

def answer(op,param,v):
    a,b,*tail=v
    if op=="boundary":
        c=tail[0]
        assert b<c and param in ("cc","co","oc","oo")
        return (a>=b if param[0]=="c" else a>b) and (a<=c if param[1]=="c" else a<c)
    if op=="unitdiff":return a*FACTORS[param]-b
    if op=="pp":
        assert 0<=a<=100 and 0<=b<=100
        return b-a
    if op=="relative":
        assert a>0
        x=Fraction(100*(b-a),a)
    elif op=="rate":
        assert b>0
        x=Fraction(a,b)
    elif op=="ceil":
        assert a>0 and b>0
        return (a+b-1)//b
    elif op=="mean":
        c,d=tail
        assert a>0 and c>0
        x=Fraction(a*b+c*d,a+c)
    elif op=="overlap":
        c,d=tail
        assert 0<=a<b<=24 and 0<=c<d<=24
        return max(0,min(b,d)-max(a,c))
    else:raise ValueError(op)
    if x.denominator!=1:raise ValueError((op,param,v,x))
    return int(x)

def load():
    rs=[]
    for line in (ROOT/"stories.psv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        id,split,op,param,a,b,z,en,eq,uk,uq=line.split("|")
        base,changed,decoy=[tuple(map(int,x.split(","))) for x in (a,b,z)]
        assert split in SPLITS and op in OPS and len(base)==len(changed)==OPS[op]
        assert all(x>=0 for x in (*base,*changed,*decoy))
        assert sum(x!=y for x,y in zip(base,changed))==1 and len(decoy)==2 and decoy[0]!=decoy[1]
        assert answer(op,param,base)!=answer(op,param,changed),(id,base,changed)
        expected=set("abcd"[:OPS[op]])|{"z"}
        for t,q in ((en,eq),(uk,uq)):
            names=[field for _,field,_,_ in Formatter().parse(t) if field is not None]
            assert set(names)==expected and len(names)==len(expected) and not any(c.isdigit() for c in t.replace(":00","")+q),(id,names)
        rs.append(dict(group_id=id,split=split,operation=op,parameter=param,base=base,changed=changed,decoy=decoy,
                       texts={"en":(en,eq),"uk":(uk,uq)}))
    assert len({r["group_id"] for r in rs})==len(rs)==48
    counts=Counter((r["operation"],r["split"]) for r in rs)
    assert all(counts[o,"dev"]==2 and counts[o,"test"]==4 for o in OPS)
    return rs

def format_answer(x,lang):
    if type(x) is bool:return ("yes" if x else "no") if lang=="en" else ("так" if x else "ні")
    return str(x)

def render(s,world,lang):
    v=s["changed"] if world=="changed" else s["base"]
    z=s["decoy"][world=="irrelevant"]
    ctx,q=s["texts"][lang]
    text=ctx.format(**dict(zip("abcd",v)),z=z)
    binary=s["operation"]=="boundary"
    suffix= (" Answer yes or no." if binary else " Answer with a signed integer only, without units.") if lang=="en" else (" Відповідайте так або ні." if binary else " Відповідь — лише ціле число зі знаком за потреби, без одиниць.")
    return text+"\n"+q+suffix

def rows():
    out=[]
    for s in load():
        for lang in LANGS:
            for world in WORLDS:
                id="cqr26-"+s["group_id"]+"-"+lang+"-"+world
                v=s["changed"] if world=="changed" else s["base"]
                gold=format_answer(answer(s["operation"],s["parameter"],v),lang)
                out.append(dict(id=id,group_id=s["group_id"],split=s["split"],operation=s["operation"],language=lang,
                    world=world,prompt=render(s,world,lang),answer=gold,accepted=[gold],eval_only=True))
    assert len({r["id"] for r in out})==len({r["prompt"] for r in out})==len(out)==288
    return out

def encoded(rs):
    return gzip.compress(("".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in rs)).encode(),mtime=0)

if __name__=="__main__":
    rs=rows()
    for split in SPLITS:
        p=ROOT/f"{split}.jsonl.gz";b=encoded([r for r in rs if r["split"]==split]);p.write_bytes(b)
        print(split,len(b),hashlib.sha256(b).hexdigest())
