#!/usr/bin/env python3
"""Exact old/new corpus audit: raw bilingual prompt -> typed records, independent satisfiability witnesses, local graph signatures, grouped world folds. No model-quality claim."""
import collections, hashlib, json, pathlib, re, sys
from verify_locality import graph, wl
P=r"(Mve[a-z]{5})"; T=r"(Jor[a-z]{5})"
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

def closure(st, who, extra=None):
    pos={b for op,a,b in st if op=="r_fact" and a==who}
    if extra is not None: pos.add(extra)
    for _ in range(len(st)+1):
        nxt=pos|{b for op,a,b in st if op=="r_if" and a in pos}
        if nxt==pos: break
        pos=nxt
    neg={b for op,a,b in st if op=="r_ifnot" and a in pos}
    assert all(op!="r_if" or a not in pos or b in pos for op,a,b in st)
    return pos,neg

def witness(st, who, goal):
    people={a for op,a,b in st if op=="r_fact"}
    for p in people:
        yes,no=closure(st,p)
        assert not yes&no
    base,deny=closure(st,who)
    p,n=closure(st,who,goal)
    can_yes=not bool(p&n)
    can_no=goal not in base
    assert can_yes or can_no
    return "unknown" if can_yes and can_no else "true" if can_yes else "false"

def shortcut(st,who):
    facts=collections.defaultdict(set);rules=[]
    for op,a,b in st:
        if op=="r_fact": facts[a].add(b)
        else: rules.append((op,a,b))
    other=set().union(*(v for p,v in facts.items() if p!=who))
    # Only direct local incidence: no names, labels, proof traversal, IDs or contrast metadata.
    return (len(facts[who]&other),len(rules),tuple(sorted(op for op,a,b in rules if b in other)))

def verify(path, new):
    rows=0; ids=set(); prompts=set(); names={}; classes=collections.Counter(); graphs={}; form=collections.Counter()
    grouped=collections.defaultdict(dict); semantic={}; sizes=collections.Counter(); depths=collections.Counter(); max_bytes=0
    for line in open(path,encoding="utf-8"):
        row=json.loads(line);rows+=1; raw=row["prompt"].encode()
        world,lab,style,lang=row["id"].split("/")
        assert row["world_id"]==row["group_id"]==world and row["split"]=="train" and row["subject"]=="logic"
        assert row["wording"]["language"]==lang and row["id"] not in ids and row["prompt"] not in prompts
        ids.add(row["id"]); prompts.add(row["prompt"])
        st=[];last=0
        for end in row["statement_ends"]:
            assert last<end<=row["question_end"]
            op,a,b,frame=decode(raw[last:end].decode().strip(),ST[lang]);last=end
            st.append((op,a,b));form[lang,op,frame]+=1
            for n in (a,b): assert names.setdefault(n,world)==world
        query=raw[last:row["question_end"]].decode().strip()
        op,p,q,frame=decode(query,Q[lang])
        assert raw[row["question_end"]:].decode()==(chr(10)+("Answer:" if lang=="en" else "Відповідь:"))
        assert row["statements"]==[record(*x) for x in st] and row["question"]==record(op,p,q)
        assert row["formal"]=="; ".join(f"{a}({b}, {c})" for a,b,c in [*st,(op,p,q)])+" => "+row["answer"]+"."
        assert row["contrast"]["style"]==int(style)
        expected=["true","false","unknown"][int(lab)]
        assert row["answer"]==expected
        key=(world,lab)
        if key not in semantic:
            assert witness(st,p,q)==expected
            semantic[key]=(tuple(st),p,q)
            g=graph(row);graphs[key]=g
        else:assert semantic[key]==(tuple(st),p,q)
        sig=shortcut(st,p)
        grouped[world,style,lang][lab]=(sig,tuple(st),query,len(raw))
        classes[lang,expected]+=1;sizes[len(st)]+=1;depths[row["contrast"]["depth"]]+=1;max_bytes=max(max_bytes,len(raw))
    assert rows==6144 and len(grouped)==2048 and len(semantic)==768 and set(classes.values())=={1024}
    worlds=sorted({w for w,l in semantic});assert len(worlds)==256
    degree_equal=0;wl_hist=collections.Counter();sig_equal=0;change_counts=collections.Counter()
    for w in worlds:
        gs=[graphs[w,l] for l in ("0","1","2")]
        ds=[{v:collections.Counter((op,d) for op,d,b in edges) for v,edges in g[0].items()} for g in gs]
        degree_equal+=ds[0]==ds[1]==ds[2]
        wl_hist[str(wl(gs))]+=1
    for k,trip in grouped.items():
        assert set(trip)=={"0","1","2"}
        a,b,c=[trip[x] for x in ("0","1","2")]
        assert a[2]==b[2]==c[2] and a[3]==b[3]==c[3]
        sig_equal+=a[0]==b[0]==c[0]
        for x,y in ((a,b),(a,c),(b,c)):
            delta=[(i,j) for i,j in zip(x[1],y[1]) if i!=j]
            change_counts[len(delta)]+=1
            if new:assert all(i[:2]==j[:2] for i,j in delta) and len(delta) in (2,3)
    # Grouped 5-fold out-of-world lookup: train on OTHER worlds, only the signature.
    examples=[(w,l,shortcut(st,p)) for (w,l),(st,p,q) in semantic.items()]
    folds={w:int(hashlib.sha256(w.encode()).hexdigest(),16)%5 for w in worlds}
    retrospective=collections.defaultdict(collections.Counter)
    for w,l,sig in examples:retrospective[sig][l]+=1
    correct=0;seen=0
    for fold in range(5):
        train=collections.defaultdict(collections.Counter); prior=collections.Counter()
        for w,l,sig in examples:
            if folds[w]!=fold: train[sig][l]+=1;prior[l]+=1
        for w,l,sig in examples:
            if folds[w]==fold:
                tally=train.get(sig,prior);pred=min(tally,key=lambda k:(-tally[k],k))
                correct+=pred==l;seen+=1
    assert seen==768
    if new: assert sig_equal==2048 and degree_equal==256 and correct==256 and min(int(x) for x in wl_hist)>=3
    return {"rows":rows,"worlds":len(worlds),"semantic_cases":len(semantic),"rendered_triples":len(grouped),
          "balanced_answer_language":1024,"prompt_grounding":"all rows independently reparsed exact offsets",
          "boolean_consistency":"all 768 distinct cases with satisfiability witnesses",
          "same_named_degrees_worlds":degree_equal,"first_joint_signed_1WL_distinction_worlds":dict(wl_hist),
          "signature_equal_rendered_triples":sig_equal,"signature_classes":len(retrospective),
          "signature_retrospective_correct":sum(max(c.values()) for c in retrospective.values()),
          "signature_5fold_world_held_correct":correct,"signature_semantic_total":seen,
          "change_counts_all_rendered_pairs":dict(change_counts),"max_prompt_utf8_bytes":max_bytes,
          "statement_lengths":dict(sizes),"proof_depths":dict(depths),"total_statements":sum(k*v for k,v in sizes.items())},set(names),prompts
if __name__=="__main__":
    old,no,po=verify(sys.argv[1],False);new,nn,pn=verify(sys.argv[2],True)
    assert not(no&nn) and not(po&pn)
    print(json.dumps({"old":old,"new":new,"overlap_names":len(no&nn),"overlap_prompts":len(po&pn),"warning":"local signatures and 1-WL, not universal lower bound or trained model accuracy"},indent=2,sort_keys=True))
