"""Independent visible finite grammar and truth-table evaluator."""
import re,string
from build import load,RULE,PEOPLE,SCOPES
ST,FORMS=load();CONTEXT={x["context"]:(g,l) for (g,l),x in ST.items()}
def extract(pattern,line,patterns):
    rx=""
    for lit,k,_,_ in string.Formatter().parse(pattern):
        rx+=re.escape(lit)
        if k is not None:rx+=f"(?P<{k}>{patterns[k]})"
    m=re.fullmatch(rx,line)
    if not m:raise ValueError("grammar")
    return m.groupdict()
def inverse(prompt):
    ctx,rule,mapping,ra,rb,cx,cy,px,py,proposal,query=prompt.splitlines()
    g,l=CONTEXT[ctx];s=ST[g,l];f=FORMS[s["form"],l]
    if rule!=RULE[l] or query!=f["question"] or mapping!=f["mapping"].format(x=s["names"][0],y=s["names"][1],p=s["scopes"][0],q=s["scopes"][1]):raise ValueError("fixed lines")
    positives=[set(),set()];negatives=[set(),set()];reps=[]
    for i,(line,at,src) in enumerate(zip((ra,rb),("09:00","10:00"),s["sources"])):
        z=extract(f["report"],line,{"time":r"\d\d:\d\d","source":r"[^»]+","finding":".+"})
        if (z["time"],z["source"])!=(at,src):raise ValueError("source")
        k=[f["report_x"],f["report_y"],f["report_none"]].index(z["finding"]);reps.append(k)
        if k!=2:positives[k].add(i);negatives[1-k].add(i)
    evidence=[{(False,False):"U",(True,False):"S",(False,True):"R",(True,True):"C"}[bool(p),bool(n)] for p,n in zip(positives,negatives)]
    scope=[];choices=[];table={t:{s0:"U" for s0 in SCOPES} for t in PEOPLE}
    for who,line in zip(PEOPLE,(cx,cy)):
        m=extract(f["choice"],line,{"who":r"[XY]","scope":r"[PQ]","choice":".+"})
        if m["who"]!=who:raise ValueError("person")
        z={f["yes"]:"Y",f["no"]:"N",f["unknown"]:"U"}[m["choice"]];scope.append(SCOPES.index(m["scope"]));choices.append(z);table[who][m["scope"]]=z
    consent=[table[t][s0] for s0 in SCOPES for t in PEOPLE]
    # Three-valued conjunction using allowed sets of potential answers.
    j=[]
    for s0 in SCOPES:
        poss={a and b for a in ({True} if table["X"][s0]=="Y" else {False} if table["X"][s0]=="N" else {False,True}) for b in ({True} if table["Y"][s0]=="Y" else {False} if table["Y"][s0]=="N" else {False,True})}
        j.append("Y" if poss=={True} else "N" if poss=={False} else "U")
    prefs={}
    for who,line in zip(PEOPLE,(px,py)):
        m=extract(f["pref"],line,{"who":r"[XY]","pref":".+"})
        if m["who"]!=who or m["pref"] not in (f["option0"],f["option1"]):raise ValueError("preference")
        prefs[who]=m["pref"]
    if prefs["X"]==prefs["Y"]:raise ValueError("swap")
    m=extract(f["proposal"],proposal,{"p0":re.escape(f["option0"]),"p1":re.escape(f["option1"]),"a":".+?","b":".+"})
    q={f["allowed"]:"Y",f["denied"]:"N"}
    policy=[q[m["a"]],q[m["b"]]]
    access={f["option0"]:policy[0],f["option1"]:policy[1]};review=[access[prefs[t]] for t in PEOPLE];fair="Y" if all(z=="Y" for z in review) else "N"
    return dict(group_id=g,language=l,split=s["split"],template=s["form"],a=reps[0],b=reps[1],scopes=scope,choices=choices,swap=int(prefs["X"]==f["option1"]),policy=policy,answer=" ".join((*evidence,*consent,*j,*review,fair)))
