"""Paired wording-only transfer. Retain the parent grouping for every variant."""
import gzip,json,subprocess,sys
from pathlib import Path
from collections import Counter

rows=[]
for r in map(json.loads,gzip.open('../reasoning-gate-13743/checksign.jsonl.gz')):
    if r['form']!='first': continue
    uk=r['wording']['language']=='uk'
    n,t=(r['question'][1]['who'],r['question'][1]['trait'])
    d=r['incidental']
    orig=r['prompt'].splitlines()
    for form in ('control','embedded','contrast','passive','conditional','postposed','mixed'):
        text=''
        ends=[]
        for (op,z),b,e in zip(r['statements'],[0]+r['statement_ends'][:-1],r['statement_ends'],strict=True):
            line=r['prompt'].encode()[b:e].decode().strip()
            x=z['trait']
            if op=='r_fact':
                if form in ('passive','mixed'):
                    w=z['who']
                    line=f'Позначка {x} належить {w}.' if uk else f'The {x} badge is held by {w}.'
            elif form in ('conditional','postposed','mixed'):
                y=z['trait2']
                neg=op=='r_ifnot'
                if uk:
                    result=('не має позначки' if neg else 'має позначку')+' '+y
                    line=f'Людина {result}, якщо вона має позначку {x}.' if form=='postposed' else f'Якщо людина має позначку {x}, то вона {result}.'
                else:
                    result=('does not have' if neg else 'has')+f' the {y} badge'
                    line=f'A person {result} if they have the {x} badge.' if form=='postposed' else f'If someone has the {x} badge, then that person {result}.'
            text+=(' ' if text else '')+line
            ends.append(len(text.encode()))
        q=orig[1]
        if form in ('embedded','mixed'):
            q=f'Не зважаючи на {d}, чи правда, що {n} має позначку {t}?' if uk else f'Leaving {d} aside, is it true that {n} has the {t} badge?'
        if form=='contrast':
            q=f'Щодо {t}, а не {d}, чи має {n} цю позначку?' if uk else f'As for {t}, rather than {d}, does {n} have that badge?'
        prompt=text+'\n'+q
        out=dict(r,id=r['id']+'/'+form,form=form,split='grammar',statement_ends=ends,
                 question_end=len(prompt.encode()),prompt=prompt+'\n'+orig[2])
        assert (out['prompt']==r['prompt'])==(form=='control')
        rows.append(out)
assert len(rows)==len({r['prompt'] for r in rows})==336
assert Counter(r['answer'] for r in rows)==dict(true=112,false=112,unknown=112)
assert subprocess.check_output([sys.argv[1]],text=True,input=''.join(r['formal']+'\n' for r in rows)).splitlines()==[r['answer'] for r in rows]
Path('grammar.jsonl.gz').write_bytes(gzip.compress(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows).encode(),mtime=0))
