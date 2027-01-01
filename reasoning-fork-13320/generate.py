"""Compare shared and redundant first edges in equal length proofs."""
import gzip
import json
import random
import string
from pathlib import Path

rng=random.Random(13320)
banks={}

def render(i, panel, depth):
    en=i%2==0
    negative=(i//2)%2
    final='r_ifnot' if negative else 'r_if'
    names=iter(rng.sample(string.ascii_lowercase,26))
    who,other,idle,source,a,b,goal,dummy=[next(names) for _ in range(8)]
    base=[('r_fact',who,source),('r_fact',other,idle),('r_if',source,a),('r_if',source,b)]
    last=[]
    for start in (a,a,b):
        path=[start]+[next(names) for _ in range(depth-2)]
        base.extend(('r_if',u,v) for u,v in zip(path,path[1:]))
        last.append(len(base))
        base.append((final,path[-1],goal))
    order=list(range(len(base)))
    rng.shuffle(order)
    styles=[rng.randrange(2) for _ in base]
    for shared in [False,True]:
        edges=base.copy()
        j=last[2 if shared else 1]
        edges[j]=(final,edges[j][1],dummy)
        for edit,indices in [('base',[]),('a',[2]),('b',[3]),('both',[2,3])]:
            current=edges.copy()
            for j in indices:
                kind,u,v=current[j]
                current[j]=(kind,v,u)
            text, ends, fields = '', [], []
            for j in order:
                kind,a,b = current[j]
                fields.append(f'{kind}({a}, {b})')
                if kind=='r_fact':
                    phrase = f'{a} has {b}' if en else f'{a} має {b}'
                else:
                    sign = kind=='r_ifnot'
                    if en:
                        rhs = ('not ' if sign else '')+b
                        phrase = [f'If {a} then {rhs}',f'{rhs} follows from {a}'][styles[j]]
                    else:
                        rhs = ('не ' if sign else '')+b
                        phrase = [f'Якщо {a} то {rhs}',f'{rhs} випливає з {a}'][styles[j]]
                text += (' ' if text else '')+phrase+' .'
                ends.append(len(text.encode()))
            text += f' Does {who} have {goal} ?' if en else f' Чи має {who} {goal} ?'
            qe = len(text.encode())
            text += '\nAnswer:' if en else '\nВідповідь:'
            fields.append(f'q_logic({who}, {goal})')
            gone=edit=='both' or (shared and edit=='a')
            answer='unknown' if gone else ('false' if negative else 'true')
            family='shared' if shared else 'independent'
            world=f'fork13320-{panel}-{i}'
            if panel=='train':
                if shared!=bool((i//4)%2): continue
                version='train'
                split='train'
            else:
                version=family
                split=dict(base='',a='cut_',b='reroute_',both='double_')[edit]+panel
            row=dict(id=world+'-'+family+'-'+edit,world_id=world,group_id=world,split=split,
                subject='logic',answer=answer,formal='; '.join(fields),prompt=text,language='en' if en else 'uk',
                statement_ends=ends,question_end=qe,edit=edit,**({'pair':i} if edit!='base' and panel!='train' else {}))
            banks.setdefault((version,split),[]).append(json.dumps(row,ensure_ascii=False,sort_keys=True)+'\n')

for i in range(128): render(i,'train',3+(i//8)%2)
for i in range(64):
    render(i,'dev',3)
    render(i,'long',5)
for (version,split),rows in banks.items():
    Path(version).mkdir(exist_ok=True)
    Path(version,split+'.jsonl.gz').write_bytes(gzip.compress(''.join(rows).encode(),mtime=0))
