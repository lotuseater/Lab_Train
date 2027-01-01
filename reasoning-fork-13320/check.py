"""Check source identity, bilingual renderings and independent proof counts."""
import collections
import gzip
import json
import re
from pathlib import Path


def read(path):
    return list(map(json.loads, gzip.open(str(path)+'.jsonl.gz')))


def inspect(row):
    fields=re.findall(r'(\w+)\(([a-z]{1}), ([a-z]{1})\)',row['formal'])
    assert len(fields)==len(row['statement_ends'])+1
    raw=row['prompt'].encode()
    ends=[0]+row['statement_ends']+[row['question_end']]
    en=row['language']=='en'
    assert raw[ends[-1]:].decode()==('\nAnswer:' if en else '\nВідповідь:')
    for (kind,a,b),i,j in zip(fields,ends,ends[1:]):
        phrase=raw[i:j].decode().strip()
        if kind=='r_fact':
            assert phrase==(f'{a} has {b} .' if en else f'{a} має {b} .')
        elif kind=='q_logic':
            assert phrase==(f'Does {a} have {b} ?' if en else f'Чи має {a} {b} ?')
        else:
            assert kind in ('r_if','r_ifnot')
            rhs=(('not ' if en else 'не ') if kind=='r_ifnot' else '')+b
            options=[f'If {a} then {rhs} .',f'{rhs} follows from {a} .'] if en else [
                f'Якщо {a} то {rhs} .',f'{rhs} випливає з {a} .']
            assert phrase in options
    query,person,goal=fields.pop()
    assert query=='q_logic'
    source,=[b for kind,a,b in fields if kind=='r_fact' and a==person]
    def visit(x,seen):
        for k,a,b in fields:
            if a!=x or b in seen or k=='r_fact':
                continue
            if b==goal:
                yield 'true' if k=='r_if' else 'false'
            elif k=='r_if':
                yield from visit(b,seen|{b})
    paths=list(visit(source,{source}))
    assert set(paths)==({row['answer']} if row['answer']!='unknown' else set())
    return len(paths)



def topology(r):
    fields=re.findall(r'(\w+)\(([a-z]), ([a-z])\)',r['formal'])
    _,who,goal=fields.pop()
    source,=[b for k,a,b in fields if k=='r_fact' and a==who]
    paths=[]
    def walk(x,d):
        for k,a,b in fields:
            if k!='r_fact' and x==a:
                paths.append((d+1,b))
                walk(b,d+1)
    walk(source,0)
    return fields,collections.Counter(d for d,b in paths),[d for d,b in paths if b==goal]

def changed(a,b):
    return [i for i,(x,y) in enumerate(zip(a,b,strict=True)) if x!=y]

train=read('train/train')
assert len(train)==512
assert collections.Counter(r['answer'] for r in train)==dict(true=160,false=160,unknown=192)
seen=set()
for r in train:
    inspect(r)
    seen.add(r['prompt'])
assert len(seen)==512
for panel,depth in [('dev',3),('long',5)]:
    for i in range(64):
        roots=[]
        cuts=[]
        for family in ['shared','independent']:
            rows=[read(family+'/'+p+panel)[i] for p in ('','cut_','reroute_','double_')]
            assert [inspect(r) for r in rows]==([2,0,2,0] if family=='shared' else [2,1,1,0])
            assert all(r['pair']==i for r in rows[1:])
            assert len({r['world_id'] for r in rows})==1
            for r in rows:
                assert r['prompt'] not in seen
                seen.add(r['prompt'])
            base,hist,lengths=topology(rows[0])
            assert lengths==[depth,depth] and hist=={1:2,**{d:3 for d in range(2,depth+1)}}
            roots.append((base,hist,{b for k,a,b in base}))
            edits=[]
            for r in rows[1:]:
                other=topology(r)[0]
                delta=changed(base,other)
                for j in delta:
                    k,a,b=base[j]
                    assert k=='r_if' and other[j]==(k,b,a)
                edits.append(delta)
            assert list(map(len,edits))==[1,1,2] and sorted(edits[0]+edits[1])==edits[2]
            cuts.append(edits)
        assert cuts[0]==cuts[1] and roots[0][1:]==roots[1][1:]
        assert len(changed(roots[0][0],roots[1][0]))==2
    print(panel,depth,'64 matched worlds checked')
assert len(seen)==1536
