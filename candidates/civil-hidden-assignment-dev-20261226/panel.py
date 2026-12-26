"""Derived dev-only visibility diagnostic; no stored duplicate model prompts."""
from pathlib import Path
from itertools import product
from collections import defaultdict,Counter
import hashlib,gzip,json,sys,re
ROOT=Path(__file__).resolve().parent
SRC=ROOT.parent/"civil-crossed-cards-20261226"
REPO=ROOT.parent.parent
EXPECTED={"build.py","inverse.py","stories.psv","forms.psv",*(f"dev.{g}.{l}.jsonl.gz" for g in ("x05","x06") for l in ("en","uk"))}
U="U";NA="?";HIDDEN="H";STATUS="X"
RULE={
"en":"The two cards are separate exercises; no value on one constrains the other. The requested card may have partial information. A confirmed unassigned variable is known to be undefined. A confirmed assigned integer whose value is concealed may be any integer. When assignment status is not shown, the variable may be unassigned or may hold any integer. There are no other constraints between the variables. If either operand is unassigned the arithmetic result is undefined, even for multiplication by zero. For the requested expression give three tokens: first operand, second operand, result. Give an integer if fixed by the visible premises, ? if certainly undefined, U if the premises do not determine a unique value or definite undefinedness. Do not guess concealed values or copy the other card.",
"uk":"Дві картки містять окремі вправи; значення на одній не обмежують значень на іншій. На потрібній картці відомості можуть бути неповними. Змінна, про яку відомо, що її значення не задано, є невизначеною. Якщо відомо, що змінній присвоєно ціле число, але саме число приховано, воно може бути будь-яким цілим. Якщо не показано, чи задано значення, змінна може бути невизначеною або мати будь-яке ціле значення. Інших обмежень між змінними немає. Якщо хоча б один операнд не задано, результат дії невизначений, навіть при множенні на нуль. Для потрібного виразу подайте три позначення: перший операнд, другий операнд, результат. Пишіть ціле число, якщо воно однозначно випливає з видимих умов, ? якщо величина точно невизначена, U якщо умови не визначають єдиного значення або певної невизначеності. Не вгадуйте прихованих значень і не переносьте їх з іншої картки."}
WORDS={
"en":{NA:"confirmed unassigned",HIDDEN:"confirmed assigned an integer; value concealed",STATUS:"assignment status and value not shown"},
"uk":{NA:"підтверджено, що значення не задано",HIDDEN:"підтверджено, що присвоєно ціле число; саме число приховано",STATUS:"не показано, чи задано значення, і не наведено самого значення"}}
def verify():
    seen=set()
    for line in (ROOT/"SOURCES.tsv").read_text().splitlines()[1:]:
        rel,sha=line.split("\t");p=REPO/rel
        if p.parent!=SRC or p.name not in EXPECTED or p.name in seen:raise ValueError("unexpected pin")
        seen.add(p.name);b=p.read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=sha:raise ValueError("pin mismatch "+rel)
    if seen!=EXPECTED:raise ValueError("missing pins")
def source():
    verify();sys.path.insert(0,str(SRC))
    from inverse import inverse
    from build import load
    stories,forms=load();rs=[]
    for name in sorted(EXPECTED):
        if not name.endswith(".gz"):continue
        with gzip.open(SRC/name,"rt",encoding="utf-8") as f:
            for l in f:
                r=json.loads(l);z,_=inverse(r["prompt"])
                if r["split"]!="dev" or any(r[k]!=v for k,v in z.items()):raise ValueError("source inverse")
                rs.append(r)
    if len(rs)!=6912 or len({r["id"] for r in rs})!=6912:raise ValueError("coverage")
    return rs,stories,forms
def options(v):return (STATUS,NA) if v is None else (STATUS,HIDDEN,v)
def atom(v):return str(v)
def field(v):return U if v in (STATUS,HIDDEN) else v
def concrete(op,a,b):
    if NA in (a,b):return NA
    if op=="+":return a+b
    if op=="-":return a-b
    if op=="*":return a*b
    raise ValueError("op")
def exact(op,a,b):
    if a==NA or b==NA:r=NA
    elif isinstance(a,int) and isinstance(b,int):r=concrete(op,a,b)
    elif op=="*" and ((a==0 and b==HIDDEN) or (b==0 and a==HIDDEN)):r=0
    else:r=U
    return field(a),field(b),r
def witnesses(op,a,b):
    # Independent small completion enumeration, include unassigned where allowed.
    # For independent integer operands, {-2,-1,0,1,2} witnesses nonconstancy of
    # every nonconstant affine/bilinear expression; proof in README.
    def domain(v):
        if v==STATUS:return (NA,-2,-1,0,1,2)
        if v==HIDDEN:return (-2,-1,0,1,2)
        return (v,)
    worlds=[(x,y,concrete(op,x,y)) for x,y in product(domain(a),domain(b))]
    sets=[set(v) for v in zip(*worlds)]
    return tuple(next(iter(s)) if len(s)==1 else U for s in sets)
def word(l,v):
    if isinstance(v,int):return (f"confirmed value = {v}" if l=="en" else f"підтверджене значення = {v}")
    return WORDS[l][v]
