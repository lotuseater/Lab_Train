"""Separate template-aware interpretation of rendered witness sentences."""
from string import Formatter
import re
from build import INSTRUCTIONS,LABELS,QUERIES
def parse_witness(template,text,clauses):
    pattern=""
    for literal,key,fmt,conv in Formatter().parse(template):
        pattern+=re.escape(literal)
        if key:
            if fmt or conv or key not in ("a","b"):raise ValueError("slot")
            phrase=clauses[0 if key=="a" else 1]
            pattern+="(?P<"+key+">"+"|".join(re.escape(v) for v in phrase.values())+")"
    m=re.fullmatch(pattern,text)
    if not m:raise ValueError("unrecognized witness")
    return tuple(next(k for k,v in clauses[i].items() if v==m[key]) for i,key in enumerate(("a","b")))
def check(row,f):
    lines=row["prompt"].splitlines()
    if len(lines)!=6 or lines[0]!=f["context"] or lines[3]!=f["relay"] or lines[5]!=INSTRUCTIONS[row["language"]]:raise ValueError("frame")
    w=[parse_witness(t,l,f["clauses"]) for t,l in zip(f["witnesses"],lines[1:3])]
    signs=list(zip(*w))
    states=[]
    for x in signs:
        observed=set(x)-{"u"}
        states.append({frozenset(): "unknown",frozenset({"p"}):"supported",frozenset({"n"}):"refuted",
                       frozenset({"p","n"}):"conflicting"}[frozenset(observed)])
    q=f["questions"].index(lines[4]);keys=("1","2") if q==0 else (str(q),)
    m={k:states[int(k)-1] for k in keys};possible=[v for v in LABELS if v in m.values()]
    derived=(m,possible,len(m)==2,len(possible)>1,QUERIES[q],[list(x) for x in signs])
    if derived!=tuple(row[k] for k in ("scope_labels","possible_labels","scope_ambiguous","label_underdetermined","query","signs")):
        raise ValueError((row["id"],derived))
    return derived
