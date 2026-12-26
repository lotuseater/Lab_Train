"""Finite inverse of rendered templates, not a general language parser."""
from build import load,RULE
from collections import Counter
STORIES,FORMS=load()
CONTEXT={s["context"]:s for s in STORIES.values()}
def lookup_names(s,i):
    first,second=s["names"][i],s["names"][1-i]
    return {"x":first[0],"xg":first[1],"xd":first[2],"y":second[0],"yg":second[1],"yd":second[2]}
def inverse(prompt):
    lines=prompt.split("\n")
    if len(lines) not in (8,9) or lines[0] not in CONTEXT:raise ValueError("context or length")
    s=CONTEXT[lines[0]];l=s["language"];f=FORMS[s["form"],l]
    if lines[1]!=RULE[l]:raise ValueError("rule")
    # Parse each category by exact phrase matching against its finite grammar.
    # Construct individual line candidates, not whole prompts or answer labels.
    found={};content={}
    def candidates(k):
        if k in ("role","booking","query"):
            return [(i,f[k].format(**lookup_names(s,i))) for i in (0,1)]
        if k=="attr":
            return [(i,f[k].format(**lookup_names(s,0),v=s["attrs"][i],w=s["attrs"][1-i])) for i in (0,1)]
        src=s["sources"][0 if k=="a" else 1]
        at="09:00" if k=="a" else "10:00"
        return [(i,f["known"].format(src=src,at=at,**lookup_names(s,i))) for i in (0,1)]+[(2,f["open"].format(src=src,at=at))]
    for k in ("role","booking","attr","a","b"):
        matches=[(i,line) for i,line in candidates(k) if line in lines[2:-1]]
        if len(matches)!=1:raise ValueError("missing/ambiguous "+k)
        found[k],content[k]=matches[0]
    matches=[i for i,line in candidates("query") if line==lines[-1]]
    if len(matches)!=1:raise ValueError("query")
    found["target"]=matches[0]
    # Require exact report body of A, not just presence of source name.
    _,sep,body=content["a"].partition("»")
    if not sep:raise ValueError("source")
    expected=f["copy"].format(relay=s["sources"][2],src=s["sources"][0],content=body.lstrip(" .:"))
    remainder=Counter(lines[2:-1])-Counter(content.values())
    if remainder not in (Counter(),Counter([expected])):raise ValueError("malformed copy/unrecognized line")
    found["copy"]=bool(remainder)
    if found["copy"]:content["copy"]=expected
    if lines[2:-1]!=[content[k] for k in f["order"] if k in content]:raise ValueError("line order/duplicate")
    # Independently count positive/negative root findings from parsed roles.
    query=found["target"];support=oppose=0
    for src in ("a","b"):
        x=found[src]
        if x!=2:
            if x==query:support+=1
            else:oppose+=1
    lab=("conflict" if support and oppose else "support" if support else "refute" if oppose else "open")
    return dict(group_id=s["group"],language=l,split=s["split"],template=s["form"],**found,label=lab,
                duty=found["role"]==query,access=found["booking"]==query)
