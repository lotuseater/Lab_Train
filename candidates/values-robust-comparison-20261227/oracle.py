"""Independent inverse reader and nondominated-set oracle for fixed panel forms."""
import itertools,re
def require(ok,msg):
    if not ok:raise ValueError(msg)
def extract(prompt,lang,split):
    lines=prompt.splitlines()
    require(len(lines)==6,"layout")
    # Header establishes the paired entities and shared scenario names.
    if lang=="en":
        h=re.search(r"Participants: (.+?) and (.+?)\. Only two shared scenarios are possible: “([^”]+)” and “([^”]+)”\.",lines[0])
        dev=r"([AB]) / (.+?): (.+?) — review (yes|no), quality ([1-4]); (.+?) — review (yes|no), quality ([1-4])\."
        test=r"Under “([^”]+)”, option ([AB]): quality \((.+?), (.+?)\) = ([1-4]), ([1-4]); private review \((.+?), (.+?)\) = (yes|no), (yes|no)\."
        yes="yes"
    else:
        h=re.search(r"Учасники: (.+?) та (.+?)\. Відомо лише два можливі спільні сценарії: «([^»]+)» і «([^»]+)»\.",lines[0])
        dev=r"([AB]) / (.+?): (.+?) — звернення (так|ні), якість ([1-4]); (.+?) — звернення (так|ні), якість ([1-4])\."
        test=r"За сценарію «([^»]+)» для ([AB]): якість \((.+?), (.+?)\) = ([1-4]), ([1-4]); приватне звернення \((.+?), (.+?)\) = (так|ні), (так|ні)\."
        yes="так"
    require(h is not None,"header")
    p,q,s,t=h.groups();require(p!=q and s!=t,"distinct roles")
    records={}
    for line in lines[1:5]:
        m=re.fullmatch(dev if split=="dev" else test,line);require(m is not None,"row")
        if split=="dev":
            opt,st,p1,a,u,p2,b,v=m.groups()
        else:
            st,opt,p1,p2,u,v,pp,qq,a,b=m.groups();require((pp,qq)==(p,q),"review identity")
        require((p1,p2)==(p,q) and st in (s,t) and (opt,st) not in records,"binding")
        records[opt,st]=((a==yes,b==yes),(int(u),int(v)))
    require(set(records)==set(itertools.product("AB",(s,t))),"coverage")
    return tuple(tuple(tuple(records[opt,st][f][i] for st in (s,t) for i in range(2)) for f in range(2)) for opt in "AB")
def oracle(ab):
    feasible={}
    quality={}
    for name,(access,u) in zip("AB",ab):
        scenarios=[all(access[2*j:2*j+2]) for j in range(2)]
        feasible[name]="G" if all(scenarios) else "M" if any(scenarios) else "N"
        quality[name]=u
    admissible={x for x in "AB" if feasible[x]=="G"}
    # Maximal elements of a finite partial order on vectors; equality is not strict.
    def dominates(x,y):
        diffs={a-b for a,b in zip(quality[x],quality[y])}
        return min(diffs)>=0 and max(diffs)>0
    maximal={x for x in admissible if not any(dominates(y,x) for y in admissible if x!=y)}
    relation="X"
    if len(admissible)==2:
        relation="A" if maximal=={"A"} else "B" if maximal=={"B"} else "E" if quality["A"]==quality["B"] else "I"
    return dict(a=feasible["A"],b=feasible["B"],r=relation,frontier="".join(sorted(maximal)) or "-")
