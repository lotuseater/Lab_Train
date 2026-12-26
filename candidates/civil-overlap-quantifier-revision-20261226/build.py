"""Overlapping quantified civilian claims with explicit supersession."""
from collections import Counter
from itertools import product
from pathlib import Path
import gzip, hashlib, json

ROOT = Path(__file__).resolve().parent
SPLITS = ("train", "dev", "test")
LANGS = ("uk", "en")
Q = ("all", "none", "some", "notall")
COMP = {"all":"notall", "notall":"all", "none":"some", "some":"none"}
DIRECT = ("yes", "no", "unknown")
LABELS = {"uk":{"yes":"так","no":"ні","unknown":"невідомо","inconsistent":"несумісно"},
          "en":{x:x for x in ("yes","no","unknown","inconsistent")}}
RULE = {
 "uk": "Розглядайте кожну ознаку як двійкову: є або немає. «Принаймні один» допускає обидва; «не обидва» допускає жодного. Для логічної вправи вимагайте одночасної істинності чинних первинних висновків; невизначений висновок нічого не обмежує. Виправлення замінює ранній висновок, а його стара копія не додає нового. Якщо спільного варіанта немає, відповідь «несумісно»; якщо ознака є в усіх варіантах — «так», у кожному варіанті ознака відсутня — «ні», інакше — «невідомо». Йдеться про логічний наслідок повідомлень, а не достовірність у дійсності.",
 "en": "Treat each property as binary, present or absent. 'At least one' allows both; 'not both' allows neither. For this logic exercise require all current primary findings to hold together; an undetermined finding adds no constraint. The correction replaces the early finding, and its old copy adds nothing. If no common assignment exists answer 'inconsistent'; if the property holds in every assignment answer 'yes', if absent in every assignment answer 'no', otherwise answer 'unknown'. This is a logical consequence of the reports, not a claim about real-world reliability."
}

def read_psv(name):
    return [x.split("|") for x in (ROOT/name).read_text().splitlines() if x and not x.startswith("#")]

def load():
    forms={}
    for fid,split,lang,*rest in read_psv("forms.psv"):
        assert (fid,lang) not in forms and split in SPLITS and lang in LANGS
        keys=("old","current","second","direct","relay")
        order=rest[-1].split(",")
        assert set(order)==set(keys) and len(order)==5
        forms[fid,lang]=dict(split=split, order=order, **dict(zip(keys,rest[:-1])))
    stories={}
    used={}
    bysplit={s: sorted({f for (f,l),v in forms.items() if v["split"]==s}) for s in SPLITS}
    groups={}
    for gid,split,domain,lang,labels,a,b,c,r,ctx,*rest in read_psv("stories.psv"):
        ab=a.split("~")
        assert len(ab)==2 and len(rest)==8
        assert (gid,lang) not in stories and split in SPLITS and domain in ("science","ethics")
        assert gid not in groups or groups[gid]==(split,domain)
        groups[gid]=(split,domain)
        labels=labels.split(";")
        assert len(set(labels))==3 and len({ab[0],b,c,r})==4
        for src in (ab[0],b,c,r):
            assert (lang,src) not in used,(lang,src)
            used[lang,src]=gid
        fid=bysplit[split][(int(gid[1:])-1)//2 % len(bysplit[split])]
        stories[gid,lang]=dict(gid=gid,split=split,domain=domain,lang=lang,fid=fid,labels=labels, a=ab[0],ag=ab[1],
            b=b,c=c,r=r,context=ctx,quant=dict(zip(Q,rest[:4])),direct=dict(zip(DIRECT,rest[4:7])),question=rest[-1])
    assert len(stories)==32 and len(groups)==16
    assert Counter(x[0] for x in groups.values())=={"train":8,"dev":4,"test":4}
    assert all(set(stories[g,l]["quant"])==set(Q) for g in groups for l in LANGS)
    return stories,forms

# A 2-bit pair code has left bit as 2 and right bit as 1.
PAIR_CODES={"all":{3}, "none":{0}, "some":{1,2,3}, "notall":{0,1,2}}

def possible(a,b,c):
    # Construct masks independently for the left and right constraints.
    left=sum(1<<i for i in range(8) if i>>1 in PAIR_CODES[a])
    right=sum(1<<i for i in range(8) if i&3 in PAIR_CODES[b])
    middle={"yes":0b11001100,"no":0b00110011,"unknown":255}[c]
    return left & right & middle

def label(mask,target):
    if not mask:return "inconsistent"
    pos=(0b11110000,0b11001100,0b10101010)[target]
    if mask&pos==mask:return "yes"
    if mask&pos==0:return "no"
    return "unknown"

def quote(x,lang):
    return f"«{x}»" if lang=="uk" else f"‘{x}’"

def render(s,f,a,b,c,t):
    x,y,z=[quote(x,s["lang"]) for x in s["labels"]]
    values=dict(a=s["a"],ag=s["ag"],b=s["b"],c=s["c"],r=s["r"],
        ab=x+" / "+y,bc=y+" / "+z,middle=y,old=s["quant"][COMP[a]],
        current=s["quant"][a],second=s["quant"][b],direct=s["direct"][c])
    return "\n".join([s["context"],RULE[s["lang"]],*[f[k].format(**values) for k in f["order"]],
        s["question"].format(item=s["labels"][t])])

def rows():
    stories,forms=load()
    out=[]
    for (gid,lang),s in sorted(stories.items()):
        f=forms[s["fid"],lang]
        for a,b,c,t in product(Q,Q,DIRECT,range(3)):
            mask=possible(a,b,c)
            gold=label(mask,t)
            id=f"coqr26-{gid}-{lang}-{a}-{b}-{c}-{t}"
            out.append(dict(id=id,group_id=gid,language=lang,split=s["split"],domain=s["domain"],template=s["fid"],
                current=a,other=b,direct=c,target=t,world_mask=mask,label=gold,answer=LABELS[lang][gold],
                prompt=render(s,f,a,b,c,t)))
    assert len(out)==4608 and len({r["id"] for r in out})==len({r["prompt"] for r in out})==len(out)
    return out

def encode(rs):
    return gzip.compress("".join(json.dumps(r,ensure_ascii=False,separators=(",",":"),sort_keys=True)+"\n" for r in rs).encode(),mtime=0)
if __name__=="__main__":
    rs=rows()
    for split,lang in product(SPLITS,LANGS):
        path=ROOT/f"{split}.{lang}.jsonl.gz"
        b=encode([r for r in rs if (r["split"],r["language"])==(split,lang)])
        path.write_bytes(b)
        print(path.name,len(b),hashlib.sha256(b).hexdigest())
