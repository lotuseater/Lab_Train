"""Matched B2 interventions. No new proof labels in training."""
import gzip
import itertools
import json
from pathlib import Path
import random
import string

root=Path('../reasoning-fork-13320')
def read(path):
    return list(map(json.loads,gzip.open(root/(path+'.jsonl.gz'))))

def save(path,rows):
    out=Path(path+'.jsonl.gz')
    out.parent.mkdir(exist_ok=True)
    raw=''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rows)
    out.write_bytes(gzip.compress(raw.encode(),mtime=0))

def assemble(r,parts,fields,question,space):
    text=' '*space
    ends=[]
    for j,phrase in enumerate(parts):
        text+=(' ' if j else '')+phrase
        ends.append(len(text.encode()))
    return dict(r,prompt=text+question,question_end=len((text+question.split('\n')[0]).encode()),
                statement_ends=ends,formal='; '.join(fields))

def train(rotate,pad):
    rng=random.Random(13341)
    for i,r in enumerate(read('train/train')):
        raw=r['prompt'].encode()
        ends=[0]+r['statement_ends']
        parts=[raw[a:b].decode().strip() for a,b in zip(ends,ends[1:])]
        fields=r['formal'].split('; ')
        # Keep one original per world. The other three views get independent cyclic shifts.
        k=rng.randrange(1,len(parts)) if rotate and i%4 else 0
        yield assemble(r,parts[k:]+parts[:k],fields[k:-1]+fields[:k]+fields[-1:],
                       raw[ends[-1]:].decode(),int(pad and (i//4+i)%2))

def test():
    rng=random.Random(13342)
    for i in range(16):
        en=i%2==0
        depth=3 if i%4<2 else 5
        who,other,goal,idle,*path=rng.sample(string.ascii_lowercase,4+2*depth)
        pairs=[('r_fact',who,path[0]),('r_fact',other,idle)]
        for chain in [path[:depth],path[depth:]]:
            pairs.extend(('r_if',a,b) for a,b in zip(chain,chain[1:]))
        rng.shuffle(pairs)
        def phrase(k,a,b,rev):
            if k=='r_fact': return (f'{a} has {b}' if en else f'{a} має {b}')+' .'
            rhs=(('not ' if en else 'не ') if k=='r_ifnot' else '')+b
            return ([f'If {a} then {rhs}',f'{rhs} follows from {a}'] if en else
                    [f'Якщо {a} то {rhs}',f'{rhs} випливає з {a}'])[rev]+' .'
        base=[phrase(*p,rng.randrange(2)) for p in pairs]
        fields=[f'{k}({a}, {b})' for k,a,b in pairs]+[f'q_logic({who}, {goal})']
        q=f' Does {who} have {goal} ?\nAnswer:' if en else f' Чи має {who} {goal} ?\nВідповідь:'
        for j,space,neg,rev in itertools.product([0,1,len(base)],range(2),range(2),range(2)):
            kind='r_ifnot' if neg else 'r_if'
            parts=base.copy()
            prog=fields.copy()
            parts.insert(j,phrase(kind,path[depth-1],goal,rev))
            prog.insert(j,f'{kind}({path[depth-1]}, {goal})')
            world=f'boundary13341-{i}'
            r=dict(id=f'{world}-{j}-{space}-{neg}-{rev}',world_id=world,group_id=world,split='probe',
                   subject='logic',language='en' if en else 'uk',answer='false' if neg else 'true',
                   position=j,space=space,negative=neg,reverse=rev)
            yield assemble(r,parts,prog,q,space)

def paired():
    for family in ['shared','independent']:
        for panel in ['dev','long']:
            for edit in ['','cut_','reroute_']:
                for r in read(family+'/'+edit+panel):
                    yield dict(r,id=r['id']+'-pad',prompt=' '+r['prompt'],question_end=r['question_end']+1,
                               statement_ends=[b+1 for b in r['statement_ends']])

if __name__=="__main__":
    for arm,rotate,pad in [('rotate',1,0),('mix',0,1),('both',1,1)]:
        save(arm+'/train',train(rotate,pad))
    save('held/probe',test())
    save('held/retention',(r for family in ['shared','independent'] for panel in ['dev','long']
                           for edit in ['','cut_','reroute_'] for r in read(family+'/'+edit+panel)[:16]))

    save('held/padded',paired())
