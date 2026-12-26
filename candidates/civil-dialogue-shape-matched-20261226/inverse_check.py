"""Template-level inverse checker, no generator gold function."""
from string import Formatter
import re

def parse(template,message,forms):
    pieces=[];keys=[]
    for literal,field,fmt,conv in Formatter().parse(template):
        pieces.append(re.escape(literal))
        if field is not None:
            if fmt or conv or field in keys:raise ValueError("invalid slot")
            keys.append(field);case=field.split("_")[-1] if "_" in field else "n"
            pieces.append(f"(?P<{field}>"+ "|".join(re.escape(n[case]) for n in forms)+")")
    m=re.fullmatch("".join(pieces),message)
    if not m:raise ValueError("no inverse match")
    out={}
    for field,value in m.groupdict().items():
        case=field.split("_")[-1] if "_" in field else "n"
        slot=field[0]
        indices=[i for i,n in enumerate(forms) if n[case]==value]
        if len(indices)!=1 or slot in out:raise ValueError("ambiguous binding")
        out[slot]=indices[0]
    if set(out)!=set("abcd") or set(out.values())!=set(range(4)):raise ValueError("not a bijection")
    return tuple(out[k] for k in "abcd")

def check(row,f):
    forms=[]
    for entry in f[1].split(";"):
        x=entry.split("~");forms.append(dict(zip("ngd",x if len(x)==3 else x*3)))
    lines=row["prompt"].splitlines()
    if len(lines)!=5 or lines[0]!=f[2] or lines[3]!=f[5]+": "+f[10]:raise ValueError("dialogue frame")
    # Recover source ownership from actual speaker labels, not presentation order.
    parsed={}
    order=[]
    for line in lines[1:3]:
        for root,idx in (("A",3),("B",4)):
            prefix=f[idx]+": "
            if line.startswith(prefix):
                if root in parsed:raise ValueError("duplicate owner")
                parsed[root]=parse(f[idx+5],line[len(prefix):],forms);order.append(root)
                break
        else:raise ValueError("unknown owner")
    if parsed["A"]!=parsed["B"]:raise ValueError("inconsistent participant binding")
    # The question is about the fixed target, recover the exact rendered form.
    target={k:forms[0][v] for k,v in (("a","n"),("a_g","g"),("a_d","d"))}
    question=f[11].format(**target)
    tail=(" Назвіть стан свідчень і числа незалежних джерел за та проти." if row["language"]=="uk" else " State the evidence status and independent source counts for and against.")
    if lines[4]!=question+tail:raise ValueError("question")
    signed={root:f[i].split()[parsed[root].index(0)] for root,i in (("A",6),("B",7))}
    supporting=[root for root in "AB" if signed[root]=="p"]
    opposing=[root for root in "AB" if signed[root]=="n"]
    label={(False,False):"unknown",(True,False):"supported",(False,True):"refuted",(True,True):"conflicting"}[bool(supporting),bool(opposing)]
    derived=(label,supporting,opposing,len(supporting),len(opposing),list(parsed["A"]),int(order[0]=="B"))
    expected=tuple(row[k] for k in ("label","support_roots","against_roots","support_count","against_count","binding","order"))
    if derived!=expected:raise ValueError((row["id"],derived,expected))
    return derived
