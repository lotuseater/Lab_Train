"""Evaluation-only variants of the 12 #478 worlds. Never add to train."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

assert __debug__
dest=Path(sys.argv[1])
source=dest/'reverse.jsonl.gz'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='52a33d05a8b4226a1b33c332657be720cf1520776ca5da78ef429b5f6e700b9d'
with gzip.open(source) as f:
    rows=list(map(json.loads,f))
for split in ('absent','distractor','distinct','incomplete'):
    panel=[]
    for row in rows:
        r=json.loads(json.dumps(row))
        r.update(id=split+'/'+r['id'],split=split)
        uk=r['wording']['language']=='uk'
        who=r['question'][1]['who']
        goal=r['question'][1]['trait']
        body=next(d['trait'] for op,d in r['statements'] if op=='r_fact' and d['who']==who)
        idx=next(i for i,(op,d) in enumerate(r['statements']) if op.startswith('r_if') and d['trait']==body)
        prompt,q,suffix=r['prompt'].splitlines()
        parts=prompt[:-1].split('. ')
        assert len(parts)==4
        other='indigo'
        assert other not in prompt
        if split in ('absent','distractor'):
            q=q.replace(goal,other)
            r['question'][1]['trait']=other
            if split=='distractor':
                prefix=f'Не враховуючи позначку {goal}, ' if uk else f'Ignoring the {goal} badge, '
                q=prefix+q[0].lower()+q[1:]
        elif split=='distinct':
            r['statements'][idx][1]['trait2']=other
            parts[idx]=parts[idx].replace(goal,other)
        else:
            del parts[idx]
            del r['statements'][idx]
        r['statement_ends']=[]
        prompt=''
        formal=[]
        for (op,d),part in zip(r['statements'],parts,strict=True):
            prompt+=(' ' if prompt else '')+part+'.'
            r['statement_ends'].append(len(prompt.encode()))
            fields=[d['who'],d['trait']] if op=='r_fact' else [d['trait'],d['trait2']]
            formal.append(f"{op}({', '.join(fields)})")
        prompt+='\n'+q
        r['question_end']=len(prompt.encode())
        r['prompt']=prompt+'\n'+suffix
        formal.append(f"q_logic({who}, {r['question'][1]['trait']})")
        r['formal']='; '.join(formal)+' => unknown.'
        r['answer']='unknown'
        panel.append(r)
    payload=''.join(json.dumps(r,sort_keys=True)+'\n' for r in panel)
    (dest/(split+'.jsonl.gz')).write_bytes(gzip.compress(payload.encode(),mtime=0))
