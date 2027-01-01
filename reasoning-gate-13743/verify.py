import gzip,json,sys,subprocess
from collections import Counter,defaultdict
assert __debug__
seen=set()
for split,n in [('fit',336),('cal',336),('sealed',336),('confirm',336),('audit',336),('checksign',336)]:
    rows=list(map(json.loads,gzip.open(split+'.jsonl.gz')))
    assert len({r['prompt'] for r in rows})==len(rows)==n
    assert Counter(r['answer'] for r in rows)==dict(true=n//3,false=n//3,unknown=n//3)
    labels=set()
    pairs=defaultdict(list)
    for r in rows:
        assert r['split']==split
        labels.update(v for _,s in r['statements'] for v in s.values())
        q=r['prompt'].splitlines()[1]
        assert r['prompt'].encode()[r['question_end']-1]==63
        pairs[r['world_id'],r['wording']['language'],r['form']].append((r,q))
    assert labels.isdisjoint(seen)
    seen.update(labels)
    for (a,x),(b,y) in pairs.values():
        t,d=[r['question'][1]['trait'] for r in (a,b)]
        assert a['statements']==b['statements'] and a['answer']!=b['answer']
        assert x.replace(t,'@').replace(d,t).replace('@',d)==y
        assert (a['incidental'],b['incidental'])==((None,None) if a['form']=='plain' else (d,t))
    ans=subprocess.check_output([sys.argv[1]],input=''.join(r['formal']+'\n' for r in rows),text=True)
    assert ans.splitlines()==[r['answer'] for r in rows]
    print(split,n,len(pairs))
