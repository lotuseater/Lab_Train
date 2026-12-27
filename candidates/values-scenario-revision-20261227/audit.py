"""Actual overlap and deterministic artificial controls; no model inference."""
import gzip,hashlib,json,re,unicodedata
from collections import Counter,defaultdict
from build import ROOT,read,label,ALL
from oracle import extract
from score import score
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def grams(s):
    w=re.findall(r"\w+",norm(s));return set(zip(w,w[1:],w[2:],w[3:],w[4:]))
def overlap(prompts):
    idx=defaultdict(list);sizes=[]
    for i,q in enumerate(prompts):
        g=grams(q);sizes.append(len(g))
        for t in g:idx[t].append(i)
    new={norm(p) for p in prompts};n=exact=near=files=0;mx=0
    for line in (ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines()[1:]:
        p,h=line.split("\t");b=(ROOT.parent.parent/p).read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError(p)
        if p.endswith(".gz"):b=gzip.decompress(b)
        files+=1
        for line in b.splitlines():
            r=json.loads(line);q=r.get("prompt",r.get("text"))
            if not isinstance(q,str):raise ValueError(p)
            n+=1;exact+=norm(q) in new;g=grams(q)
            for i,c in Counter(i for t in g for i in idx.get(t,())).items():
                j=c/(sizes[i]+len(g)-c);mx=max(mx,j);near+=j>=.25
    return dict(files=files,prior_prompts=n,new=len(prompts),new_unique=len(new),exact=exact,word5_max_jaccard=mx,pairs_ge_025=near)
def signature(v,field):
    a=v["answer"]
    return json.dumps(a if field=="joint" else {f:a[f] for f in ("a","b","r","frontier")} if field=="values_joint" else a[field],sort_keys=True)
def surface(rows,keys):
    lookup={r["id"]:r["prompt"] for r in rows};groups=defaultdict(list)
    for k in keys:groups[tuple(sorted(Counter(re.findall(r"\w+",norm(lookup[k["id"]]))).items()))].append(k)
    fields=("live","a","b","r","frontier","values_joint","joint")
    res={"groups":len(groups),"size_hist":dict(Counter(len(g) for g in groups.values()))}
    for what,flt in (("all",lambda k:True),("declaration",lambda k:k["declare_last"])):
        n=sum(flt(x) for k in keys for x in [k])
        res[what]={"n":n,"best_possible_bow":{f:sum(max(Counter(signature(x,f) for x in v if flt(x)).values(),default=0) for v in groups.values()) for f in fields}}
    # Every family/pattern/lang has six exactly matched revision pairs once.
    map_={(x["group"],x["language"],x["pattern"],tuple(x["declared"]),x["declare_last"]):x for x in keys}
    pairs=[(k,map_[g,l,j,d,not last]) for (g,l,j,d,last),k in map_.items() if last]
    res["matched_pairs"]={"n":len(pairs),**{f:sum(signature(a,f)!=signature(b,f) for a,b in pairs) for f in fields}}
    return res
def controls(rows,keys,split):
    prompts={r["id"]:r["prompt"] for r in rows};pred=defaultdict(list)
    for k in keys:
        codes,ab,live,old,middle=extract(prompts[k["id"]],k["language"],split)
        def ans(scope,val_scope=None):
            return {**label(ab,scope if val_scope is None else val_scope),"live":[codes[i] for i in scope]}
        cand={"gold":ans(live),"stale_archive":ans(old),"previous_signed":ans(middle),
              "always_all_worlds":ans(ALL),"always_declared_pair":ans(tuple(k["declared"])),
              "right_scope_wrong_values_all":ans(live,ALL),"right_values_stale_scope":ans(old,live)}
        for name,a in cand.items():pred[name].append(dict(id=k["id"],raw=json.dumps(a)))
    return {name:score(keys,values)["all"] for name,values in pred.items()}
if __name__=="__main__":
    data=[(read(ROOT/f"{s}.jsonl.gz"),read(ROOT/f"{s}.key.ndjson.gz")) for s in ("dev","test")]
    print(json.dumps(dict(kind="synthetic exact diagnostics; no learned predictions",overlap=overlap([x["prompt"] for p,k in data for x in p]),surface={s:surface(p,k) for s,(p,k) in zip(("dev","test"),data)},controls={s:controls(p,k,s) for s,(p,k) in zip(("dev","test"),data)},labels={s:{f:dict(Counter(k["answer"][f] for k in ks)) for f in ("a","b","r","frontier")} for s,(_,ks) in zip(("dev","test"),data)}),indent=2,sort_keys=True))
