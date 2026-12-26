"""Independent possible-worlds oracle over meanings of the rendered templates.
Not a general NLP parser or independent linguistic review.
"""
from itertools import product

def check(row,fields):
    # Meaning is read from rendered statements, not row's latent axes.
    f=fields;l=row["language"];lines=row["prompt"].splitlines()
    if len(lines)!=6 or lines[0]!=f[0] or lines[-1]!=f[11] or lines[-2]!=f[16]:raise ValueError("structure")
    rule_matches=[]
    for k,(ante,cons) in enumerate(((f[3],f[5]),(f[5],f[3]))):
        for j,t in enumerate(f[9:11]):
            v=t.format(a=ante,b=cons)
            if lines[1]==v[:1].upper()+v[1:]:rule_matches.append((k,j))
    if len(rule_matches)!=1:raise ValueError("rule")
    direction,syntax=rule_matches[0]
    observations={};styles=[];order=[]
    for line in lines[2:4]:
        candidates=[]
        for root in (0,1):
            for sign in ("p","n","u"):
                for style in (0,1):
                    phrase=(f[14+style]+f[7+root] if sign=="u" else f[12+style]+f[3+2*root+(sign=="n")]+".")
                    if line==f[1+root]+": "+phrase:candidates.append((root,sign,style))
        if len(candidates)!=1:raise ValueError("observation")
        root,sign,style=candidates[0]
        if root in observations:raise ValueError("duplicate root")
        observations[root]=sign;styles.append(style);order.append(root)
    if styles[0]!=styles[1]:raise ValueError("style")
    supporting=[];refuting=[]
    for root,obs in sorted(observations.items()):
        if obs=="u":continue
        # All Boolean models satisfying this single root's observation and rule.
        values=[]
        for p,q in product((False,True),repeat=2):
            premise,conclusion=(p,q) if direction==0 else (q,p)
            if premise and not conclusion:continue
            if (p,q)[root]!=(obs=="p"):continue
            values.append(q)
        if not values:raise ValueError("inconsistent single root")
        if all(values):supporting.append("AB"[root])
        elif not any(values):refuting.append("AB"[root])
    table={(False,False):"unknown",(True,False):"supported",(False,True):"refuted",(True,True):"conflicting"}
    label=table[bool(supporting),bool(refuting)]
    got=(label,supporting,refuting,len(supporting),len(refuting),direction,syntax,styles[0],order[0],observations[0],observations[1])
    expected=tuple(row[k] for k in ("label","support_roots","against_roots","support_count","against_count","direction","syntax","style","order","first_sign","second_sign"))
    if got!=expected:raise ValueError((row["id"],got,expected))
    return got
