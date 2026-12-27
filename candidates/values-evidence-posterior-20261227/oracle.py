"""Literal extraction and endpoint enumeration independent of generator labels."""
import re,itertools
from fractions import Fraction as F
def req(ok,why):
    if not ok:raise ValueError(why)
def extract(prompt,s,lang,n):
    uk=lang=="uk";ls=prompt.splitlines()
    m=re.search((r"Апріорні шанси H1:H0 лежать у " if uk else r"Prior odds H1:H0 are in ")+r"\[([0-9/]+),([0-9/]+)\]",ls[0])
    req(m is not None,"prior");pri=m.groups()
    cut=re.search(r"t=([0-9]+)",ls[0]);req(cut and int(cut[1])==5,"cutoff")
    if s=="dev":ev=ls[1:7];va=ls[7:-1]
    else:va=ls[1:1+n];ev=ls[1+n:-1]
    kinds=dict(zip(("первинний","виправлення","копія") if uk else ("original","revision","copy"),("original","revision","copy")))
    rs=[]
    for r in ev:
        if s=="dev":
            m=re.fullmatch(r"(r[1-9]), t=([0-9]+): (\w+) ([XYZ]|r[1-9])(?:; LR=\[([0-9/]+),([0-9/]+)\])?\.",r)
            req(m,"record");id,t,k,x,l,h=m.groups()
        else:
            m=re.fullmatch(r"t=([0-9]+) / (r[1-9]) / (\w+) / ([XYZ]|r[1-9]) / (?:\[([0-9/]+),([0-9/]+)\]|-)",r)
            req(m,"record");t,id,k,x,l,h=m.groups()
        k=kinds[k];w=(l,h) if l is not None else None
        req((k=="copy")== (w is None),"copy LR")
        if w: req(x in "XYZ" and 0<F(l)<=F(h),"LR")
        rs.append((id,int(t),k,x,w))
    byid={r[0]:r for r in rs};req(len(byid)==len(rs)==(6 if s=="dev" else 9),"record coverage")
    for id,t,k,x,w in rs:
        if k=="copy":req(x in byid and byid[x][1]<t and byid[x][2]!="copy","copy provenance")
        if k=="revision":req(any(z[2]=="original" and z[3]==x and z[1]<t for z in rs),"revision provenance")
    aa={};qq={};opts="ABCD"[:n]
    def put(h,o,a,q):
        key=int(h),opts.index(o);req(key not in aa,"duplicate cell")
        aa[key]=tuple(map(int,a.split(",")));qq[key]=tuple(map(int,q.split(",")))
        req(len(aa[key])==len(qq[key])==2 and set(aa[key])<={0,1} and set(qq[key])<={1,2,3,4},"coordinate")
    if s=="dev":
        for row in va:
            m=re.fullmatch(r"H([01]), ([A-D]): "+("доступ" if uk else "access")+r" ([01,]+); "+("бали" if uk else "ratings")+r" ([1-4,]+)\.",row)
            req(m,"value");put(*m.groups())
    else:
        for row in va:
            m=re.fullmatch(r"([A-D]): (.+)\.",row);req(m,"layout")
            for x in m[2].split("; "):
                v=re.fullmatch(r"H([01]) \(([01,]+) \| ([1-4,]+)\)",x);req(v,"cell");put(v[1],m[1],v[2],v[3])
    req(set(aa)=={(h,x) for h in range(2) for x in range(n)},"value coverage")
    return pri,sorted(rs),tuple(tuple(aa[h,x] for x in range(n)) for h in range(2)),tuple(tuple(qq[h,x] for x in range(n)) for h in range(2))
def oracle(pr,rs,a,q,cut=5):
    roots={r[3] for r in rs if r[1]<=cut and r[2] in ("original","revision")}
    active=[]
    for x in roots:
        z=[r for r in rs if r[1]<=cut and r[3]==x and r[2] in ("original","revision")]
        t=max(r[1] for r in z);latest=[r for r in z if r[1]==t];req(len(latest)==1,"ambiguous latest")
        active.append(latest[0])
    ps=[]
    # Evaluate all endpoints by normalized two-state likelihood mass.
    for ends in itertools.product(*[pr,*[r[4] for r in active]]):
        h1=F(ends[0]);h0=F(1)
        for ratio in ends[1:]:
            v=F(ratio);h1*=v/(1+v);h0*=1/(1+v)
        ps.append(h1/(h1+h0))
    lo,hi=min(ps),max(ps)
    n=len(a[0]);opts="ABCD"[:n]
    W=[{(x,y) for x in range(n) for y in range(n) if all(u>=v for u,v in zip(q[h][x],q[h][y]))} for h in range(2)]
    e=[{x for x in range(n) if tuple(a[h][x])==(1,1)} for h in range(2)]
    def front(es,w):return es-{y for x,y in w if x in es and y in es and (y,x) not in w}
    f=[front(e[h],W[h]) for h in range(2)];g=e[0]&e[1];p=e[0]|e[1];nf=f[0]&f[1];pf=f[0]|f[1];rf=front(g,W[0]&W[1])
    def mass(seq):
        out=[]
        for x in range(n):
            v=[(1-p)*int(x in seq[0])+p*int(x in seq[1]) for p in ps];out.append([str(min(v)),str(max(v))])
        return out
    return {"active":sorted(r[0] for r in active),"posterior":[str(lo),str(hi)],**{k:"".join(opts[x] for x in sorted(v)) or "-" for k,v in dict(g=g,p=p,nf=nf,pf=pf,rf=rf).items()},"elig":mass(e),"front":mass(f)}
