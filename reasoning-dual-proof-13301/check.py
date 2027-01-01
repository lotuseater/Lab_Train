"""Check source identity, bilingual renderings and independent proof counts."""
import collections
import gzip
import json
import re
from pathlib import Path


def read(path):
    return list(map(json.loads, gzip.open(str(path)+'.jsonl.gz')))


def inspect(row):
    fields=re.findall(r'(\w+)\(([a-z]{7}), ([a-z]{7})\)',row['formal'])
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


vocab=set()
for arm,expected in [('single',0),('mixed',128),('trunk',128)]:
    train=read(arm+'/train')
    assert len(train)==512 and sum(inspect(r)==2 for r in train)==expected
    assert len({r['id'] for r in train})==512
    for a,b in zip(train,read('single/train'),strict=True):
        for key in ['id','world_id','answer','language','split']:
            assert a[key]==b[key]
        assert a['split']=='train' and len(a['statement_ends'])==len(b['statement_ends'])
        vocab.update(re.findall('[a-z]{7}',a['formal']))
    print(arm,collections.Counter(r['answer'] for r in train))

for panel,counts in [('dev',[2,1,0]),('long',[2,0,2])]:
    files=[read('held/'+prefix+panel) for prefix in ('','cut_','reroute_')]
    assert all(len(rows)==128 for rows in files)
    for i,triple in enumerate(zip(*files,strict=True)):
        assert all(x['pair']==i for x in triple[1:])
        assert len({x['world_id'] for x in triple})==1
        assert [inspect(x) for x in triple]==counts
        names=set(re.findall('[a-z]{7}',triple[0]['formal']))
        assert names.isdisjoint(vocab)
        vocab.update(names)
        base=triple[0]['formal'].split('; ')
        for x,n in zip(triple[1:],[1,2 if panel=='dev' else 1]):
            assert sum(a!=b for a,b in zip(base,x['formal'].split('; '),strict=True))==n
    print(panel,'paths',counts)
