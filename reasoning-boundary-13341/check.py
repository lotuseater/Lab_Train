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



base=read('../reasoning-fork-13320/train/train')
probe=read('held/probe')
retention=read('held/retention')
assert len(probe)==384 and len(retention)==192 and len(base)==512
seen=set()
for r in probe+retention:
    inspect(r)
    assert r['prompt'] not in seen
    seen.add(r['prompt'])

for arm in ['rotate','mix','both','focus']:
    rows=read(arm+'/train')
    for x,y in zip(base,rows,strict=True):
        assert inspect(x)==inspect(y)
        assert all(x[k]==y[k] for k in ['world_id','id','answer','language','split'])
        assert sorted(x['formal'].split('; '))==sorted(y['formal'].split('; '))
        assert x['prompt'] not in seen and y['prompt'] not in seen
        if arm!="focus": assert len(y['prompt'])-len(x['prompt'])==int(y['prompt'].startswith(' '))
    print(arm,len(rows),sum(x['prompt'].startswith(' ') for x in rows),'padded')

for i in range(16):
    rows=probe[i*24:(i+1)*24]
    assert len({x['world_id'] for x in rows})==1
    assert len({(x['position'],x['space'],x['negative'],x['reverse']) for x in rows})==24
    skeletons=set()
    for x in rows:
        i=x['position']
        formal=x['formal'].split('; ')
        assert i in [0,1,len(formal)-2]
        focus=formal.pop(i)
        assert focus.startswith('r_ifnot(' if x['negative'] else 'r_if(')
        ends=[0]+x['statement_ends']
        phrase=x['prompt'].encode()[ends[i]:ends[i+1]].decode().strip()
        assert (not phrase.startswith(('If ','Якщо ')))==x['reverse']
        assert x['prompt'].startswith(' ')==x['space']
        skeletons.add((tuple(formal),focus.split('(')[1]))
    assert len(skeletons)==1
print('All signed paths, spans, crossed probes and retention rows passed')
originals=[r for family in ['shared','independent'] for panel in ['dev','long']
           for edit in ['','cut_','reroute_'] for r in read('../reasoning-fork-13320/'+family+'/'+edit+panel)]
assert len(originals)==768
for x,y in zip(originals,read('held/padded'),strict=True):
    assert inspect(x)==inspect(y)
    assert ' '+x['prompt']==y['prompt'] and x['formal']==y['formal']
    assert x['world_id']==y['world_id'] and x['answer']==y['answer']
cells=collections.Counter()
for i,r in enumerate(read('focus/train')):
    if (i%4-(i//64)%4)%4>=2:
        assert r==base[i]
        continue
    first=r['formal'].split('; ')[0]
    negative=first.startswith('r_ifnot')
    reverse=not r['prompt'].startswith(('If ','Якщо '))
    cells[r['language'],negative,reverse]+=1
    assert first.startswith('r_if') and first.split(', ')[1]==r['formal'].split(', ')[-1]
assert len(cells)==8 and set(cells.values())=={32}
