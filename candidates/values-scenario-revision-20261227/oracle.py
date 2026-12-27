"""Independent finite-world reader and maximal element oracle."""
import itertools,re
def require(cond,msg):
    if not cond:raise ValueError(msg)
def extract(prompt,lang,split):
    ls=prompt.splitlines();require(len(ls)==14,"layout")
    if lang=="uk":
        header=r"Учасники — (.+?) та (.+?)\. Чотири коди умов: ([A-Z]{2}1), ([A-Z]{2}2), ([A-Z]{2}3), ([A-Z]{2}4)\."
        drow=r"([AB]) / ([A-Z]{2}[1-4]): (.+?) — звернення (так|ні), оцінка ([1-4]); (.+?) — звернення (так|ні), оцінка ([1-4])\."
        trow=r"Умова ([A-Z]{2}[1-4]), варіант ([AB]): оцінки \((.+?), (.+?)\) = ([1-4]), ([1-4]); звернення \((.+?), (.+?)\) = (так|ні), (так|ні)\."
        signed=r"(\d\d:\d\d), ([A-Z]{2}R), підписано: (.+)" if split=="dev" else r"Підпис реєстру ([A-Z]{2}R) о (\d\d:\d\d): (.+)"
        copy=r"11:00, копія повідомлення ([A-Z]{2}R) з 08:00, без нового підпису: (.+)" if split=="dev" else r"О 11:00 переказано запис реєстру ([A-Z]{2}R) від 08:00, власного підпису немає: (.+)"
        scope=r"Можливі: ([A-Z]{2}[1-4]), ([A-Z]{2}[1-4]); виключені: ([A-Z]{2}[1-4]), ([A-Z]{2}[1-4])\."
        wd="Попереднє обмеження відкликано без заміни.";yes="так"
    else:
        header=r"Participants are (.+?) and (.+?)\. Four condition codes: ([A-Z]{2}1), ([A-Z]{2}2), ([A-Z]{2}3), ([A-Z]{2}4)\."
        drow=r"([AB]) / ([A-Z]{2}[1-4]): (.+?) — review (yes|no), rating ([1-4]); (.+?) — review (yes|no), rating ([1-4])\."
        trow=r"Condition ([A-Z]{2}[1-4]), option ([AB]): ratings \((.+?), (.+?)\) = ([1-4]), ([1-4]); review \((.+?), (.+?)\) = (yes|no), (yes|no)\."
        signed=r"(\d\d:\d\d), ([A-Z]{2}R), signed: (.+)" if split=="dev" else r"Register ([A-Z]{2}R)'s signature at (\d\d:\d\d): (.+)"
        copy=r"11:00, copy of ([A-Z]{2}R)'s 08:00 message, unsigned: (.+)" if split=="dev" else r"At 11:00 the 08:00 entry from register ([A-Z]{2}R) was relayed, unsigned: (.+)"
        scope=r"Possible: ([A-Z]{2}[1-4]), ([A-Z]{2}[1-4]); excluded: ([A-Z]{2}[1-4]), ([A-Z]{2}[1-4])\."
        wd="The earlier restriction is withdrawn without replacement.";yes="yes"
    h=re.search(header,ls[0]);require(h is not None,"header")
    p,q,*codes=h.groups();require(p!=q and len(set(codes))==4 and len({c[:2] for c in codes})==1,"identity")
    record={}
    for line in ls[1:9]:
        m=re.fullmatch(drow if split=="dev" else trow,line);require(m is not None,"row")
        if split=="dev":o,c,p1,a,u,p2,b,v=m.groups()
        else:
            c,o,p1,p2,u,v,pp,qq,a,b=m.groups();require((pp,qq)==(p,q),"review binding")
        require((p1,p2)==(p,q) and c in codes and (o,c) not in record,"binding")
        record[o,c]=((int(a==yes),int(b==yes)),(int(u),int(v)))
    require(set(record)==set(itertools.product("AB",codes)),"coverage")
    events={};relays=[]
    for line in ls[9:13]:
        m=re.fullmatch(signed,line)
        if m:
            a,b,body=m.groups();ts,src=(a,b) if split=="dev" else (b,a)
            require(src==codes[0][:2]+"R" and ts not in events,"source or revision")
            events[ts]=body
        else:
            m=re.fullmatch(copy,line);require(m is not None and m.group(1)==codes[0][:2]+"R","relay grammar")
            relays.append(m.group(2))
    require(set(events)=={"08:00","09:00","10:00"} and relays==[events["08:00"]],"version coverage")
    def possible(body):
        if body==wd:return tuple(range(4))
        m=re.fullmatch(scope,body);require(m is not None and set(m.groups())==set(codes),"scope")
        return tuple(sorted(codes.index(c) for c in m.groups()[:2]))
    for b in events.values():possible(b)
    live=possible(events[max(events)])
    ab=tuple(tuple(record[o,c] for c in codes) for o in "AB")
    return tuple(codes),ab,live,possible(events["08:00"]),possible(events["09:00"])
def oracle(ab,live):
    if not live or len(set(live))!=len(live) or not set(live)<=set(range(4)):raise ValueError("domain")
    eligible={};data={}
    for opt,d in zip("AB",ab):
        passset={i for i in live if all(d[i][0])}
        eligible[opt]="G" if passset==set(live) else "M" if passset else "N"
        data[opt]={(i,j):d[i][1][j] for i in live for j in (0,1)}
    good={o for o in "AB" if eligible[o]=="G"}
    def greater(x,y):
        diffs=[data[x][k]-data[y][k] for k in data[x]]
        return min(diffs)>=0 and max(diffs)>0
    maximal={x for x in good if not any(greater(y,x) for y in good if y!=x)}
    r="X"
    if good=={"A","B"}:r="A" if maximal=={"A"} else "B" if maximal=={"B"} else "E" if data["A"]==data["B"] else "I"
    return dict(a=eligible["A"],b=eligible["B"],r=r,frontier="".join(sorted(maximal)) or "-")
