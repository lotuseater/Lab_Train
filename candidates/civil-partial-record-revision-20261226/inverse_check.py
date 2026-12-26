"""Independent enumerated template recognizer; does not use revised or render."""
from itertools import product
from build import FIELDS,MODES,SIGNS,INSTRUCTIONS
def one(options):
    options=list(options)
    if len(options)!=1:raise ValueError("not uniquely decoded")
    return options[0]
def decode_report(line,template,clauses):
    return one(s for s in product(SIGNS,repeat=2) if template.format(x=clauses[0][s[0]],y=clauses[1][s[1]])==line)
def decode_update(line,f):
    return one((i,m,s) for i,m,s in product(range(2),MODES,SIGNS)
               if f["updates"][MODES.index(m)].format(target=f["fields"][i],finding=f["clauses"][i][s])==line)
def check(r,f):
    lines=r["prompt"].splitlines()
    if len(lines)!=8 or lines[0]!=f["context"] or lines[1]!=f"X — {f['fields'][0]}; Y — {f['fields'][1]}." or lines[6]!=f["questions"][r["wording"]] or lines[7]!=INSTRUCTIONS[r["language"]]:raise ValueError("context")
    a,b,copy=[decode_report(lines[i],t,f["clauses"]) for i,t in zip((2,3,5),f["reports"])]
    if a!=copy or list(a)!=r["a"] or list(b)!=r["b"]:raise ValueError("report mismatch")
    i,mode,sign=decode_update(lines[4],f)
    if (sign,a[i]) not in (("p","n"),("n","p")) or (mode,FIELDS[i])!=(r["mode"],r["target"]):raise ValueError("scope mismatch")
    # Ledger keyed by field, root. Replay whole-record removal as two deletions.
    ledger={(j,root):s for root,ss in (("A",a),("B",b)) for j,s in enumerate(ss) if s!="u"}
    if mode=="replace":
        for j in range(2):ledger.pop((j,"A"),None)
    ledger.pop((i,"A"),None)
    if sign!="u":ledger[i,"A"]=sign
    for j,k in enumerate(FIELDS):
        pos=sorted(root for (field,root),s in ledger.items() if field==j and s=="p")
        neg=sorted(root for (field,root),s in ledger.items() if field==j and s=="n")
        label={ (False,False):"unknown",(True,False):"supported",(False,True):"refuted",(True,True):"conflicting"}[bool(pos),bool(neg)]
        if r[k]!=dict(label=label,for_roots=pos,against_roots=neg):raise ValueError("gold mismatch")
    return True
