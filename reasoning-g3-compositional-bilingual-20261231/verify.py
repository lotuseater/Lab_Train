import collections, functools, gzip, hashlib, itertools, json, pathlib, re, sys
root=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else ".")
P=r"(Nym[a-z]{5})"; T=r"(Zyq[a-z]{5})"
def pats(items):
    return [(re.compile(p),op,swap) for p,op,swap in items]
ST={
"en":pats([
(rf"{P} has trait {T}\.","r_fact",0),(rf"Trait {T} applies to {P}\.","r_fact",1),
(rf"For {P}, we know trait {T} is present\.","r_fact",0),(rf"{P} is a person with trait {T}\.","r_fact",0),
(rf"Anyone with trait {T} also has trait {T}\.","r_if",0),(rf"Trait {T} applies to every person who has trait {T}\.","r_if",1),
(rf"If a person has trait {T}, that person has trait {T}\.","r_if",0),(rf"Trait {T} is sufficient for trait {T}\.","r_if",0),
(rf"No person with trait {T} has trait {T}\.","r_ifnot",0),(rf"Trait {T} is absent in anyone with trait {T}\.","r_ifnot",1),
(rf"If a person has trait {T}, that person does not have trait {T}\.","r_ifnot",0),(rf"Trait {T} excludes trait {T}\.","r_ifnot",0)]),
"uk":pats([
(rf"Особа {P} має ознаку {T}\.","r_fact",0),(rf"Ознака {T} властива особі {P}\.","r_fact",1),
(rf"Про особу {P} відомо, що вона має ознаку {T}\.","r_fact",0),(rf"У особи {P} є ознака {T}\.","r_fact",0),
(rf"Кожен, хто має ознаку {T}, має також ознаку {T}\.","r_if",0),(rf"Ознака {T} властива всім, хто має ознаку {T}\.","r_if",1),
(rf"Якщо особа має ознаку {T}, то вона має ознаку {T}\.","r_if",0),(rf"Наявність ознаки {T} є достатньою умовою наявності ознаки {T}\.","r_if",0),
(rf"Ніхто з тих, хто має ознаку {T}, не має ознаки {T}\.","r_ifnot",0),(rf"Ознака {T} відсутня у всіх, хто має ознаку {T}\.","r_ifnot",1),
(rf"Якщо особа має ознаку {T}, то вона не має ознаки {T}\.","r_ifnot",0),(rf"Ознака {T} виключає наявність ознаки {T}\.","r_ifnot",0)])}
Q={
"en":pats([(rf"Does {P} have trait {T}\?","q_logic",0),(rf"For {P}, is trait {T} present\?","q_logic",0),(rf"Is trait {T} present in {P}\?","q_logic",1),(rf"From these statements, does {P} possess trait {T}\?","q_logic",0)]),
"uk":pats([(rf"Чи має особа {P} ознаку {T}\?","q_logic",0),(rf"Чи властива ознака {T} особі {P}\?","q_logic",1),(rf"Чи є ознака {T} у особи {P}\?","q_logic",1),(rf"Чи має, згідно з наведеними твердженнями, особа {P} ознаку {T}\?","q_logic",0)])}
def decode(s,rules):
    matches=[]
    for i,(rx,op,swap) in enumerate(rules):
        m=rx.fullmatch(s)
        if m:
            a,b=m.groups()
            if swap:a,b=b,a
            matches.append((op,a,b,i))
    assert len(matches)==1,(s,matches)
    return matches[0]
def record(op,a,b):
    return [op,{"who":a,"trait":b}] if op in ("r_fact","q_logic") else [op,{"trait":a,"trait2":b}]
@functools.lru_cache(None)
def masks(n):
    # Enumerate all Boolean assignments, one bit per assignment; no closure algorithm.
    width=1<<n; result=[]
    for k in range(n):
        step=1<<k
        word=(1<<step)-1
        val=0
        for off in range(step,width,step*2): val|=word<<off
        result.append(val)
    return (1<<width)-1,result
