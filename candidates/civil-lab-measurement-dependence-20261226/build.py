"""Toy bilingual notebook batch reading exercise; mathematical model explicitly stipulated."""
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import gzip,hashlib,json
ROOT=Path(__file__).resolve().parent
SPLITS=("train","dev","test")
LANGS=("en","uk")
R=(Q(3,4),Q(2,3))
TIMES=("09:00","10:00","11:00")
RULE={
"en":"This is a fictional probability exercise. Before the readings, the proposition and its opposite are equally probable. Each nonempty reading has the stated probability of being correct whichever alternative is true. Conditional on the true alternative, different batches are independent. In a shared-noise batch of two readings, with probability 1/2 one reading is drawn with the stated accuracy and both results equal that reading; with probability 1/2 the two readings are drawn independently with that same accuracy. The choice of mode is independent of the true alternative. The third reader uses a separate batch. A skipped reading conveys no information about the alternative; a transcription is not a new reading. All times refer to recording the same unchanged hidden item. Use only this toy model; report two nonnegative integer counts and one reduced fraction n/d separated by spaces.",
"uk":"Це вигадана вправа з теорії ймовірностей. До зчитувань твердження та його заперечення рівноймовірні. Кожен непорожній показ є правильним із заданою ймовірністю незалежно від того, яка альтернатива істинна. За умови фіксованої істинної альтернативи різні серії незалежні. У серії з двох показів зі спільним шумом з імовірністю 1/2 генерується один показ із заданою точністю й обидва результати йому дорівнюють; з імовірністю 1/2 два покази генеруються незалежно із тією самою точністю. Вибір режиму не залежить від істинної альтернативи. Третій зчитувач працює в окремій серії. Пропущене зчитування не дає відомостей про альтернативу; переписаний запис не є новим показом. Усі часи стосуються фіксації показів для одного незмінного прихованого предмета. Користуйтеся лише цією умовною моделлю; подайте два невід'ємні цілі числа й один нескоротний дріб n/d через пробіл."
}
def psv(name):
    return [x.split("|") for x in (ROOT/name).read_text().splitlines() if x and not x.startswith("#")]
def load():
    stories={};forms={}
    for g,s,f,a,b,c,relay,en,uk in psv("stories.psv"):
        for l,ctx in zip(LANGS,(en,uk)):
            stories[g,l]=dict(group=g,split=s,form=f,names=(a,b,c,relay),context=ctx)
    for f,s,l,*v in psv("forms.psv"):
        if len(v)!=10 or (f,l) in forms:raise ValueError("form inventory")
        forms[f,l]=dict(zip(("cal","ind","shared","present","absent","copy","no_copy","question","pos","neg"),v),split=s)
    if len(stories)!=24 or len(forms)!=12:raise ValueError("inventory")
    return stories,forms
def likelihood(signs,shared,r,s,truth):
    def hit(v,acc):return acc if v==truth else 1-acc
    a,b,c=signs
    pair=hit(a,r)*hit(b,r)
    if shared:pair=(pair+(hit(a,r) if a==b else 0))/2
    return pair*(hit(c,s) if c is not None else 1)
def reference(signs,shared,r,s):
    p=likelihood(signs,shared,r,s,1);n=likelihood(signs,shared,r,s,0)
    return p/(p+n),(p+n)/2
def fraction(q):return f"{q.numerator}/{q.denominator}"
def answer(n,b,q):return f"{n} {b} {fraction(q)}"
def render(story,f,signs,shared,swap,copy):
    r,s=R[swap],R[1-swap]; names=story["names"]
    rec=[]
    for at,name,sign in zip(TIMES,names,signs):
        if sign is None:rec.append(f["absent"].format(at=at,name=name))
        else:rec.append(f["present"].format(at=at,name=name,sign=f["pos" if sign else "neg"]))
    dup=f["no_copy"] if copy<0 else f["copy"].format(relay=names[3],name=names[copy],body=rec[copy])
    return [story["context"],f["cal"].format(r=fraction(r),s=fraction(s)),f["shared" if shared else "ind"],*rec,dup,f["question"]]
def rows():
    stories,forms=load();out=[]
    for (g,l),st in sorted(stories.items()):
        f=forms[st["form"],l]
        if f["split"]!=st["split"]:raise ValueError("split form")
        for a,b,c,shared,swap,copy in product((0,1),(0,1),(0,1,None),(False,True),(0,1),(-1,0,1)):
            signs=(a,b,c);r,s=R[swap],R[1-swap]
            p,w=reference(signs,shared,r,s);n=2+int(c is not None);k=n-int(shared)
            lines=render(st,f,signs,shared,swap,copy)
            prompt="\n".join([lines[0],RULE[l],*lines[1:]])
            identity=(g,l,a,b,c,shared,swap,copy)
            i="clmd-"+hashlib.sha256(json.dumps(identity,separators=(",",":")).encode()).hexdigest()
            out.append(dict(id=i,group_id=g,language=l,split=st["split"],template=st["form"],a=a,b=b,c=c,shared=shared,swap=swap,copy=copy,answer=answer(n,k,p),weight=fraction(w),prompt=prompt))
    if len(out)!=3456 or len({r["id"] for r in out})!=len(out) or len({r["prompt"] for r in out})!=len(out):raise ValueError("duplicate or count")
    return out
def encode(rs):return gzip.compress("".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in rs).encode(),mtime=0)
if __name__=="__main__":
    rs=rows()
    for s,l in product(SPLITS,LANGS):
        p=ROOT/f"{s}.{l}.jsonl.gz";b=encode([r for r in rs if (r["split"],r["language"])==(s,l)]);p.write_bytes(b);print(p.name,len(b),hashlib.sha256(b).hexdigest())
