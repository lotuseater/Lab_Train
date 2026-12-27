"""Read only serialized table; calculate a distinct relation/mass oracle."""
import re,math
def require(v,why):
    if not v:raise ValueError(why)
def extract(prompt,split,lang,n,m):
    ls=prompt.splitlines();opts="ABCDE"[:n];uk=lang=="uk"
    wi=1 if split=="dev" else len(ls)-2
    p="Ваги гіпотез: " if uk else "Hypothesis weights: "
    require(ls[wi].startswith(p),"weight header");line=ls[wi][len(p):]
    if line==("невідомі, усі додатні." if uk else "unknown, all positive."):w=None
    else:
        parts=line.removesuffix(".").split("; ");pairs=[re.fullmatch(r"H([1-5])=([1-9][0-9]*)",x) for x in parts]
        require(len(pairs)==m and all(pairs),"weights")
        kv={int(z[1]):int(z[2]) for z in pairs};require(set(kv)==set(range(1,m+1)),"weight scope")
        w=tuple(kv[i+1] for i in range(m))
    arr={};score={}
    def put(h,o,b,q):
        key=(int(h)-1,opts.index(o));require(key not in arr,"duplicate")
        aa=tuple(map(int,b.split(",")));qq=tuple(map(int,q.split(",")))
        require(len(aa)==len(qq)==3 and set(aa)<={0,1} and set(qq)<={1,2,3,4},"coordinates")
        arr[key]=aa;score[key]=qq
    if split=="dev":
        pat=r"H([1-5]) / ([A-E]): "+("доступ " if uk else "access ")+r"([01,]+); "+("бали " if uk else "ratings ")+r"([1-4,]+)\."
        for row in ls[2:-1]:
            z=re.fullmatch(pat,row);require(z is not None,"row");put(*z.groups())
    else:
        for row in ls[1:wi]:
            z=re.fullmatch(("Макет" if uk else "Layout")+r" ([A-E]) — (.+)\.",row);require(z is not None,"layout")
            for part in z[2].split("; "):
                v=re.fullmatch(r"H([1-5]) \(([01,]+) \| ([1-4,]+)\)",part);require(v is not None,"cell")
                put(v[1],z[1],v[2],v[3])
    require(set(arr)=={(h,x) for h in range(m) for x in range(n)},"table coverage")
    return tuple(tuple(arr[h,x] for x in range(n)) for h in range(m)),tuple(tuple(score[h,x] for x in range(n)) for h in range(m)),w
def oracle(a,q,w):
    m,n=len(a),len(a[0]);opts="ABCDE"[:n]
    admitted=[{x for x in range(n) if tuple(a[h][x])==(1,1,1)} for h in range(m)]
    rel=[{(x,y) for x in range(n) for y in range(n) if all(u>=v for u,v in zip(q[h][x],q[h][y]))} for h in range(m)]
    def maxima(e,weak):
        removed={y for x,y in weak if x in e and y in e and (y,x) not in weak}
        return e-removed
    front=[maxima(admitted[h],rel[h]) for h in range(m)]
    g={x for x in range(n) if all(x in e for e in admitted)}
    p={x for x in range(n) if any(x in e for e in admitted)}
    nf={x for x in range(n) if all(x in f for f in front)}
    pf={x for x in range(n) if any(x in f for f in front)}
    rf=maxima(g,set.intersection(*rel))
    def mass(seq):
        out=[]
        for x in range(n):
            hs=[h for h in range(m) if x in seq[h]]
            if w is None:out.append(["1" if len(hs)==m else "0","1" if hs else "0"])
            else:
                c=sum(w[h] for h in hs);d=sum(w);k=math.gcd(c,d);v=str(c//k) if d==k else f"{c//k}/{d//k}";out.append([v,v])
        return out
    return {**{f:"".join(opts[x] for x in sorted(v)) or "-" for f,v in dict(g=g,p=p,nf=nf,pf=pf,rf=rf).items()},"elig":mass(admitted),"front":mass(front)}
