"""Score primary and reported layers separately; pair owner alternatives."""
from collections import defaultdict
from itertools import product
import json,argparse
from pathlib import Path
from build import ROOTS,SIGNS,POL,OWNERS,SPLITS,readrows
KEYS=("owner","current_A","current_C","quote_original","quote_current","label","for_roots","against_roots")
def gold(r):return {k:r[k] for k in KEYS}
def valid(p):
    if not isinstance(p,dict) or any(k not in p for k in KEYS) or p["owner"] not in OWNERS or p["current_A"] not in SIGNS or p["current_C"] not in SIGNS:return False
    if p["quote_original"] not in ("matches","opposes","withdrawn"):return False
    c,a=p["current_C"],p["current_A"]
    rel="withdrawn" if c=="u" else "no_current_finding" if a=="u" else "matches" if c==a else "opposes"
    if p["quote_current"]!=rel or (p["quote_original"]=="withdrawn")!=(c=="u"):return False
    if p["owner"]=="C" and (a=="u" or p["quote_original"]!=p["quote_current"]):return False
    if p["owner"]=="A" and c=="u":return False
    rs=[]
    for k in KEYS[6:]:
        v=p[k]
        if not isinstance(v,list) or any(not isinstance(x,str) or x not in ROOTS for x in v) or len(v)!=len(set(v)):return False
        rs.extend(v)
    if len(rs)!=len(set(rs)):return False
    pos,neg=p["for_roots"],p["against_roots"]
    if ("A" in pos)!= (a=="p") or ("A" in neg)!=(a=="n"):return False
    return p["label"]==("conflicting" if pos and neg else "supported" if pos else "refuted" if neg else "unknown")
def metrics(r,p):
    ok=valid(p);m=dict(present=p is not None,valid=ok,**{k:ok and p[k]==r[k] for k in KEYS[:6]})
    m["roots"]=ok and all(set(r[k])==set(p[k]) for k in KEYS[6:])
    m["primary"]=m["current_A"] and m["label"] and m["roots"]
    m["retelling"]=m["current_C"] and m["quote_original"] and m["quote_current"]
    m["full"]=m["owner"] and m["primary"] and m["retelling"]
    return m
def sets(rows):
    own=defaultdict(dict);langs=defaultdict(list);styles=defaultdict(list);worlds=defaultdict(list)
    for r in rows:
        k=r["family_id"],r["language"],r["style"]
        if r["owner"] in own[k]:raise ValueError("duplicate pair")
        own[k][r["owner"]]=r
        langs[r["world_id"],r["style"]].append(r);styles[r["world_id"],r["language"]].append(r);worlds[r["world_id"]].append(r)
    if any(set(p)!=set(OWNERS) for p in own.values()) or any(len(p)!=2 for p in (*langs.values(),*styles.values())) or any(len(p)!=4 for p in worlds.values()):raise ValueError("incomplete pair")
    return dict(owner=[tuple(p[k] for k in OWNERS) for p in own.values()],language=list(langs.values()),wording=list(styles.values()),all4=list(worlds.values()))
def score(rows,pred):
    ids={r["id"] for r in rows}
    if not rows or len(ids)!=len(rows) or set(pred)-ids:raise ValueError("invalid IDs")
    mm={r["id"]:metrics(r,pred.get(r["id"])) for r in rows}
    strata=defaultdict(list)
    for r in rows:
        for k in ("language","group_id","domain","form","owner","revision","label","quote_current","quote_original"):strata[k+"="+r[k]].append(r)
    def summ(rs):return dict(total=len(rs),**{k:sum(mm[r["id"]][k] for r in rs) for k in next(iter(mm.values()))})
    def both(ps):return dict(total=len(ps),**{"all_"+k:sum(all(mm[r["id"]][k] for r in p) for p in ps) for k in ("primary","retelling","owner","label","roots","full")})
    pairs=sets(rows)
    owner=pairs["owner"]
    return dict(overall=summ(rows),strata={k:summ(v) for k,v in sorted(strata.items())},
        contrasts={k:both(v) for k,v in pairs.items()},
        owner_subsets={k:both([p for p in owner if (p[0][field]!=p[1][field])==changed]) for field in ("label","current_A","current_C","quote_current","quote_original") for changed in (True,False) for k in (field+("_changed" if changed else "_same"),)})
def readpred(path):
    def strict(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    out={}
    for l in Path(path).read_text().splitlines():
        r=json.loads(l,object_pairs_hook=strict);i=r.pop("id")
        if not isinstance(i,str) or i in out:raise ValueError("duplicate ID")
        out[i]=r
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("predictions");p.add_argument("--split",choices=SPLITS,default="test");a=p.parse_args()
    print(json.dumps(score(readrows(a.split),readpred(a.predictions)),sort_keys=True,indent=2))
