"""Independent literal reader and relation-intersection oracle."""
import itertools,re
OPTIONS="ABC"
def require(c,msg):
    if not c:raise ValueError(msg)
def extract(prompt,lang,split):
    ls=prompt.splitlines();require(len(ls)==22,"layout")
    if lang=="uk":
        header=r"Учасники: (.+?) та (.+?)\. Умови W1/W2;"
        hline=r"Спільні гіпотези: ([A-Z]{2}1)=\(W1,K1\); ([A-Z]{2}2)=\(W1,K2\); ([A-Z]{2}3)=\(W2,K1\); ([A-Z]{2}4)=\(W2,K2\)\."
        scope=r"Сумісні: ([A-Z]{2}[1-4]), ([A-Z]{2}[1-4]); виключені: ([A-Z]{2}[1-4]), ([A-Z]{2}[1-4])\."
        da=r"Звернення ([ABC]), W([12]): (.+?) (так|ні); (.+?) (так|ні)\."
        dq=r"Бал ([ABC]), ([A-Z]{2}[1-4]): (.+?) ([1-4]); (.+?) ([1-4])\."
        ta=r"У W([12]) для ([ABC]): доступність звернення \((.+?), (.+?)\) = (так|ні), (так|ні)\."
        tq=r"У ([A-Z]{2}[1-4]) для ([ABC]): бал матеріалу \((.+?), (.+?)\) = ([1-4]), ([1-4])\."
        yes="так"
    else:
        header=r"Participants: (.+?) and (.+?)\. Conditions W1/W2;"
        hline=r"Joint hypotheses: ([A-Z]{2}1)=\(W1,K1\); ([A-Z]{2}2)=\(W1,K2\); ([A-Z]{2}3)=\(W2,K1\); ([A-Z]{2}4)=\(W2,K2\)\."
        scope=r"Compatible: ([A-Z]{2}[1-4]), ([A-Z]{2}[1-4]); excluded: ([A-Z]{2}[1-4]), ([A-Z]{2}[1-4])\."
        da=r"Review ([ABC]), W([12]): (.+?) (yes|no); (.+?) (yes|no)\."
        dq=r"Score ([ABC]), ([A-Z]{2}[1-4]): (.+?) ([1-4]); (.+?) ([1-4])\."
        ta=r"In W([12]) for ([ABC]): review access \((.+?), (.+?)\) = (yes|no), (yes|no)\."
        tq=r"In ([A-Z]{2}[1-4]) for ([ABC]): material rating \((.+?), (.+?)\) = ([1-4]), ([1-4])\."
        yes="yes"
    m=re.search(header,ls[0]);require(m is not None,"header")
    p,q=m.groups();require(p!=q,"person identities")
    m=re.fullmatch(hline,ls[1]);require(m is not None,"hypothesis mapping");codes=m.groups()
    require(len({c[:2] for c in codes})==1,"codes")
    si=2 if split=="dev" else 14
    m=re.fullmatch(scope,ls[si]);require(m is not None and set(m.groups())==set(codes),"scope")
    live=tuple(sorted(codes.index(c) for c in m.groups()[:2]))
    ar=ls[3:9] if split=="dev" else ls[15:21];qr=ls[9:21] if split=="dev" else ls[2:14]
    aa={};qq={}
    for line in ar:
        m=re.fullmatch(da if split=="dev" else ta,line);require(m is not None,"access record")
        if split=="dev":o,w,p1,x,p2,y=m.groups()
        else:w,o,p1,p2,x,y=m.groups()
        require((p1,p2)==(p,q) and (o,w) not in aa,"access binding")
        aa[o,w]=(int(x==yes),int(y==yes))
    for line in qr:
        m=re.fullmatch(dq if split=="dev" else tq,line);require(m is not None,"rating record")
        if split=="dev":o,c,p1,x,p2,y=m.groups()
        else:c,o,p1,p2,x,y=m.groups()
        require((p1,p2)==(p,q) and c in codes and (o,c) not in qq,"rating binding")
        qq[o,c]=(int(x),int(y))
    require(set(aa)==set(itertools.product(OPTIONS,"12")) and set(qq)==set(itertools.product(OPTIONS,codes)),"coverage")
    return codes,tuple(tuple(aa[o,w] for w in "12") for o in OPTIONS),tuple(tuple(qq[o,c] for c in codes) for o in OPTIONS),live
def oracle(access,quality,live,opts=OPTIONS):
    require(bool(live) and len(live)==len(set(live)) and set(live)<=set(range(4)),"invalid live")
    live=sorted(live);n=len(opts)
    require(len(access)==len(quality)==n,"size")
    # Local weak order of every pair (including equal/self). Global strict order
    # is strict part of the intersection of weak orders, not an intersection
    # of local strict orders.
    weak={h:{(i,j) for i in range(n) for j in range(n) if not any(x<y for x,y in zip(quality[i][h],quality[j][h]))} for h in live}
    def strict(w):return {(i,j) for i,j in w if (j,i) not in w}
    admitted={h:{i for i in range(n) if tuple(access[i][h//2])==(1,1)} for h in live}
    g={i for i in range(n) if all(i in admitted[h] for h in live)}
    p={i for i in range(n) if any(i in admitted[h] for h in live)}
    def maximal(e,r):return e-{j for i,j in r if i in e and j in e}
    fronts=[maximal(admitted[h],strict(weak[h])) for h in live]
    nf={i for i in range(n) if all(i in f for f in fronts)}
    pf={i for i in range(n) if any(i in f for f in fronts)}
    w=set.intersection(*(weak[h] for h in live))
    dom={(i,j) for i,j in strict(w) if i in g and j in g}
    rf=maximal(g,dom)
    def enc(s):return "".join(opts[i] for i in sorted(s)) or "-"
    return {**{k:enc(v) for k,v in dict(g=g,p=p,nf=nf,pf=pf,rf=rf,cross=rf-pf,localonly=pf-rf).items()},"fronts":[enc(f) for f in fronts],"dom":sorted(opts[i]+">"+opts[j] for i,j in dom)}
