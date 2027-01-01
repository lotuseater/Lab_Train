"""Bilingual mirrored proof families. The model sees no branch tags."""
import gzip
import json
import random
import string
from pathlib import Path

used = set()
rng = random.Random(13301)


def name():
    while True:
        s = ''.join(rng.choices(string.ascii_lowercase, k=7))
        if s not in used:
            used.add(s)
            return s


def group(i, panel):
    who, other, source, idle, join, goal, extra, end = [name() for _ in range(8)]
    lang = ('en','uk')[i % 2]
    negative = (i//2) % 2
    final = 'r_ifnot' if negative else 'r_if'
    shared = panel == 'long'
    start = join if shared else source
    length = 2+i%3 if panel == 'train' else 5
    facts = [('r_fact',who,source),('r_fact',other,idle)]
    trunk = [('r_if',source,join)] if shared else []
    arms = []
    for _ in range(2):
        path = [start]+[name() for _ in range(length-1)]+[goal]
        arms.append([(final if b==goal else 'r_if',a,b) for a,b in zip(path,path[1:])])
    edges = facts + trunk + arms[0] + arms[1] + [('r_if',extra,end)]
    order = list(range(len(edges)))
    rng.shuffle(order)
    styles = [rng.randrange(2) for _ in edges]
    first = len(facts)+len(trunk)
    swap = rng.randrange(2)
    cuts = [first+length*j+rng.randrange(length-1) for j in range(2)]
    for version in (['single','mixed','trunk'] if panel=='train' else ['held']):
        parallel = version=='held' or (version in ('mixed','trunk') and (i//4)%2==1)
        for edit in (['intact','both'] if panel=='train' else
                     ['intact','common','irrelevant'] if shared else ['intact','one','both']):
            current = list(edges)
            def flip(j):
                kind,a,b = current[j]
                current[j] = (kind,b,a)
            common_train = version=='trunk' and (i//8)%2==1
            if common_train:
                current[-1]=('r_if',source,join)
                for j in [first,first+length]:
                    current[j]=('r_if',join,current[j][2])
            if not parallel and edit=='intact':
                flip(cuts[1-swap])
            if edit=='one':
                flip(cuts[swap])
            if edit=='both':
                if common_train:
                    flip(-1)
                    if not parallel: flip(cuts[1-swap])
                else:
                    for j in cuts: flip(j)
            if edit=='common':
                flip(2)
            if edit=='irrelevant':
                flip(-1)
            text, ends, fields = '', [], []
            for j in order:
                kind,a,b = current[j]
                fields.append(f'{kind}({a}, {b})')
                if kind=='r_fact':
                    phrase = f'{a} has {b}' if lang=='en' else f'{a} має {b}'
                else:
                    sign = kind=='r_ifnot'
                    if lang=='en':
                        rhs = ('not ' if sign else '')+b
                        phrase = [f'If {a} then {rhs}',f'{rhs} follows from {a}'][styles[j]]
                    else:
                        rhs = ('не ' if sign else '')+b
                        phrase = [f'Якщо {a} то {rhs}',f'{rhs} випливає з {a}'][styles[j]]
                text += (' ' if text else '')+phrase+' .'
                ends.append(len(text.encode()))
            text += f' Does {who} have {goal} ?' if lang=='en' else f' Чи має {who} {goal} ?'
            qe = len(text.encode())
            text += '\nAnswer:' if lang=='en' else '\nВідповідь:'
            fields.append(f'q_logic({who}, {goal})')
            answer = 'unknown' if edit in ('both','common') else ('false' if negative else 'true')
            world = f'dual13301-{panel}-{i}'
            tag = "common" if edit=="both" and common_train else edit
            split = dict(intact=panel,one='cut_dev',both='train' if panel=='train' else 'reroute_dev',
                         common='cut_long',irrelevant='reroute_long')[edit]
            yield version,split,dict(id=world+'-'+edit,world_id=world,group_id=world,split=split,
                subject='logic',answer=answer,formal='; '.join(fields),prompt=text,language=lang,
                statement_ends=ends,question_end=qe,edit=tag,**({'pair':i} if edit!='intact' and panel!='train' else {}))


banks={}
for panel,n in [('train',256),('dev',128),('long',128)]:
    for i in range(n):
        for version,split,row in group(i,panel):
            banks.setdefault((version,split),[]).append(json.dumps(row,ensure_ascii=False,sort_keys=True)+'\n')
for (version,split),rows in banks.items():
    Path(version).mkdir(exist_ok=True)
    Path(version,split+'.jsonl.gz').write_bytes(gzip.compress(''.join(rows).encode(),mtime=0))
