"""Extract actual displayed codes and authenticated constraints; independent enumeration."""
import re,itertools
from score import pairs_intersection, sufficient

def read_world(row):
    lines=row["prompt"].splitlines()
    if len(lines)!=7: raise ValueError("prompt lines")
    codes=lambda line:re.findall(r"\b[A-Z][0-9]{2}\b",line)
    first,second,fixed=map(codes,lines[2:5])
    if len(first)!=2 or len(second)!=2 or len(fixed)!=1: raise ValueError("constraint shape")
    source=lines[5];bind={}
    # Authentication is determined from the source sentence, never metadata.
    if source.startswith(("Архіваріус за оригіналом","The archivist checked the original")):
        for part in re.split(r";",source):
            if "першої" in part or "first" in part: k=0
            elif "другої" in part or "second" in part:k=1
            else:raise ValueError("missing role")
            vals=codes(part)
            if len(vals)!=1:raise ValueError("missing code")
            bind[k]=vals[0]
    elif source.startswith(("Звірення з оригіналом","Checking the original")):
        vals=codes(source)
        if len(vals)==2:bind={1:vals[0],0:vals[1]}
        elif "позиції 1" in source or "position 1" in source:bind={0:vals[0]}
        elif "позиції 2" in source or "position 2" in source:bind={1:vals[0]}
        else:raise ValueError("missing role")
    elif not source.startswith(("Нових підтверджених","Відвідувач припускає","No further verified","A visitor guesses",
                               "Інші відомості","Хтось із читачів","Nothing else has been checked","A reader suggests")):
        raise ValueError("unknown reporting template")
    # Enumerate from the union, then constrain each component; distinctness explicit.
    possibilities=[]
    for p in itertools.permutations(sorted(set(first+second)),2):
        if p[0] in first and p[1] in second and all(p[k]==v for k,v in bind.items()):possibilities.append(p)
    if not possibilities:raise ValueError("no possible assignments")
    return possibilities, fixed[0]

def inverse(row):
    p,f=read_world(row)
    task=row["task"]
    # Gold check from independently decoded text; order independent.
    if task=="alternatives":return [list(x) for x in p]
    if task=="certain":
        inter=pairs_intersection(p)
        return {"first":inter.get(0),"second":inter.get(1),"fixed":f}
    if task=="clarify":return list(sufficient(p))
    raise ValueError(task)
