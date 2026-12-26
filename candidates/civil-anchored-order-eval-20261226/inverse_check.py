"""Text-grounded DFS independent of permutation enumerator; known templates only."""
import re
CODE=r"[A-Z][0-9]{2}"
def decode(r):
    lines=r["prompt"].splitlines()
    if len(lines)!=6:raise ValueError("prompt line count")
    ns=re.findall(CODE,lines[2])
    if len(ns) not in (4,5) or len(set(ns))!=len(ns):raise ValueError("code list")
    n=set(ns)
    pairs=set(re.findall(r"\(("+CODE+"), ("+CODE+r")\)",lines[3]))
    if not pairs or any(x==y or x not in n or y not in n for x,y in pairs):raise ValueError("pair list")
    a=tuple(re.findall(CODE,lines[4]))
    if len(a)!=2 or any(x not in n for x in a):raise ValueError("anchor")
    # English held template mentions following record before preceding one.
    if lines[4].startswith("A separate authentic entry clarifies that"):a=a[::-1]
    elif not lines[4].startswith(("An independent primary log confirms","За незалежним первинним журналом","Окремий справжній запис")):raise ValueError("anchor wording")
    if a[0]==a[1]:raise ValueError("anchor repeated")
    out=[]
    def dfs(path,remaining):
        if not remaining:
            if any(path[i:i+2]==a for i in range(len(path)-1)):out.append(path)
            return
        for x in sorted(remaining):
            if not path or (path[-1],x) in pairs:dfs(path+(x,),remaining-{x})
    dfs((),n)
    q=None
    if r["task"].startswith("query"):
        q=tuple(re.findall(CODE,lines[5]))
        if len(q)!=2 or any(x not in n for x in q):raise ValueError("query")
        if lines[5].startswith("Assess the statement"):q=q[::-1]
        elif not lines[5].startswith(("Was record","Чи був запис","Оцініть твердження")):raise ValueError("query wording")
    return a,tuple(sorted(out)),q
def inverse(r):
    a,ps,q=decode(r)
    if not ps:raise ValueError("unexpected no anchored paths")
    if r["task"]=="anchor":return list(a)
    if r["task"]=="alternatives":return [list(p) for p in ps]
    # Independent adjacency counting per candidate pair.
    counts={}
    for p in ps:
        for i in range(len(p)-1):
            x=p[i:i+2];counts[x]=counts.get(x,0)+1
    if r["task"]=="certain":return [list(x) for x,k in sorted(counts.items()) if k==len(ps)]
    k=counts.get(q,0)
    return "certain" if k==len(ps) else "excluded" if k==0 else "possible"
