"""Bind actual rendered relations, independently enumerate feasible roster bits."""
from itertools import product
from build import LISTS,ROOTS,AUDIT_ROOTS,COUNTS,SIGNS,INSTRUCTIONS
def one(xs):
    xs=list(xs)
    if len(xs)!=1:raise ValueError("ambiguous rendered binding")
    return xs[0]
def check(r,f):
    l=r["language"];lines=r["prompt"].splitlines();L=f["lists"];P=f["persons"];A=f["authors"]
    if len(lines)!=13 or lines[0]!=f["context"] or lines[1]!=f"L — {L[0]}; R — {L[1]}." or lines[2]!="; ".join(f"{x} — {y}" for x,y in zip(ROOTS,A))+"." or lines[10]!=f["relay"] or lines[11]!=f["questions"][r["wording"]] or lines[12]!=INSTRUCTIONS[l]:raise ValueError("context")
    membership={}
    for line in lines[3:5]:
        name,code=one((name,code) for name,code in product(P,L) if f["member"].format(name=name,list=code)==line)
        if name in membership:raise ValueError("duplicate person")
        membership[name]=code
    bylist={}
    for line in lines[5:7]:
        author,code=one((author,code) for author,code in product(A[1:],L) if f["audit"].format(author=author,list=code)==line)
        if code in bylist or author in bylist.values():raise ValueError("duplicate audit binding")
        bylist[code]=author
    counts={}
    for line in lines[7:9]:
        author,n=one((author,n) for author,n in product(A[1:],COUNTS) if f["count"].format(author=author,count=n)==line)
        if author in counts:raise ValueError("duplicate tally")
        counts[author]=n
    if set(membership)!=set(P) or set(membership.values())!=set(L) or set(bylist)!=set(L) or set(counts)!=set(A[1:]) or len(set(counts.values()))!=2:raise ValueError("not bijections")
    a=one(s for s in SIGNS if f["direct"].format(v=f["clauses"][s])==lines[9])
    target=membership[P[0]];reviewer=bylist[target];n=counts[reviewer]
    # The named person's single entry is in the selected list; enumerate all
    # four-bit assignments in that list that are compatible with the tally.
    allowed={v[0] for v in product((0,1),repeat=4) if sum(v)==n}
    implied="positive" if allowed=={1} else "negative" if allowed=={0} else "undetermined"
    root=ROOTS[A.index(reviewer)]
    states={k:"u" for k in ROOTS};states["A"]=a;states[root]={"positive":"p","negative":"n","undetermined":"u"}[implied]
    pos=[k for k in ROOTS if states[k]=="p"];neg=[k for k in ROOTS if states[k]=="n"]
    label={(False,False):"unknown",(True,False):"supported",(False,True):"refuted",(True,True):"conflicting"}[bool(pos),bool(neg)]
    gold=(LISTS[L.index(target)],root,n,implied,label,pos,neg)
    got=tuple(r[k] for k in ("relevant_list","audit_root","relevant_count","aggregate_implication","label","for_roots","against_roots"))
    pair=sorted(counts.values());flips=[L.index(membership[P[0]]),L.index(next(code for code,author in bylist.items() if author==A[1])),pair.index(counts[A[1]])]
    if gold!=got or flips!=r["flips"] or a!=r["direct_sign"] or pair!=r["count_pair"]:raise ValueError("gold or binding mismatch")
    return True
