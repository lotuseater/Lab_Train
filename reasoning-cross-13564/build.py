"""Orthogonal question and unary-sign controls for the #458 m100 CPU bank."""
import gzip
import hashlib
import json
from pathlib import Path
import random
import sys

assert __debug__
source,out=map(Path,sys.argv[1:])
assert hashlib.sha256(source.read_bytes()).hexdigest()=='4ee15e89fd74b5fa56e41cbdc489ee4d5873d3f36877a97d17f1466ef0883a0a'
with gzip.open(source) as f:
    base=list(map(json.loads,f))
assert len(base)==1024 and all(r.get('family','').startswith('rule-') for r in base[384:768])
out.mkdir(exist_ok=True)
def save(name,rows):
    data=''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rows).encode()
    (out/(name+'.jsonl.gz')).write_bytes(gzip.compress(data,mtime=0))

def block(i,split,paired):
    rng=random.Random(135640+i)
    names='Alba Brina Celia Doran Elara Faron Halen Iona Joren Klara Loris'.split()
    if split!='train':
        names='Zorin Mevia Turil Vessa Nerim Pavia'.split()
    a,b=rng.sample(names,2)
    x,y,z=rng.sample('amber bronze cedar coral fern jade maple moss olive pearl quartz ruby sage silver slate spruce teal willow'.split(),3)
    order=list(range(4))
    rng.shuffle(order)
    group=f'cross13564-{split}-{i}'
    for u in range(2):
        for sign in range(2):
            who=(a,b)[u if paired else (i//2)%2]
            other=i%2 if paired else u
            for lang in ('en','uk'):
                uk=lang=='uk'
                def fact(n,t):
                    return ('r_fact',dict(who=n,trait=t),f'У {n} є позначка {t}.' if uk else f'{n} has the {t} badge.')
                def rule(t,neg):
                    verb=('не має позначки' if neg else 'має позначку') if uk else ('does not have' if neg else 'has')
                    text=f'Хто має позначку {t}, той {verb} {z}.' if uk else f'Anyone with the {t} badge {verb} the {z} badge.'
                    return ('r_ifnot' if neg else 'r_if',dict(trait=t,trait2=z),text)
                parts=[fact(a,x),fact(b,y),rule(x,sign),rule(y,other)]
                statements=[]
                ends=[]
                prompt=''
                for k in order:
                    op,fields,text=parts[k]
                    statements.append([op,fields])
                    prompt+=(' ' if prompt else '')+text
                    ends.append(len(prompt.encode()))
                q=f'Чи є у {who} позначка {z}?' if uk else f'Does {who} have the {z} badge?'
                prompt+='\n'+q
                qe=len(prompt.encode())
                prompt+='\n'+('Відповідь:' if uk else 'Answer:')
                ans='false' if (sign if who==a else other) else 'true'
                formal='; '.join(op+'('+', '.join(fields.values())+')' for op,fields in statements)
                formal+=f'; q_logic({who}, {z}) => {ans}.'
                yield dict(id=f'{group}/{int(paired)}/{u}/{sign}/{lang}',world_id=group,group_id=group,
                    split=split,subject='logic',licence='CC0-1.0',prompt=prompt,question_end=qe,
                    statement_ends=ends,statements=statements,question=['q_logic',dict(who=who,trait=z)],
                    answer=ans,formal=formal,wording=dict(language=lang,writer='program:cross13564'))

held=[r for i in range(48,60) for r in block(i,'probe',True)]
save('probe',held)
for arm in ('control','joint'):
    rows=[r for i in range(48) for r in block(i,'train',arm=='joint')]
    assert len({r['prompt'] for r in rows+held})==480
    assert sum(r['answer']=='true' for r in rows)==192
    save(arm,base[:384]+rows+base[768:])
