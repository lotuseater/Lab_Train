"""Structured scorer for certain attribution and feasible joint panels."""
from collections import defaultdict
from pathlib import Path
import argparse,json
from build import ROOTS,SCOPES,REFS,SPLITS,readrows
KEYS=("scope","certain","alternatives")
def gold(r):return {k:r[k] for k in KEYS}
def state_norm(s):
    if not isinstance(s,dict) or any(k not in s for k in ("label","for_roots","against_roots")):raise ValueError("state")
    pos,neg=s["for_roots"],s["against_roots"]
    for a in (pos,neg):
        if not isinstance(a,list) or any(not isinstance(x,str) or x not in ROOTS for x in a) or len(a)!=len(set(a)):raise ValueError("roots")
    if set(pos)&set(neg):raise ValueError("intersection")
    label="conflicting" if pos and neg else "supported" if pos else "refuted" if neg else "unknown"
    if s["label"]!=label:raise ValueError("label")
    return dict(label=label,for_roots=sorted(pos),against_roots=sorted(neg))
def panel_norm(p):
    if not isinstance(p,dict) or set(p)!=set(SCOPES):raise ValueError("panel")
    return {k:state_norm(p[k]) for k in SCOPES}
def normalize(p):
    if not isinstance(p,dict) or any(k not in p for k in KEYS) or p["scope"] not in REFS:raise ValueError("prediction")
    ref=p["scope"];feasible=SCOPES if ref=="U" else (ref,)
    alt=p["alternatives"]
    if not isinstance(alt,dict) or set(alt)!=set(feasible):raise ValueError("alternatives")
    states={k:panel_norm(alt[k]) for k in feasible};certain=panel_norm(p["certain"])
    a_sign=set();b_states=defaultdict(set)
    for k,panel in states.items():
        for x,s in panel.items():
            pos,neg=s["for_roots"],s["against_roots"]
            sa="p" if "A" in pos else "n" if "A" in neg else "u"
            sb="p" if "B" in pos else "n" if "B" in neg else "u"
            if (sa!="u")!=(x==k):raise ValueError("bad one-hot assignment")
            if x==k:a_sign.add(sa)
            b_states[x].add(sb)
    if len(a_sign)!=1 or any(len(st)!=1 for st in b_states.values()):raise ValueError("inconsistent alternatives")
    for k in SCOPES:
        pos=set.intersection(*(set(states[x][k]["for_roots"]) for x in feasible));neg=set.intersection(*(set(states[x][k]["against_roots"]) for x in feasible))
        if pos!=set(certain[k]["for_roots"]) or neg!=set(certain[k]["against_roots"]):raise ValueError("certain must equal intersection")
    return dict(scope=ref,certain=certain,alternatives=states)
def metrics(r,p):
    g=normalize(gold(r))
    try:v=normalize(p)
    except (ValueError,TypeError,KeyError):v=None
    ok=v is not None
    m=dict(present=p is not None,valid=ok,scope=ok and v["scope"]==g["scope"],certain=ok and v["certain"]==g["certain"],alternatives=ok and v["alternatives"]==g["alternatives"])
    m["certain_labels"]=ok and all(v["certain"][k]["label"]==g["certain"][k]["label"] for k in SCOPES)
    m["alternatives_labels"]=ok and set(v["alternatives"])==set(g["alternatives"]) and all(v["alternatives"][x][k]["label"]==g["alternatives"][x][k]["label"] for x in g["alternatives"] for k in SCOPES)
    m["full"]=all(m[k] for k in KEYS)
    return m
def sets(rows):
    fam=defaultdict(dict);langs=defaultdict(list);styles=defaultdict(list);worlds=defaultdict(list)
    for r in rows:
        k=r["family_id"],r["language"],r["style"];f=(r["scope"],r["guess"])
        if f in fam[k]:raise ValueError("duplicate variant")
        fam[k][f]=r
        langs[r["world_id"],r["style"]].append(r);styles[r["world_id"],r["language"]].append(r);worlds[r["world_id"]].append(r)
    want={(k,g) for k in REFS for g in SCOPES}
    if any(set(p)!=want for p in fam.values()) or any(len(p)!=2 for p in (*langs.values(),*styles.values())) or any(len(p)!=4 for p in worlds.values()):raise ValueError("incomplete contrast")
    out=defaultdict(list)
    for by in fam.values():
        out["resolved_cube"].append([by[k,g] for k in SCOPES for g in SCOPES])
        out["unknown_pair"].append([by["U",g] for g in SCOPES])
        out["all6"].append(list(by.values()))
        for k in REFS:out["guess"].append([by[k,g] for g in SCOPES])
        for g in SCOPES:
            out["scope_xy"].append([by[k,g] for k in SCOPES])
            for k in SCOPES:out["scope_"+k.lower()+"u"].append([by[k,g],by["U",g]])
    out.update(language=list(langs.values()),wording=list(styles.values()),all4=list(worlds.values()))
    return dict(out)
def score(rows,pred):
    ids={r["id"] for r in rows}
    if not rows or len(ids)!=len(rows) or set(pred)-ids:raise ValueError("invalid IDs")
    mm={r["id"]:metrics(r,pred.get(r["id"])) for r in rows};strata=defaultdict(list)
    for r in rows:
        for k in ("language","group_id","domain","form","scope","guess"):strata[k+"="+r[k]].append(r)
    def summ(rs):return dict(total=len(rs),**{k:sum(mm[r["id"]][k] for r in rs) for k in next(iter(mm.values()))})
    def both(ps):return dict(total=len(ps),**{"all_"+k:sum(all(mm[r["id"]][k] for r in p) for p in ps) for k in ("scope","certain","alternatives","certain_labels","alternatives_labels","full")})
    pairs=sets(rows)
    return dict(overall=summ(rows),strata={k:summ(v) for k,v in sorted(strata.items())},contrasts={k:both(v) for k,v in pairs.items()},
        xy_label_changed=both([p for p in pairs["scope_xy"] if any(p[0]["certain"][k]["label"]!=p[1]["certain"][k]["label"] for k in SCOPES)]),
        xy_label_same=both([p for p in pairs["scope_xy"] if all(p[0]["certain"][k]["label"]==p[1]["certain"][k]["label"] for k in SCOPES)]))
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
