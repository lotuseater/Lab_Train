"""Fully crossed independent fictional arithmetic cards; only benign abstract math."""
from pathlib import Path
from itertools import product
import gzip,hashlib,json,operator
ROOT=Path(__file__).resolve().parent
LANGS=("en","uk");SPLITS=("train","dev","test");OPS={"+":operator.add,"-":operator.sub,"*":operator.mul}
KINDS=("equal_positive","equal_negative","both_zero","zero_left","zero_right","opposite_pos_first","opposite_neg_first","unequal_positive","unequal_negative","missing_left_zero","missing_right_nonzero","both_missing")
RULE={
"en":"Each exercise has its own variables P and Q. Their assignments are not shared. A variable without an assignment is undefined, not zero. In this exercise, any operation with an undefined operand has an undefined result, including multiplication by zero. Give three space-separated tokens in this order: the value of the first operand in the requested expression, the value of its second operand, and the result. Write ? for an undefined quantity and an integer otherwise.",
"uk":"Кожна вправа має власні змінні P та Q. Значення змінних не спільні для різних вправ. Змінна без заданого значення є невизначеною, а не нулем. У цій вправі будь-яка дія з невизначеним операндом дає невизначений результат, зокрема множення на нуль. Подайте три значення через пробіл у такому порядку: значення першого операнда у вказаному виразі, значення другого операнда та результат. Для невизначеної величини пишіть ?, інакше — ціле число."}
def lines(name):return [x.split("|") for x in (ROOT/name).read_text().splitlines() if x and not x.startswith("#")]
def load():
    stories={};forms={}
    for g,s,f,a,b,nums,en,uk in lines("stories.psv"):
        nums=tuple(map(int,nums.split(",")))
        for l,ctx in zip(LANGS,(en,uk)):stories[g,l]=dict(group=g,split=s,form=f,names=(a,b),nums=nums,context=ctx)
    for f,s,l,*v in lines("forms.psv"):
        forms[f,l]=dict(zip(("card","question","missing","order"),v),split=s)
    if len(stories)!=16 or len(forms)!=12:raise ValueError("inventory")
    return stories,forms
def pair(i,a,b):return ((a,a),(-a,-a),(0,0),(0,a),(a,0),(a,-a),(-a,a),(a,b),(-a,-b),(None,0),(a,None),(None,None))[i]
def calc(op,pq):return None if None in pq else OPS[op](*pq)
def atom(x):return "?" if x is None else str(x)
def answer(op,pq):return " ".join(map(atom,(*pq,calc(op,pq))))
def render(st,f,vals,op,t,o,l):
    cards=[f["card"].format(name=n,p=f["missing"] if p is None else p,q=f["missing"] if q is None else q) for n,(p,q) in zip(st["names"],vals)]
    if f["order"]=="BA":cards.reverse()
    expr=f"Q {op} P" if o else f"P {op} Q"
    return "\n".join([st["context"],RULE[l],*cards,f["question"].format(target=st["names"][t],foil=st["names"][1-t],expr=expr)])
def rows():
    stories,forms=load()
    for (g,l),st in sorted(stories.items()):
        f=forms[st["form"],l];a,b,c,d=st["nums"]
        if f["split"]!=st["split"]:raise ValueError("form split")
        for i,j,op,t,o in product(range(12),range(12),OPS,(0,1),(0,1)):
            vals=(pair(i,a,b),pair(j,c,d));pq=vals[t][::-1] if o else vals[t]
            key=(g,l,i,j,op,t,o)
            id="cccc-"+hashlib.sha256(json.dumps(key,separators=(",",":")).encode()).hexdigest()
            yield dict(id=id,group_id=g,language=l,split=st["split"],template=st["form"],case_a=i,case_b=j,op=op,target=t,orientation=o,values=vals,selected=pq,answer=answer(op,pq),prompt=render(st,f,vals,op,t,o,l))
def encode(rs):return gzip.compress("".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in rs).encode(),mtime=0)
def build():
    from collections import defaultdict
    groups=defaultdict(list)
    for r in rows():groups[r["split"],r["group_id"],r["language"]].append(r)
    for (s,g,l),rr in groups.items():
        p=ROOT/f"{s}.{g}.{l}.jsonl.gz";p.write_bytes(encode(rr));print(p.name,len(rr),p.stat().st_size)
def read_split(s):
    if s not in SPLITS:raise ValueError("split")
    return [json.loads(x) for p in sorted(ROOT.glob(f"{s}.*.*.jsonl.gz")) for x in gzip.open(p,"rt",encoding="utf-8")]
if __name__=="__main__":build()
