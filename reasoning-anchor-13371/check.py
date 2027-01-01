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



train=read('../reasoning-fork-13320/train/train')
old=[r for family in ['shared','independent'] for p in ['dev','long']
     for e in ['','cut_','reroute_','double_'] for r in read('../reasoning-fork-13320/'+family+'/'+e+p)]
def canonical(r):
    return ' '.join(r['prompt'].split())
prior={canonical(r) for r in train+old}
rows=read('plain')
assert len(rows)==len({x['id'] for x in rows})==128
assert len({x['world_id'] for x in rows})==16
assert not prior.intersection(map(canonical,rows))
for mode in ['plain','one','wide','inside']:
    other=read(mode)
    for a,b in zip(rows,other,strict=True):
        assert canonical(a)==canonical(b)
        assert all(a[k]==b[k] for k in ['id','world_id','language','formal','answer','edit'])
        inspect(b)
    print(mode,collections.Counter(r['answer'] for r in other))
