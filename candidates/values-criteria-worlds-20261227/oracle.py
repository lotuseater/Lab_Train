"""Independent reader and set algebra oracle for the two fixed record forms."""
import itertools,re
def require(x,msg):
    if not x:raise ValueError(msg)
def extract(prompt,lang,split):
    ls=prompt.splitlines();require(len(ls)==16,"layout")
    if lang=="uk":
        header=r"Учасники: (.+?) та (.+?)\. Умови W1/W2;"
        hline=r"Спільні гіпотези: ([A-Z]{2}1)=\(W1,K1\); ([A-Z]{2}2)=\(W1,K2\); ([A-Z]{2}3)=\(W2,K1\); ([A-Z]{2}4)=\(W2,K2\)\."
        scope=r"Сумісні гіпотези: ([A-Z]{2}[1-4]), ([A-Z]{2}[1-4]); виключені: ([A-Z]{2}[1-4]), ([A-Z]{2}[1-4])\."
        da=r"Право ([AB]), W([12]): (.+?) (так|ні); (.+?) (так|ні)\."
        dq=r"Оцінка ([AB]), ([A-Z]{2}[1-4]): (.+?) ([1-4]); (.+?) ([1-4])\."
        ta=r"За W([12]) у варіанті ([AB]): приватне звернення \((.+?), (.+?)\) = (так|ні), (так|ні)\."
        tq=r"За ([A-Z]{2}[1-4]) у варіанті ([AB]): бал матеріалу \((.+?), (.+?)\) = ([1-4]), ([1-4])\."
        yes="так"
    else:
        header=r"Participants: (.+?) and (.+?)\. Conditions W1/W2;"
        hline=r"Joint hypotheses: ([A-Z]{2}1)=\(W1,K1\); ([A-Z]{2}2)=\(W1,K2\); ([A-Z]{2}3)=\(W2,K1\); ([A-Z]{2}4)=\(W2,K2\)\."
        scope=r"Compatible hypotheses: ([A-Z]{2}[1-4]), ([A-Z]{2}[1-4]); excluded: ([A-Z]{2}[1-4]), ([A-Z]{2}[1-4])\."
        da=r"Review ([AB]), W([12]): (.+?) (yes|no); (.+?) (yes|no)\."
        dq=r"Rating ([AB]), ([A-Z]{2}[1-4]): (.+?) ([1-4]); (.+?) ([1-4])\."
        ta=r"Under W([12]), option ([AB]): private review \((.+?), (.+?)\) = (yes|no), (yes|no)\."
        tq=r"Under ([A-Z]{2}[1-4]), option ([AB]): material rating \((.+?), (.+?)\) = ([1-4]), ([1-4])\."
        yes="yes"
    h=re.search(header,ls[0]);require(h is not None,"participants");p,q=h.groups();require(p!=q,"distinct")
    h=re.fullmatch(hline,ls[1]);require(h is not None,"joint map");codes=h.groups();require(len({c[:2] for c in codes})==1,"code prefix")
    sl=ls[2] if split=="dev" else ls[10]
    m=re.fullmatch(scope,sl);require(m is not None and set(m.groups())==set(codes),"exact scope")
    live=tuple(sorted(codes.index(c) for c in m.groups()[:2]))
    ar=ls[3:7] if split=="dev" else ls[11:15];qr=ls[7:15] if split=="dev" else ls[2:10]
    aa={};qq={}
    for line in ar:
        m=re.fullmatch(da if split=="dev" else ta,line);require(m is not None,"rights row")
        if split=="dev":o,w,p1,x,p2,y=m.groups()
        else:w,o,p1,p2,x,y=m.groups()
        require((p1,p2)==(p,q) and (o,w) not in aa,"rights binding")
        aa[o,w]=(int(x==yes),int(y==yes))
    for line in qr:
        m=re.fullmatch(dq if split=="dev" else tq,line);require(m is not None,"quality row")
        if split=="dev":o,c,p1,x,p2,y=m.groups()
        else:c,o,p1,p2,x,y=m.groups()
        require((p1,p2)==(p,q) and c in codes and (o,c) not in qq,"rating binding")
        qq[o,c]=(int(x),int(y))
    require(set(aa)==set(itertools.product("AB","12")) and set(qq)==set(itertools.product("AB",codes)),"coverage")
    a=tuple(tuple(aa[o,w] for w in "12") for o in "AB")
    v=tuple(tuple(qq[o,c] for c in codes) for o in "AB")
    return codes,a,v,live
def oracle(access,quality,live):
    require(bool(live) and set(live)<=set(range(4)) and len(live)==len(set(live)),"domain")
    # Compute membership of each option independently; no generator labels.
    def admitted(h,i):return tuple(access[i][h//2])==(1,1)
    def strict_over(i,j,witness):
        better=set();worse=set()
        for h in witness:
            for k in (0,1):
                x,y=quality[i][h][k],quality[j][h][k]
                if x>y:better.add((h,k))
                if x<y:worse.add((h,k))
        return bool(better) and not worse
    def indiv(h,i):return admitted(h,i) and not (admitted(h,1-i) and strict_over(1-i,i,[h]))
    gg=[all(admitted(h,i) for h in live) for i in (0,1)]
    def fmt(flags):return "".join(x for x,f in zip("AB",flags) if f) or "-"
    return {
      "g":fmt(gg),"p":fmt([any(admitted(h,i) for h in live) for i in (0,1)]),
      "nf":fmt([all(indiv(h,i) for h in live) for i in (0,1)]),
      "pf":fmt([any(indiv(h,i) for h in live) for i in (0,1)]),
      "rf":fmt([gg[i] and not (gg[1-i] and strict_over(1-i,i,live)) for i in (0,1)])}
