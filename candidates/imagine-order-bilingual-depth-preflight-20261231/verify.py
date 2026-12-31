import collections, hashlib, json, pathlib, re, sys
root=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else ".")
worlds={}; all_questions=set(); stats=collections.Counter(); crosses=0; checks=0; maxbytes=0
for file in sorted(root.glob("pilot-*.jsonl")):
    rows=[json.loads(s) for s in file.read_text().splitlines()]
    assert len(rows)==144
    for r in rows:
        h,q,prose=r["question"].split("\n")
        maxbytes=max(maxbytes,len(r["question"].encode()))
        assert h.startswith("Geometry: ") and q.startswith("Geometry query: ")
        names,frame,facts=h[len("Geometry: "):].split(" | ")
        names=names.split(); assert frame=="1 1" and 14<=len(names)<=16
        f=[tuple(x.split()) for x in facts.split("; ")]
        ax,u,v=q[len("Geometry query: "):].split()
        assert r["named_query"]=={"kind":ax,"a":u,"b":v}
        assert r["options"]==["yes","no","unknown"] and r["reply"]=="words" and r["header"]=="geometry"
        assert len(f)==len(set(f))
        # Independent all-pairs shortest paths; no generator calls.
        d={(k,a,b):0 if a==b else 1000 for k in ("left","above") for a in names for b in names}
        for k,a,b,c in f:
            assert k in ("left","above") and a!=b and c=="0.05"
            d[k,a,b]=1
        for k in ("left","above"):
            for v0 in names:
                for a in names:
                    for b in names:
                        d[k,a,b]=min(d[k,a,b],d[k,a,v0]+d[k,v0,b])
        for k in ("left","above"):
            assert not any(d[k,a,b]<1000 and d[k,b,a]<1000 for a in names for b in names if a!=b)
        want=0 if d[ax,u,v]<1000 else 1 if d[ax,v,u]<1000 else 2
        assert want==r["answer"]; assert r["class"]==("unknown" if want==2 else "decided")
        if want!=2: assert r["distance"]==r["depth"]==min(d[ax,u,v],d[ax,v,u]) and 5<=r["depth"]<=9
        else:
            other="above" if ax=="left" else "left"
            crosses+=min(d[other,u,v],d[other,v,u])<1000
            assert any(k==ax and u in (a,b) for k,a,b,c in f) and any(k==ax and v in (a,b) for k,a,b,c in f)
        # Parse both language descriptions independently: facts, relation and asked ordered pair.
        lang=r["language"]; sep="Питання: чи " if lang=="uk" else "Question: is "
        prefix,ask=prose.split(sep)
        words={"left":"ліворуч від","above":"вище за"} if lang=="uk" else {"left":"is left of","above":"is above"}
        exp=[(k,a,b) for k,a,b,c in f]
        decoded=[]
        for a,rel,b in re.findall(r"\b([A-P]) ("+"|".join(re.escape(x) for x in words.values())+r") ([A-P])\.",prefix):
            decoded.append((next(k for k,x in words.items() if x==rel),a,b))
        assert exp==decoded
        qrel="above" if ax=="above" else "left of"
        assert ask.startswith((u+" "+words[ax]+" "+v+"?") if lang=="uk" else (u+" "+qrel+" "+v+"?"))
        assert len(r["scene"])==3
        signs=set()
        for scene in r["scene"]:
            by={x["label"]:x for x in scene};assert set(by)==set(names) and len(by)==len(scene)
            for a in names:
                p=by[a];assert 0<=p["x"]<=1 and 0<=p["y"]<=1 and p["w"]==p["h"]==.04
            for k,a,b,c in f:
                dim="x" if k=="left" else "y"
                assert by[b][dim]-by[a][dim]>=float(c)-1e-6;checks+=1
            dim="x" if ax=="left" else "y"
            signs.add(by[u][dim]<by[v][dim])
        assert len(signs)==r["orders_shown"] and len(signs)==(2 if want==2 else 1)
        if want!=2: assert signs=={want==0}
        else: assert r["orders_among_twelve"]==2
        world=(len(names),tuple(sorted(f)))
        identity=(world, json.dumps(r["scene"],sort_keys=True))
        entry=worlds.setdefault(r["video"],{"identity":identity,"rows":set(),"file":file.name})
        assert entry["identity"]==identity and entry["file"]==file.name
        key=(ax,u,v,lang,want)
        assert key not in entry["rows"];entry["rows"].add(key)
        assert r["question"] not in all_questions;all_questions.add(r["question"])
        stats[(lang,ax,want)]+=1
assert len(worlds)==24 and len(set(e["identity"][0] for e in worlds.values()))==24
for e in worlds.values():
    assert len(e["rows"])==12
    for ax,u,v,lang,want in e["rows"]:
        assert (ax,u,v,"en" if lang=="uk" else "uk",want) in e["rows"]
assert len(all_questions)==288 and set(stats.values())=={24}
print(json.dumps({"rows":len(all_questions),"worlds":len(worlds),"groups":len(stats),"rows_per_language_axis_label":24,"premise_layout_checks":checks,"unknown_with_other_axis_entailment":crosses,"unknown_rows":96,"max_prompt_bytes":maxbytes,"files":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.glob("pilot-*.jsonl"))}},indent=2))

