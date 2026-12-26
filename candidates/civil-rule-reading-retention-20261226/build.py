"""Public eval-only civil literal rule reading; possible-world truth, not witness strength."""
from pathlib import Path
from itertools import product,combinations
from collections import Counter
import gzip,hashlib,json
ROOT=Path(__file__).resolve().parent
OPS=("and_or","or_and","exception","override","exactly_one","at_least_two","all_or_none","switch")
LANGS=("en","uk")
SPLITS=("dev","test")
WORLDS=("base","changed","missing","irrelevant","partial_decided","perm_a","perm_b")
ASYMMETRIC={"and_or","or_and","exception","override","switch"}
LABELS={"en":{"Y":"yes","N":"no","U":"unknown"},"uk":{"Y":"так","N":"ні","U":"невідомо"}}
STATES={"en":{"1":"confirmed","0":"ruled out","?":"not established"},
        "uk":{"1":"підтверджено","0":"спростовано","?":"не встановлено"}}
def truth(op,values):
    assert len(values)==3 and all(type(v) is bool for v in values)
    a,b,c=values
    if op=="and_or":return a and (b or c)
    if op=="or_and":return a or (b and c)
    if op=="exception":return (a or b) and not c
    if op=="override":return (a and not b) or c
    if op=="exactly_one":return sum(values)==1
    if op=="at_least_two":return sum(values)>=2
    if op=="all_or_none":return sum(values) in (0,3)
    if op=="switch":return b if a else c
    raise ValueError(op)
def label(op,record):
    assert len(record)==3 and set(record)<={"0","1","?"}
    options=[(False,True) if v=="?" else (v=="1",) for v in record]
    outcomes={truth(op,x) for x in product(*options)}
    return "Y" if outcomes=={True} else "N" if outcomes=={False} else "U"
def flip(record,pivot,value):
    return record[:pivot]+value+record[pivot+1:]
def load():
    rs=[]
    for line in (ROOT/"stories.psv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        id,split,op,base,pivot,er,ep,ed,ur,up,ud=line.split("|")
        pivot=int(pivot)
        assert split in SPLITS and op in OPS and len(base)==3 and set(base)<={"0","1"} and pivot in range(3)
        texts={"en":{"rule":er,"props":ep.split("~"),"decoys":ed.split("~")},
               "uk":{"rule":ur,"props":up.split("~"),"decoys":ud.split("~")}}
        for v in texts.values():
            assert len(v["props"])==len(set(v["props"]))==3
            assert len(v["decoys"])==len(set(v["decoys"]))==2 and all(v["props"]+v["decoys"])
        changed=flip(base,pivot,"1" if base[pivot]=="0" else "0")
        missing=flip(base,pivot,"?")
        assert label(op,base)!=label(op,changed) and label(op,missing)=="U",(id,op,base,pivot)
        # Choose a partial record with one unknown yet a fixed answer. Prefer
        # base polarity when feasible; select a deterministic variation by story.
        poss=["".join(x) for x in product("01?",repeat=3) if x.count("?")==1 and label(op,"".join(x))!="U"]
        pool=[r for r in poss if label(op,r)==label(op,base)] or poss
        assert pool
        n=int(hashlib.sha256(id.encode()).hexdigest()[:8],16)
        partial=pool[n%len(pool)]
        # Separate, fully known equal-count permutation twins; changed labels
        # for asymmetric operations, unchanged labels for symmetric operations.
        twins=[(a,b) for a,b in combinations([f"{i:03b}" for i in range(8)
                    if f"{i:03b}" not in (base,changed)],2)
               if a.count("1")==b.count("1") and ((label(op,a)!=label(op,b))==(op in ASYMMETRIC))]
        assert twins,(id,base,changed)
        pa,pb=twins[(n//3)%len(twins)]
        if n%2:pa,pb=pb,pa
        order=tuple((i+n%3)%3 for i in range(3))
        rs.append(dict(group_id=id,split=split,operation=op,pivot=pivot,order=order,texts=texts,
                       records=dict(base=base,changed=changed,missing=missing,irrelevant=base,partial_decided=partial,perm_a=pa,perm_b=pb)))
    assert len({s["group_id"] for s in rs})==len(rs)==48
    counts=Counter((s["operation"],s["split"],label(s["operation"],s["records"]["base"])) for s in rs)
    assert all(counts[o,sp,l]==(1 if sp=="dev" else 2) for o in OPS for sp in SPLITS for l in ("Y","N")),counts
    return rs
def render(s,world,lang):
    v=s["texts"][lang];record=s["records"][world]
    # Split-held record templates, no story rule/phrase reused across splits.
    if s["split"]=="dev":
        head="Results of the property checks:" if lang=="en" else "Результати перевірки ознак:"
        facts=[f"{v['props'][i]} — {STATES[lang][record[i]]}." for i in s["order"]]
    else:
        head="The accompanying record states the following:" if lang=="en" else "У супровідному записі зазначено таке:"
        facts=[f"{STATES[lang][record[i]].capitalize()}: {v['props'][i]}." for i in s["order"]]
    # Decoy not in the definition, intentionally no change to relevant facts.
    note=v["decoys"][world=="irrelevant"]
    q=("Under this rule, must the designated mark be assigned? Answer only yes (in all compatible cases), no (in none), or unknown (both outcomes remain possible)." if lang=="en" else
       "Чи обов'язково за цим правилом поставлять зазначену позначку? Відповідь лише «так» (в усіх сумісних випадках), «ні» (у жодному) або «невідомо» (можливі обидва результати).")
    return "\n".join([v["rule"],head,*facts,note,q])
def rows():
    out=[]
    for s in load():
        for lang in LANGS:
            for world in WORLDS:
                out.append(dict(id=f"crr26-{s['group_id']}-{lang}-{world}",group_id=s["group_id"],split=s["split"],
                    operation=s["operation"],language=lang,world=world,prompt=render(s,world,lang),
                    answer=LABELS[lang][label(s["operation"],s["records"][world])],eval_only=True))
    assert len({r["id"] for r in out})==len({r["prompt"] for r in out})==len(out)==672
    return out
def encoded(rs):
    return gzip.compress(("".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in rs)).encode(),mtime=0)
if __name__=="__main__":
    rs=rows()
    for split in SPLITS:
        b=encoded([r for r in rs if r["split"]==split]);(ROOT/f"{split}.jsonl.gz").write_bytes(b)
        print(split,len(b),hashlib.sha256(b).hexdigest())
