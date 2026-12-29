"""Long exact-count supplement for BOARD 11092. Standard library only."""
import argparse, collections, gzip, hashlib, json, pathlib, random, re
P = pathlib.Path
PEOPLE = "Nora Taras Lada Miro Alina Samir Marta Oren Yana Rina Leon Daria".split()
ITEMS = ("cards", "tiles", "beads", "tokens")
SLOTS = {"c_start": ("who","n","items"),"c_give":("who","other","n"),"c_lose":("who","n"),"c_find":("who","n"),"q_count":("who","items")}
T = {"c_start":"At opening, {who} had {n} {items}.","c_give":"A transfer from {who} to {other} moved {n} units.","c_lose":"The log records a loss of {n} units from {who}'s stock.","c_find":"A find added {n} units to {who}'s stock.","q_count":"How many {items} does {who} hold after the last entry?"}
H = {"c_start":"The first inventory lists {n} {items} for {who}.","c_give":"{who} handed {other} a quantity of {n} from the stock.","c_lose":"After a loss, remove {n} from the inventory of {who}.","c_find":"The inventory of {who} gained {n} units through a find.","q_count":"What is the final number of {items} in {who}'s inventory?"}
BINS = [(0,9),(10,19),(20,29),(30,39),(40,49),(50,60)]
def records(path):
    with gzip.open(path,"rt") as f:
        return [json.loads(l) for l in f]
def key(rows,q):
    who=q[1]["who"]
    order={who:"T"}
    for k,a in rows:
        for f in ("who","other"):
            if f in a and a[f] not in order: order[a[f]]="O"+str(len(order))
    return tuple((k,order[a["who"]],order.get(a.get("other"),"-"),a["n"]) for k,a in rows)
def ledger(rows,q):
    stock={}
    for k,a in rows:
        p=a["who"]; n=a["n"]
        if k=="c_start":
            assert p not in stock; stock[p]=n
        elif k=="c_find": stock[p]+=n
        elif k=="c_lose": stock[p]-=n
        elif k=="c_give": stock[p]-=n; stock[a["other"]]+=n
        else: raise ValueError(k)
        assert min(stock.values())>=0
    return stock[q[1]["who"]]
def make(rng,size,lo,hi):
    target,other=rng.sample(PEOPLE,2)
    item=rng.choice(ITEMS)
    starting=[rng.randint(10,18),rng.randint(10,18)]
    stock=dict(zip((target,other),starting))
    rows=[("c_start",dict(who=p,n=n,items=item)) for p,n in stock.items()]
    q=("q_count",dict(who=target,items=item))
    goal=rng.randint(lo,hi)
    for i in range(size-2):
        # Mild goal bias allows balanced answer ranges without revealing them.
        remaining=size-2-i
        up=max(.12,min(.88,.5+(goal-stock[target])/(2.7*remaining+5)))
        gain=rng.random()<up or stock[target]==0
        if gain:
            if stock[other]>0 and rng.random()<.48:
                n=rng.randint(1,min(5,stock[other]))
                rows.append(("c_give",dict(who=other,other=target,n=n)))
                stock[other]-=n
            else:
                n=rng.randint(1,5); rows.append(("c_find",dict(who=target,n=n)))
            stock[target]+=n
        else:
            n=rng.randint(1,min(5,stock[target]))
            if rng.random()<.5:
                rows.append(("c_give",dict(who=target,other=other,n=n))); stock[other]+=n
            else: rows.append(("c_lose",dict(who=target,n=n)))
            stock[target]-=n
    ans=stock[target]
    if not lo<=ans<=hi or ans in {starting[0],ledger(rows[:10],q),rows[-1][1]["n"]}: return None
    if len({k for k,a in rows[2:]})<3: return None
    return rows,q,ans
def row(rows,q,ans,split,index):
    templates=T if split=="train" else H
    phrases=[templates[k].format(**a) for k,a in [*rows,q]]
    ends=[]; offset=0
    for phrase in phrases[:-1]:
        offset+=len(phrase.encode()); ends.append(offset); offset+=1
    body=" ".join(phrases[:-1])+"\n"+phrases[-1]
    form="; ".join(f"{k}({', '.join(str(a[f]) for f in SLOTS[k])})" for k,a in [*rows,q])
    ident=f"w72-long-count-supplement/{split}/{index:05d}"
    return dict(subject="counts",id=ident+"/en",world_id=ident,group_id=ident,index=3000000+index,split=split,seed={"train":110920,"dev":110921,"held":110922}[split],prompt=body+"\nAnswer:",answer=str(ans),formal=form+" => "+str(ans)+".",question=q,statements=rows,statement_ends=ends,question_end=len(body.encode()),statement_count=len(rows),updates=len(rows)-2,essential_updates=len(rows)-2,prefix8=ledger(rows[:10],q),wording=dict(language="en",writer="Hope",part=split,templates=[[k,2800 if split=="train" else 2900,"long-count-"+split] for k,a in [*rows,q]]))
def write(path,rows):
    raw="".join(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n" for r in rows).encode()
    path.write_bytes(gzip.compress(raw,mtime=0))
    return {"rows":len(rows),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
def build(source,out):
    old=[]
    for p in sorted(source.glob("*.jsonl.gz")): old.extend(x for x in records(p) if x["subject"]=="counts")
    used={key(x["statements"],x["question"]) for x in old}
    oldkeys=len(used); prompts={x["prompt"] for x in old}; out.mkdir(parents=True,exist_ok=True); specs={"train":(range(17,29),64),"dev":(range(17,25),16),"held":(range(25,33),24)}
    allrows={}; idx=0
    for split,(lengths,num) in specs.items():
        rng=random.Random({"train":110920,"dev":110921,"held":110922}[split]); current=[]
        for size in lengths:
            for lo,hi in BINS:
                for _ in range(num):
                    for attempt in range(10000):
                        m=make(rng,size,lo,hi)
                        if m is None: continue
                        rows,q,ans=m; k=key(rows,q)
                        r=row(rows,q,ans,split,idx)
                        if k in used or r["prompt"] in prompts: continue
                        used.add(k);prompts.add(r["prompt"]);current.append(r);idx+=1;break
                    else: raise ValueError((split,size,lo,hi))
        rng.shuffle(current);allrows[split]=current
    manifest={"source":"Lab_Train 088be261d808ccb86682f03433b67b9b850501e1 w72-longmix; BOARD 11092","source_controls":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(source.glob("*.jsonl.gz"))},"old_control_structures":oldkeys,"license":"CC0-1.0","length_definition":"total count statements, excluding question; two initialization statements, all subsequent updates touch target","answer_bins":BINS,"files":{},"statistics":{}}
    for split,rows in allrows.items():
        manifest["files"][split+".jsonl.gz"]=write(out/(split+".jsonl.gz"),rows)
        manifest["statistics"][split]={"by_length":dict(collections.Counter(r["statement_count"] for r in rows)),"min":min(int(r["answer"]) for r in rows),"max":max(int(r["answer"]) for r in rows)}
        if split!="train":
            for tail,fields in [("input",("id","prompt")),("key",("id","world_id","answer","statement_count","prefix8"))]:
                name=f"{split}-{tail}.jsonl.gz";manifest["files"][name]=write(out/name,[{k:r[k] for k in fields} for r in rows])
    (out/"MANIFEST.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=P,required=True);p.add_argument("--out",type=P,required=True);a=p.parse_args();build(a.source,a.out)
