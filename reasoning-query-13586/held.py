"""Independent evaluation only. Share all statements across question styles."""
import gzip
import json
import random
import sys
from pathlib import Path

assert __debug__
dest=Path(sys.argv[1])
names='Avelin Belor Cevra Denol Evara Felen Garel Havil Ilvor Juvia Keven Luvin'.split()
rng=random.Random(13586)
rows={'fresh':[],'reverse':[]}
for i in range(12):
    a,b=rng.sample(names,2)
    x,y,z=rng.sample('amber bronze cedar coral fern jade maple moss olive pearl quartz ruby sage silver slate spruce teal willow'.split(),3)
    order=list(range(4))
    rng.shuffle(order)
    group=f'q13586-{i}'
    for target in (a,b):
        for flip in (0,1):
            for lang in ('en','uk'):
                uk=lang=='uk'
                def fact(n,t):
                    return ('r_fact',dict(who=n,trait=t),f'У {n} є позначка {t}.' if uk else f'{n} has the {t} badge.')
                def rule(t,neg):
                    verb=('не має позначки' if neg else 'має позначку') if uk else ('does not have' if neg else 'has')
                    text=f'Хто має позначку {t}, той {verb} {z}.' if uk else f'Anyone with the {t} badge {verb} the {z} badge.'
                    return ('r_ifnot' if neg else 'r_if',dict(trait=t,trait2=z),text)
                parts=[fact(a,x),fact(b,y),rule(x,flip),rule(y,i%2)]
                statements=[]
                ends=[]
                prompt=''
                for k in order:
                    op,fields,text=parts[k]
                    statements.append([op,fields])
                    prompt+=(' ' if prompt else '')+text
                    ends.append(len(prompt.encode()))
                answer='false' if (flip if target==a else i%2) else 'true'
                formal='; '.join(op+'('+', '.join(fields.values())+')' for op,fields in statements)
                formal+=f'; q_logic({target}, {z}) => {answer}.'
                for split in rows:
                    if split=='fresh':
                        q=f'Чи є у {target} позначка {z}?' if uk else f'Does {target} have the {z} badge?'
                    else:
                        q=f'Позначка {z} є у {target}?' if uk else f'Is the {z} badge held by {target}?'
                    text=prompt+'\n'+q
                    rows[split].append(dict(id=f'{group}/{split}/{target}/{flip}/{lang}',world_id=group,
                        group_id=group,subject='logic',split=split,licence='CC0-1.0',answer=answer,
                        formal=formal,question_end=len(text.encode()),statement_ends=ends,
                        prompt=text+'\n'+('Відповідь:' if uk else 'Answer:'),statements=statements,
                        question=['q_logic',dict(who=target,trait=z)],wording=dict(language=lang,writer='program:q13586')))
for split,records in rows.items():
    assert len({r['prompt'] for r in records})==96
    data=''.join(json.dumps(r,sort_keys=True)+'\n' for r in records)
    (dest/(split+'.jsonl.gz')).write_bytes(gzip.compress(data.encode(),mtime=0))
