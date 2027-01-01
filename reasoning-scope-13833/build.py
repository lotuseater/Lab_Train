"""Binary abstract predicates. Train atomic phrases, hold out their compositions."""
import gzip,json,random
from pathlib import Path

# Each frame is split at the start of the consequent.
frames = {
 'en': [('If {a} holds, ', '.'), ('Whenever {a} applies, ', '.'),
        ('', ' provided that {a} holds.'), ('', ' whenever {a} applies.')],
 'uk': [('Якщо діє {a}, то ', '.'), ('Коли чинна ознака {a}, то ', '.'),
        ('', ' за умови, що діє {a}.'), ('', ' коли чинна ознака {a}.')]}
bases = {'en':['{b} holds','{b} is absent'], 'uk':['діє {b}','ознака {b} відсутня']}
wrap = {'en':['it is true that','it is false that','it is not the case that'],
        'uk':['правда, що','хибно, що','неправда, що']}
def make(split,n,lang,k,base,ops,absent):
    rng=random.Random(f'scope-{split}-{n}')
    p,q,a,b,c,d=rng.sample('abcdefghijklmnopqrstuvwxyz',6)
    en=lang=='en'
    left,right=frames[lang][k]
    body=bases[lang][base].format(b=b)
    for j in ops[::-1]:
        body=wrap[lang][j]+' ('+body+')'
    rule=(left+'('+body+')'+right).format(a=a)
    neg=(base+sum(j!=0 for j in ops))%2
    who=q if absent else p
    fact=lambda x,y: (f'{x} has {y} .' if en else f'{x} має {y} .')
    parts=[(fact(p,a),'r_fact',p,a),(fact(q,c),'r_fact',q,c),
           (rule,'r_ifnot' if neg else 'r_if',a,b),
           (f'If {c} then {d} .' if en else f'Якщо {c} то {d} .','r_if',c,d)]
    rng.shuffle(parts)
    prompt,ends,statements='',[],[]
    for i,(s,op,x,y) in enumerate(parts):
        prompt+=(' ' if i else '')+s
        ends.append(len(prompt.encode()))
        if s==rule: focus=i
        statements.append([op,dict(who=x,trait=y) if op=='r_fact' else dict(trait=x,trait2=y)])
    prompt+=f' Does {who} have {b} ?' if en else f' Чи має {who} {b} ?'
    question=['q_logic',dict(who=who,trait=b)]
    answer='unknown' if absent else ('false' if neg else 'true')
    seq='; '.join(f"{op}({', '.join(args.values())})" for op,args in statements+[question])
    return dict(subject='logic',split=split,world_id=f'scope13833-{split}-{n}',language=lang,
        prompt=prompt+('\nAnswer:' if en else '\nВідповідь:'),statement_ends=ends,
        question_end=len(prompt.encode()),question=question,statements=statements,
        answer=answer,formal=seq+' => '+answer+'.',focus=focus,order=k,base=base,ops=ops,
        depth=sum(j!=0 for j in ops))

def bank(split):
    for n in range(16 if split=='train' else 8):
        for lang in ['en','uk']:
            for absent in [0,1]:
                for base in [0,1]:
                    if split=='train':
                        cases=[(i,[]) for i in range(4)]+[(0,[j]) for j in range(3)]
                    else:
                        cases=[(1+n%3,[0]),(1+n%3,[1+n%2]),(n%4,[1,2]),(n%4,[2,1])]
                    for k,ops in cases:
                        yield make(split,n,lang,k,base,ops,absent)
if __name__=='__main__':
    seen=set()
    for split in ['train','held']:
        rows=list(bank(split))
        for i,r in enumerate(rows):
            r['id']=f'scope13833-{split}-{i}'
            assert r['prompt'] not in seen
            seen.add(r['prompt'])
        Path(split+'.jsonl.gz').write_bytes(gzip.compress(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows).encode(),mtime=0))
        print(split,len(rows))
