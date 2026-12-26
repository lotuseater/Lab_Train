"""Template-aware text parser + truth table oracle, without gold metadata."""
from itertools import product
import re
from build import load

STORIES,FORMS=load()
def inverse(prompt):
    lines=prompt.splitlines()
    assert len(lines)==8
    matches=[s for s in STORIES.values() if s["context"]==lines[0]]
    assert len(matches)==1
    s=matches[0]
    # Read role and scope from actual timestamped lines; don't use the generator's
    # masks, word positions or current/other/direct/target metadata.
    entries={}
    for line in lines[2:7]:
        times=re.findall(r"\b\d\d:\d\d\b",line)
        assert len(times)==1 and times[0] not in entries
        entries[times[0]]=line
    assert set(entries)=={"09:00","10:00","10:15","11:00","11:10"}
    def find_scope(line):
        marks=re.findall(r"«([^»]+)»|‘([^’]+)’",line)
        return tuple(a or b for a,b in marks)
    def finding(time, scope, source, phrases):
        line=entries[time]
        assert find_scope(line)==tuple(scope)
        assert any(n in line for n in source)
        match=re.findall(r"“([^”]+)”",line)
        assert len(match)==1
        q=[k for k,v in phrases.items() if v==match[0]]
        assert len(q)==1
        return q[0]
    x,y,z=s["labels"]
    old=finding("09:00",(x,y),(s["a"],s["ag"]),s["quant"])
    a=finding("11:00",(x,y),(s["a"],s["ag"]),s["quant"])
    b=finding("10:00",(y,z),(s["b"],),s["quant"])
    c=finding("10:15",(y,),(s["c"],),s["direct"])
    assert s["r"] in entries["11:10"] and not re.search(r"“.+?”",entries["11:10"])
    assert any(n in entries["11:10"] for n in (s["a"],s["ag"]))
    def count_ok(q,n):
        if q=="all":return n==2
        if q=="none":return n==0
        if q=="some":return n>=1
        if q=="notall":return n<2
        raise ValueError(q)
    matches=[i for i,name in enumerate(s["labels"]) if s["question"].format(item=name)==lines[-1]]
    assert len(matches)==1
    target=matches[0]
    valid=[]
    for v in product((False,True),repeat=3):
        if count_ok(a,v[0]+v[1]) and count_ok(b,v[1]+v[2]) and (
             c=="unknown" or (c=="yes" and v[1]) or (c=="no" and not v[1])):
            valid.append(v)
    if not valid:state="inconsistent"
    elif all(v[target] for v in valid):state="yes"
    elif all(not v[target] for v in valid):state="no"
    else:state="unknown"
    return state, sum(1<<(4*x+2*y+z) for x,y,z in valid), old,a,b,c,target
