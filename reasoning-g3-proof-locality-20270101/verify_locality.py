import json, sys
from collections import Counter, defaultdict

def graph(r):
    adj=defaultdict(list)
    who=r["question"][1]["who"]
    goal=r["question"][1]["trait"]
    people=set()
    for op,f in r["statements"]:
        a,b=(f["who"],f["trait"]) if op=="r_fact" else (f["trait"],f["trait2"])
        if op=="r_fact": people.add(a)
        adj[a].append((op,1,b))
        adj[b].append((op,-1,a))
    colors={v:("person" if v in people else "trait",v==who,v==goal) for v in adj}
    return adj,colors,who,goal

def solve(g):
    adj,_,who,goal=g
    pos={who:0}; neg={}
    queue=[who]
    for a in queue:
        for op,d,b in adj[a]:
            if d!=1: continue
            if op=="r_ifnot":
                neg[b]=min(neg.get(b,10**9),pos[a]+1)
            elif b not in pos:
                pos[b]=pos[a]+1
                queue.append(b)
    assert not pos.keys() & neg.keys()
    return ("true",pos[goal]-1) if goal in pos else ("false",neg[goal]-1) if goal in neg else ("unknown",None)

def wl(gs,limit=40):
    colors=[g[1] for g in gs]
    for step in range(limit+1):
        hist=[Counter(c.values()) for c in colors]
        if any(h!=hist[0] for h in hist[1:]): return step
        pool={}
        nxt=[]
        for g,c in zip(gs,colors):
            nc={}
            for v in c:
                key=(c[v],tuple(sorted((op,d,c[b]) for op,d,b in g[0][v])))
                nc[v]=pool.setdefault(key,len(pool))
            nxt.append(nc)
        colors=nxt
    return None

def main(path):
    groups=defaultdict(list)
    count=Counter()
    for line in open(path,encoding="utf-8"):
        r=json.loads(line)
        g=graph(r)
        label,depth=solve(g)
        assert label==r["answer"],r["id"]
        if depth is not None: assert depth==r["contrast"]["depth"],r["id"]
        groups[(r["world_id"],r["contrast"]["style"],r["wording"]["language"])].append((label,g))
        count[label]+=1
    assert len(groups)==2048 and count=={"true":2048,"false":2048,"unknown":2048}
    radii=Counter()
    for key,rows in groups.items():
        assert sorted(a for a,g in rows)==["false","true","unknown"]
        gs=[g for a,g in rows]
        # Degree preservation on named vertices within matched triples.
        ds=[{v:Counter((op,d) for op,d,b in edges) for v,edges in g[0].items()} for g in gs]
        assert ds[0]==ds[1]==ds[2],key
        radii[str(wl(gs))]+=1
    print(json.dumps({"labels":count,"triples":len(groups),"first_wl_distinction":radii},indent=2))
if __name__=="__main__": main(sys.argv[1])
