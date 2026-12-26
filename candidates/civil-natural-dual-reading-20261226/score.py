"""Exact, paired, family-level scorer. Input predictions JSONL: id + raw."""
from collections import Counter,defaultdict
import json,re,unicodedata
from build import read
FIELDS=("evidence","detail")
def norm(x):
    return " ".join(unicodedata.normalize("NFC",x).casefold().replace("’","'").replace("ʼ","'").split())
def pairs(k):
    return {f:{norm(x) for x in k["aliases"][f]} for f in FIELDS}
def unique_object(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError("duplicate field")
        out[k]=v
    return out
def parse(raw):
    if not isinstance(raw,str):return None
    try:
        p=json.loads(raw,object_pairs_hook=unique_object)
        if not isinstance(p,dict) or set(p)!=set(FIELDS) or any(not isinstance(x,str) or not norm(x) for x in p.values()):return None
        return {f:norm(p[f]) for f in FIELDS}
    except (ValueError,TypeError,RecursionError):return None
def score(keys,predictions):
    byid={k["id"]:k for k in keys}
    if len(byid)!=len(keys):raise ValueError("duplicate key")
    raw={}
    for p in predictions:
        if set(p)!={"id","raw"} or p["id"] in raw:raise ValueError("prediction schema or duplicate id")
        raw[p["id"]]=p["raw"]
    if set(raw)!=set(byid):raise ValueError("prediction ID coverage")
    if len({k["split"] for k in keys})!=1:raise ValueError("score exactly one split")
    parsed={i:parse(raw[i]) for i in byid}
    # Crucial: semantic equivalence uses predeclared aliases rather than literal strings.
    gold={i:pairs(k) for i,k in byid.items()}
    ok={i:{f:parsed[i] is not None and parsed[i][f] in gold[i][f] for f in FIELDS} for i in byid}
    family=defaultdict(list);topic=defaultdict(list);lang=defaultdict(list)
    idx={}
    for i,k in byid.items():
        idx[k["group"],k["language"],k["a"],k["b"]]=i
        family[k["group"]].append(i);topic[k["topic"]].append(i);lang[k["language"]].append(i)
    def totals(ids):
        return {"n":len(ids),"invalid":sum(parsed[i] is None for i in ids),**{f:sum(ok[i][f] for i in ids) for f in FIELDS},"joint":sum(all(ok[i].values()) for i in ids)}
    def concept(i,f):
        k=byid[i]
        if parsed[i] is None:return None
        # Recognise either of the group's two authored response classes.
        for bit in (0,1):
            a,b=k["a"],k["b"]
            if f=="evidence":a=bit
            else:b=bit
            j=idx[k["group"],k["language"],a,b]
            if parsed[i][f] in gold[j][f]:return bit
        return None
    edges={axis:Counter(n=0,changed_field_correct=0,invariant_field_correct=0,joint_endpoints_correct=0,wrong_invariant=0,recognized_spillover=0) for axis in FIELDS}
    bilingual=Counter(n=0,semantic_agreement=0,joint_endpoints_correct=0)
    for (g,l,a,b),i in idx.items():
        for axis,bit,j in [("evidence",a,idx[g,l,1-a,b]),("detail",b,idx[g,l,a,1-b])]:
            if bit:continue
            inv=next(f for f in FIELDS if f!=axis)
            e=edges[axis];e["n"]+=1
            change=ok[i][axis] and ok[j][axis];stay=ok[i][inv] and ok[j][inv]
            e["changed_field_correct"]+=change;e["invariant_field_correct"]+=stay;e["joint_endpoints_correct"]+=change and stay
            p,q=concept(i,inv),concept(j,inv)
            e["wrong_invariant"]+=p is not None and p==q and not stay
            e["recognized_spillover"]+=p is not None and q is not None and p!=q
        if l=="uk":
            j=idx[g,"en",a,b];bilingual["n"]+=1
            bilingual["semantic_agreement"]+=all(concept(i,f) is not None and concept(i,f)==concept(j,f) for f in FIELDS)
            bilingual["joint_endpoints_correct"]+=all(ok[i].values()) and all(ok[j].values())
    return {"overall":totals(list(byid)),"by_topic":{g:totals(ids) for g,ids in topic.items()},"by_language":{g:totals(ids) for g,ids in lang.items()},"by_family":{g:totals(ids) for g,ids in family.items()},"exact_families":sum(all(all(ok[i].values()) for i in ids) for ids in family.values()),"families":len(family),"edges":edges,"bilingual":bilingual}
def compare(keys,baseline,candidate):
    """Paired counts, never treat correlated variants as independent trials."""
    a=score(keys,baseline);b=score(keys,candidate)
    ai={r["id"]:parse(r["raw"]) for r in baseline};bi={r["id"]:parse(r["raw"]) for r in candidate}
    groups=defaultdict(list);counts={f:Counter(both_right=0,repair=0,loss=0,both_wrong=0) for f in (*FIELDS,"joint")}
    for k in keys:
        ident=k["id"];gold=pairs(k)
        x={f:ai[ident] is not None and ai[ident][f] in gold[f] for f in FIELDS}
        y={f:bi[ident] is not None and bi[ident][f] in gold[f] for f in FIELDS}
        x["joint"]=all(x.values());y["joint"]=all(y.values())
        for f in counts:counts[f][{(True,True):"both_right",(False,True):"repair",(True,False):"loss",(False,False):"both_wrong"}[x[f],y[f]]]+=1
        groups[k["group"]].append((x,y))
    return dict(baseline=a,candidate=b,transitions=counts,families_with_any_detail_loss=sum(any(x["detail"] and not y["detail"] for x,y in members) for members in groups.values()),families_with_any_evidence_loss=sum(any(x["evidence"] and not y["evidence"] for x,y in members) for members in groups.values()))
if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("key");ap.add_argument("predictions");ap.add_argument("--baseline");args=ap.parse_args()
    k=read(args.key);p=read(args.predictions);result=compare(k,read(args.baseline),p) if args.baseline else score(k,p)
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
