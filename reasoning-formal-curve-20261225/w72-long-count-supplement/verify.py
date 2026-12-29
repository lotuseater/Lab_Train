"""Independent count checks: parse formal wire and English text separately."""
import argparse, collections, gzip, json, pathlib, re, hashlib
P=pathlib.Path
def read(p):
    with gzip.open(p,"rt") as f:return [json.loads(x) for x in f]
def formal(r):
    ops,answer=r["formal"].split(" => ")
    parts=[re.fullmatch(r"(\w+)\((.*)\)",x).groups() for x in ops.split("; ")]
    q=parts.pop(); assert q[0]=="q_count"
    target,item=q[1].split(", ")
    counts=[]
    for k,raw in parts:
        a=raw.split(", ")
        if k=="c_start":
            if a[0]==target: counts.append(int(a[1]))
            assert a[2]==item
        elif k=="c_find": counts.append(int(a[1]) if a[0]==target else 0)
        elif k=="c_lose": counts.append(-int(a[1]) if a[0]==target else 0)
        elif k=="c_give": counts.append(int(a[2])*(int(a[1]==target)-int(a[0]==target)))
        else: raise ValueError(k)
    assert int(answer.rstrip("."))==sum(counts)==int(r["answer"])
    assert len(parts)==r["statement_count"] and len(parts)-2==r["updates"]
    assert sum(counts[:9])==r["prefix8"]
    return sum(counts[:9])
TRAIN=[
(r"At opening, (\w+) had (\d+) (\w+)\.","start"),
(r"A transfer from (\w+) to (\w+) moved (\d+) units\.","give"),
(r"The log records a loss of (\d+) units from (\w+)'s stock\.","lose1"),
(r"A find added (\d+) units to (\w+)'s stock\.","find1")]
HELD=[
(r"The first inventory lists (\d+) (\w+) for (\w+)\.","start1"),
(r"(\w+) handed (\w+) a quantity of (\d+) from the stock\.","give"),
(r"After a loss, remove (\d+) from the inventory of (\w+)\.","lose1"),
(r"The inventory of (\w+) gained (\d+) units through a find\.","find")]
def english(r):
    story,question,suffix=r["prompt"].split("\n")
    assert suffix=="Answer:"
    train=r["split"]=="train"
    q=re.fullmatch(r"How many (\w+) does (\w+) hold after the last entry\?" if train else r"What is the final number of (\w+) in (\w+)'s inventory\?",question)
    item,target=q.groups()
    stock=collections.defaultdict(int)
    n=0; parsed=[]
    for line in re.findall(r"[^.]+\.",story):
        line=line.strip()
        for pat,kind in (TRAIN if train else HELD):
            m=re.fullmatch(pat,line)
            if m:
                a=m.groups();break
        else:raise ValueError(line)
        if kind=="start":
            p,num,i=a;assert i==item;assert p not in stock;stock[p]=int(num);parsed.append(["c_start",dict(who=p,n=int(num),items=i)])
        elif kind=="start1":
            num,i,p=a;assert i==item;assert p not in stock;stock[p]=int(num);parsed.append(["c_start",dict(who=p,n=int(num),items=i)])
        elif kind=="give":
            p,d,num=a;stock[p]-=int(num);stock[d]+=int(num);parsed.append(["c_give",dict(who=p,other=d,n=int(num))])
        else:
            p,num=a if kind=="find" else (a[1],a[0]);k="c_find" if kind.startswith("find") else "c_lose";stock[p]+=int(num)*(1 if k=="c_find" else -1);parsed.append([k,dict(who=p,n=int(num))])
        assert min(stock.values())>=0
        n+=1
    assert parsed==r["statements"] and n==r["statement_count"]
    assert r["question"]==["q_count",dict(who=target,items=item)]
    assert stock[target]==int(r["answer"])
    s=story.encode();ends=r["statement_ends"]
    assert len(ends)==n and all(s[i-1:i]==b"." and (i==len(s) or s[i:i+1]==b" ") for i in ends)
    assert r["question_end"]==len((story+"\n"+question).encode())
    return stock[target]
def signature(r):
    tar=r["question"][1]["who"]; others={tar:0}
    for k,a in r["statements"]:
        for f in ("who","other"):
            if f in a and a[f] not in others:others[a[f]]=len(others)
    return tuple((k,others[a["who"]],others.get(a.get("other"),-1),a["n"]) for k,a in r["statements"])
def verify(source,out):
    old=[r for p in sorted(source.glob("*.jsonl.gz")) for r in read(p) if r["subject"]=="counts"]
    oldsign={signature(r) for r in old}
    seen=set(oldsign); ids=set(); prompts={re.sub(r"\W+"," ",r["prompt"].lower()).strip() for r in old}; ctr={}
    allrows=0
    for split,n,lo,hi in [("train",4608,17,28),("dev",768,17,24),("held",1152,25,32)]:
        rows=read(out/(split+".jsonl.gz"));assert len(rows)==n
        for r in rows:
            assert r["split"]==split and lo<=r["statement_count"]<=hi
            assert 0<=int(r["answer"])<=60
            assert r["answer"]!=str(r["prefix8"])
            formal(r);english(r)
            k=signature(r);assert k not in seen;seen.add(k)
            p=re.sub(r"\W+"," ",r["prompt"].lower()).strip();assert p not in prompts;prompts.add(p)
            assert r["world_id"] not in ids;ids.add(r["world_id"])
        if split!="train":
            inputs=read(out/(split+"-input.jsonl.gz"));keys=read(out/(split+"-key.jsonl.gz"))
            assert len(inputs)==len(keys)==len(rows)
            for a,b,r in zip(inputs,keys,rows):
                assert a=={"id":r["id"],"prompt":r["prompt"]}
                assert b["id"]==r["id"] and b["answer"]==r["answer"]
        ctr[split]={"rows":len(rows),"lengths":dict(collections.Counter(r["statement_count"] for r in rows)),"range":[min(int(r["answer"]) for r in rows),max(int(r["answer"]) for r in rows)],"prefix8_correct":sum(r["answer"]==str(r["prefix8"]) for r in rows)}
        allrows+=len(rows)
    print(json.dumps({"independent_formal_and_english_checks":allrows,"old_control_rows":len(old),"old_structures":len(oldsign),"cross_split_overlap":0,"control_structure_overlap":0,"counts":ctr},sort_keys=True,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=P,required=True);p.add_argument("--out",type=P,required=True);a=p.parse_args();verify(a.source,a.out)
