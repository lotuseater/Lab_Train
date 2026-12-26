"""Separate source-bound integer edge cases, bilingual; no operational content."""
from pathlib import Path
from itertools import product
from collections import Counter
import gzip,hashlib,json,operator
ROOT=Path(__file__).resolve().parent
LANGS=("en","uk")
SPLITS=("train","dev","test")
OPS={"+":operator.add,"-":operator.sub,"*":operator.mul}
KIND=("equal_positive","equal_negative","both_zero","zero_left","zero_right","opposite_pos_first","opposite_neg_first",
      "unequal_positive","unequal_negative","missing_left_zero","missing_right_nonzero","both_missing")
RULE={
"en":"This is an arithmetic exercise. P and Q are local to each card, not shared across cards. An unassigned variable is undefined, not zero. For this exercise any expression with an undefined operand is undefined, even if the other operand is zero. Return three space-separated tokens: the value of the first operand in the requested expression, the value of the second operand in that expression, and its result. Use ? for any undefined value; otherwise give a signed integer.",
"uk":"Це арифметична вправа. P і Q є локальними для кожної картки й не спільні для різних карток. Змінна без заданого значення є невизначеною, а не нульовою. У цій вправі будь-який вираз із невизначеним операндом є невизначеним, навіть якщо інший операнд дорівнює нулю. Подайте три значення через пробіл: значення першого операнда в указаному виразі, значення другого операнда в цьому виразі та результат. Для невизначеного значення вкажіть ?, інакше подайте ціле число зі знаком за потреби."
}
def lines(name):return [x.split("|") for x in (ROOT/name).read_text().splitlines() if x and not x.startswith("#")]
def load():
    st={};forms={}
    for g,s,f,a,b,nums,en,uk in lines("stories.psv"):
        nums=tuple(map(int,nums.split(",")))
        for l,ctx in zip(LANGS,(en,uk)):st[g,l]=dict(group=g,split=s,form=f,names=(a,b),nums=nums,context=ctx)
    for f,s,l,*v in lines("forms.psv"):
        if len(v)!=4 or (f,l) in forms:raise ValueError("form")
        forms[f,l]=dict(zip(("card","query","missing","order"),v),split=s)
    if len(st)!=24 or len(forms)!=12:raise ValueError("inventory")
    return st,forms
def pair(i,a,b):
    return ((a,a),(-a,-a),(0,0),(0,a),(a,0),(a,-a),(-a,a),(a,b),(-a,-b),(None,0),(a,None),(None,None))[i]
def select(values,target,orientation):
    p,q=values[target];return (q,p) if orientation else (p,q)
def calc(op,pq):return None if None in pq else OPS[op](*pq)
def atom(x):return "?" if x is None else str(x)
def answer(op,pq):return " ".join(map(atom,(*pq,calc(op,pq))))
def expression(op,d):return f"Q {op} P" if d else f"P {op} Q"
def render(st,f,values,op,target,orientation,lang):
    names=st["names"]
    r=[f["card"].format(name=n,p=f["missing"] if p is None else p,q=f["missing"] if q is None else q) for n,(p,q) in zip(names,values)]
    order=(0,1) if f["order"]=="AB" else (1,0)
    q=f["query"].format(target=names[target],foil=names[1-target],expr=expression(op,orientation))
    return "\n".join([st["context"],RULE[lang],*(r[i] for i in order),q])
def rows():
    st,forms=load();out=[]
    for (g,l),s in sorted(st.items()):
        f=forms[s["form"],l]
        if f["split"]!=s["split"]:raise ValueError("split form")
        a,b,c,d=s["nums"]
        for i,shift,op,t,orientation in product(range(len(KIND)),(1,5),OPS,(0,1),(0,1)):
            j=(i+shift)%len(KIND);vals=(pair(i,a,b),pair(j,c,d));v=select(vals,t,orientation)
            identity=(g,l,i,shift,op,t,orientation)
            id="caec-"+hashlib.sha256(json.dumps(identity,separators=(",",":")).encode()).hexdigest()
            out.append(dict(id=id,group_id=g,language=l,split=s["split"],template=s["form"],case_a=KIND[i],case_b=KIND[j],case_index=i,shift=shift,
                        target=t,orientation=orientation,op=op,values=vals,selected=v,answer=answer(op,v),prompt=render(s,f,vals,op,t,orientation,l)))
    if len(out)!=6912 or len({r["id"] for r in out})!=len(out) or len({r["prompt"] for r in out})!=len(out):raise ValueError("count/uniqueness")
    return out
def encode(rs):
    return gzip.compress("".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in rs).encode(),mtime=0)
if __name__=="__main__":
    rs=rows()
    for s,l in product(SPLITS,LANGS):
        p=ROOT/f"{s}.{l}.jsonl.gz";b=encode([r for r in rs if (r["split"],r["language"])==(s,l)])
        p.write_bytes(b);print(p.name,len(b),hashlib.sha256(b).hexdigest())