def render(r,st,f,states):
    ctx,_,_,_,query=r["prompt"].splitlines();l=r["language"];t=r["target"]
    vals=[tuple(NA if x is None else x for x in v) for v in r["values"]];vals[t]=states
    cards=[]
    for name,(p,q) in zip(st["names"],vals):
        prefix="Card" if l=="en" else "Картка"
        if st["form"]=="v1":cards.append(f"{prefix} «{name}»: P — {word(l,p)}; Q — {word(l,q)}.")
        else:cards.append(f"{prefix} «{name}»: Q — {word(l,q)}; P — {word(l,p)}.")
    if f["order"]=="BA":cards.reverse()
    return "\n".join([ctx,RULE[l],*cards,query])
def parse_prompt(prompt,stories,forms):
    # Independently parse both reformatted card lines, then enumerate finite query grammar.
    ctx,rule,a,b,query=prompt.splitlines()
    matches=[(g,l,s) for (g,l),s in stories.items() if s["context"]==ctx]
    if len(matches)!=1:raise ValueError("context")
    g,l,st=matches[0];f=forms[st["form"],l]
    if rule!=RULE[l]:raise ValueError("rule")
    prefix="Card" if l=="en" else "Картка";order=("P","Q") if st["form"]=="v1" else ("Q","P")
    rev={v:k for k,v in WORDS[l].items()}
    def value(x):
        if x in rev:return rev[x]
        pat=r"confirmed value = (-?[0-9]+)" if l=="en" else r"підтверджене значення = (-?[0-9]+)"
        m=re.fullmatch(pat,x)
        if m:return int(m[1])
        raise ValueError("bad field")
    got={}
    for line in (a,b):
        m=re.fullmatch(re.escape(prefix)+r" «([^»]+)»: "+order[0]+r" — (.+); "+order[1]+r" — (.+)\.",line)
        if not m or m[1] not in st["names"] or m[1] in got:raise ValueError("bad card")
        z=(value(m[2]),value(m[3]));got[m[1]]=z if order==("P","Q") else z[::-1]
    if tuple(got)!=(st["names"] if f["order"]=="AB" else st["names"][::-1]):raise ValueError("card order")
    options=[]
    for t,o,op in product((0,1),(0,1),("+","-","*")):
        expr=f"Q {op} P" if o else f"P {op} Q"
        if query==f["question"].format(target=st["names"][t],foil=st["names"][1-t],expr=expr):options.append((t,o,op))
    if len(options)!=1:raise ValueError("bad query")
    t,o,op=options[0];states=got[st["names"][t]];ordered=states[::-1] if o else states
    return dict(group_id=g,language=l,target=t,orientation=o,op=op,states=states,ordered=ordered,answer=" ".join(map(atom,witnesses(op,*ordered))))
def build_panel():
    rs,stories,forms=source();uniq={};edges=set();ix={};counts=Counter()
    for r in rs:
        st=stories[r["group_id"],r["language"]];f=forms[st["form"],r["language"]];target=r["target"];op=r["op"];orientation=r["orientation"]
        vals=r["values"][target];foil=r["values"][1-target];foilcase=r["case_b" if target==0 else "case_a"]
        lookup={}
        for a,b in product(*(options(v) for v in vals)):
            states=(a,b);ordered=states[::-1] if orientation else states
            gold=exact(op,*ordered)
            if gold!=witnesses(op,*ordered):raise ValueError("oracle disagreement")
            prompt=render(r,st,f,states);id="chad-"+hashlib.sha256(prompt.encode()).hexdigest()
            row=dict(id=id,prompt=prompt,answer=" ".join(map(atom,gold)),language=r["language"],group_id=r["group_id"],template=r["template"],target=target,orientation=orientation,op=op,foilcase=foilcase,foil=foil,states=states,ordered=ordered)
            if id in uniq and uniq[id]!=row:raise ValueError("ambiguous hidden prompt")
            if id not in uniq:
                z=parse_prompt(prompt,stories,forms)
                if any(row[k]!=v for k,v in z.items()):raise ValueError("derived inverse")
            uniq[id]=row;counts[id]+=1;lookup[states]=id
            key=(r["group_id"],r["language"],target,orientation,op,foilcase,states)
            if key in ix and ix[key]!=id:raise ValueError("key collision")
            ix[key]=id
        # Generate unique direct information-reveal edges; keep only adjacent disclosure modes.
        for states,i in lookup.items():
            for j in range(2):
                state=states[j]
                more=(HIDDEN,) if state==STATUS and vals[j] is not None else (NA,) if state==STATUS else (vals[j],) if state==HIDDEN else ()
                for z in more:
                    nxt=list(states);nxt[j]=z;other=lookup[tuple(nxt)]
                    edges.add(("reveal",i,other))
    # All case-cycle foil changes, expression-order twins and bilingual pairs.
    for k,i in ix.items():
        g,l,t,o,op,f,states=k
        other=ix[g,l,t,o,op,(f+1)%12,states];edges.add(("foil",i,other))
        if o==0:edges.add(("orientation",i,ix[g,l,t,1,op,f,states]))
        if l=="en":edges.add(("language",i,ix[g,"uk",t,o,op,f,states]))
    for tag,a,b in edges:
        x=uniq[a]["answer"].split();y=uniq[b]["answer"].split()
        if tag=="reveal" and any(v!=U and v!=w for v,w in zip(x,y)):raise ValueError("nonmonotone disclosure")
        if tag in ("foil","language") and x!=y:raise ValueError("invariance")
    return list(uniq.values()),sorted(edges),counts
def export(path):
    rs,_,_=build_panel()
    with Path(path).open("w",encoding="utf-8") as f:
        for r in rs:f.write(json.dumps({k:r[k] for k in ("id","prompt")},ensure_ascii=False)+"\n")
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("output");a=p.parse_args();export(a.output)