@functools.lru_cache(None)
def oracle(st,p,q):
    traits=sorted({b for op,a,b in st}|{a for op,a,b in st if op!="r_fact"}|{q})
    full,words=masks(len(traits));bit={t:words[i] for i,t in enumerate(traits)}
    allowed=full
    for op,a,b in st:
        if op=="r_if":allowed&=~bit[a]|bit[b]
        if op=="r_ifnot":allowed&=~bit[a]|~bit[b]
    person_models={}
    for op,a,b in st:
        if op=="r_fact":person_models[a]=person_models.get(a,allowed)&bit[b]
    assert all(person_models.values()) and p in person_models
    m=person_models[p]; yes=bool(m&bit[q]);no=bool(m&~bit[q]);assert yes or no
    return "unknown" if yes and no else "true" if yes else "false"
def shortest(st,p,q):
    facts={b for op,a,b in st if op=="r_fact" and a==p}; dist={x:0 for x in facts}
    for _ in range(len(st)):
        for op,a,b in st:
            if op=="r_if" and a in dist:
                dist[b]=min(dist.get(b,999),dist[a]+1)
    return dist.get(q,999),min((dist[a]+1 for op,a,b in st if op=="r_ifnot" and b==q and a in dist),default=999)
groups=collections.defaultdict(set);sem={};prompts=set();ids=set();owners={};forms=collections.Counter();subjects=collections.Counter();depths=collections.Counter();lens=collections.Counter();max_prompt=0;statements=0
for line in (root/"train.jsonl").open():
    row=json.loads(line);raw=row["prompt"].encode();world,lab,style,lang=row["id"].split("/")
    assert row["world_id"]==row["group_id"]==world and row["split"]=="train" and row["subject"]=="logic"
    assert row["wording"]["language"]==lang and row["id"] not in ids and row["prompt"] not in prompts
    ids.add(row["id"]);prompts.add(row["prompt"]);groups[world].add((lab,style,lang))
    st=[];last=0
    for end in row["statement_ends"]:
        assert last<end<=row["question_end"]
        op,a,b,frame=decode(raw[last:end].decode().strip(),ST[lang]);last=end
        st.append((op,a,b));forms[lang,op,frame]+=1
        for name in (a,b): assert owners.setdefault(name,world)==world
    op,p,q,frame=decode(raw[last:row["question_end"]].decode().strip(),Q[lang])
    assert raw[row["question_end"]:].decode()==("\nAnswer:" if lang=="en" else "\nВідповідь:")
    assert row["statements"]==[record(*x) for x in st] and row["question"]==record(op,p,q)
    answer=oracle(tuple(st),p,q);assert answer==row["answer"]==["true","false","unknown"][int(lab)]
    assert row["formal"]=="; ".join(f"{a}({b}, {c})" for a,b,c in [*st,(op,p,q)])+" => "+answer+"."
    d=row["contrast"]["depth"];assert row["contrast"]["style"]==int(style) and 3<=d<=7
    pos,neg=shortest(st,p,q)
    if answer=="true":assert pos==d and neg==999
    elif answer=="false":assert neg==d and pos==999
    else:assert pos==neg==999
    assert sem.setdefault((world,lab),row["formal"])==row["formal"]
    subjects[lang,answer]+=1;depths[d]+=1;lens[len(st)]+=1;max_prompt=max(max_prompt,len(raw));statements+=len(st)
assert len(ids)==6144 and len(groups)==256 and all(len(g)==24 for g in groups.values())
assert set(subjects.values())=={1024} and len(subjects)==6
assert len(sem)==768 and oracle.cache_info().misses==768
raw=(root/"train.jsonl").read_bytes()
(root/"train.jsonl.gz").write_bytes(gzip.compress(raw,compresslevel=9,mtime=0))
summary={"rows":len(ids),"worlds":len(groups),"semantic_world_queries":len(sem),"answer_per_language_class":1024,"statements":statements,"statement_lengths":dict(lens),"proof_depths":dict(depths),"max_prompt_utf8_bytes":max_prompt,"independent_boolean_model_oracle":"all 768 distinct formal world/query pairs, all 6144 renderings independently parsed and checked","gzip_sha256":hashlib.sha256((root/"train.jsonl.gz").read_bytes()).hexdigest(),"raw_sha256":hashlib.sha256(raw).hexdigest(),"template_counts":{f"{a}/{b}/{c}":v for (a,b,c),v in sorted(forms.items())}}
print(json.dumps(summary,ensure_ascii=False,indent=2,sort_keys=True))

