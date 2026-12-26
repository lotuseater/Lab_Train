"""Pinned overlap, surface audit, and artificial (not learned) controls."""
import gzip,hashlib,json,re
from collections import Counter,defaultdict
from build import ROOT,SPLITS,MODES,read,dumps,TAIL
from score import norm,score,compare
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
MODES_CONTROL=("gold","always_plain","always_object","opposite_format","wrong_content","opposite_format_wrong","object_only_content_wrong","ambiguous_extra","unrecognized_object","fixed_world")
def predictions(keys,mode):
    if mode not in MODES_CONTROL:raise ValueError(mode)
    out=[]
    for k in keys:
        m=k["mode"];wrong=mode in ("wrong_content","opposite_format_wrong") or (mode=="object_only_content_wrong" and m=="object") or (mode=="fixed_world" and k["world"]==1)
        a=k["foil" if wrong else "aliases"][0]
        f="plain" if mode=="always_plain" else "object" if mode=="always_object" else ("object" if m=="plain" else "plain") if mode in ("opposite_format","opposite_format_wrong") else m
        raw=a if f=="plain" else dumps({"answer":a})
        if mode=="ambiguous_extra":raw=a+"\n"+k["foil"][0]
        if mode=="unrecognized_object":raw=dumps({"answer":"?"})
        out.append(dict(id=k["id"],raw=raw))
    return out
def surface(keys,prompts):
    p={x["id"]:x["prompt"] for x in prompts};idx={(k["group"],k["language"],k["world"],k["mode"]):k["id"] for k in keys}
    out=Counter(format_pairs=0,format_content_identical=0,world_pairs=0,same_word_multiset=0,same_word_count=0,same_char_count=0)
    for g,l,w,m in idx:
        q=p[idx[g,l,w,m]]
        if m=="plain":
            r=p[idx[g,l,w,"object"]];out["format_pairs"]+=1
            out["format_content_identical"]+=q.removesuffix(" "+TAIL[l]["plain"])==r.removesuffix(" "+TAIL[l]["object"])
        if w==0:
            r=p[idx[g,l,1,m]];x,y=Counter(re.findall(r"\w+",norm(q))),Counter(re.findall(r"\w+",norm(r)))
            out["world_pairs"]+=1;out["same_word_multiset"]+=x==y;out["same_word_count"]+=sum(x.values())==sum(y.values());out["same_char_count"]+=len(q)==len(r)
    return out
def run():
    po=[p["prompt"] for s in SPLITS for p in read(ROOT/f"{s}.jsonl")]
    o={"kind":"artificial responses; no inference","overlap":overlap(po),"splits":{}}
    for s in SPLITS:
        k=read(ROOT/f"{s}.key.ndjson");p={m:predictions(k,m) for m in MODES_CONTROL}
        o["splits"][s]={"surface":surface(k,read(ROOT/f"{s}.jsonl")),
            "controls":{m:score(k,v) for m,v in p.items()},
            "gold_to_opposite":compare(k,p["gold"],p["opposite_format"]),
            "gold_to_wrong_object":compare(k,p["gold"],p["object_only_content_wrong"])}
    return o
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":"),ensure_ascii=False))
