"""Teach paired paraphrases in isolation. Test distant substitutions in new combinations."""
import gzip,json,runpy
from pathlib import Path
old=runpy.run_path(str(Path(__file__).resolve().parent.parent/'reasoning-scope-13833/build.py'))
# canonical, equivalent surface, sign flip
lex={
'en':[('false','incorrect',1),('false','untrue',1),('true','correct',0),('true','accurate',0)],
'uk':[('хибно','помилково',1),('хибно','неправильно',1),('правильно','слушно',0),('правильно','вірно',0)]}
frames={'en':['If {a} holds, ','Provided that {a} holds, ','Given that {a} holds, '],
        'uk':['Якщо діє {a}, то ','За умови, що діє {a}, ','Якщо чинна ознака {a}, то ']}
def make(split,n,lang,missing,base,group,variant):
    en=lang=='en'
    train=split=='train'
    if group=='frame':
        neg=0
    elif group=='novel':
        neg=1
    else:
        neg=lex[lang][group][2]+int(not train and variant==1)
    r=old['make']('transfer'+split,n,lang,0,base,[1]*neg,missing)
    i=r['focus']
    a,b=r['statements'][i][1].values()
    atom=old['bases'][lang][base].format(b=b)
    if group=='frame':
        frame=frames[lang][variant]
        body=atom
    elif train:
        word=lex[lang][group][variant]
        frame=frames[lang][0]
        body=(f'the assertion that {atom} is {word}' if en else f'{word} стверджувати, що {atom}')
    else:
        frame=frames[lang][1+n%2]
        word=('erroneous' if en else 'хибним є твердження') if group=='novel' else lex[lang][group][1]
        body=(f'it is {word} that {atom}' if en else f'{word} вважати, що {atom}')
        if group=='novel' and not en:
            body=f'{word}, що {atom}'
        if variant: body=old['wrap'][lang][2]+' '+body
    line=frame.format(a=a)+body+'.'
    ends=[0]+r['statement_ends']+[r['question_end']]
    spans=[r['prompt'].encode()[l:h].decode() for l,h in zip(ends,ends[1:])]
    spans[i]=(' ' if i else '')+line
    text=''.join(spans)
    pair=f'transfer13862-{split}-{n}-{lang}-{missing}-{base}-{group}'
    r.update(prompt=text+('\nAnswer:' if en else '\nВідповідь:'),question_end=len(text.encode()),
             statement_ends=[len(''.join(spans[:j]).encode()) for j in range(1,5)],
             world_id=f'transfer13862-{split}-{n}',split=split,kind=str(group),pair=pair,
             variant=variant,id=pair+'-'+str(variant))
    for field in ['ops','order']:del r[field]
    return r

if __name__=='__main__':
    for split in ['train','held']:
        train=split=='train'
        cases=([('frame',i) for i in range(3)] if train else [('novel',0)])
        cases+=[(g,v) for g in range(4) for v in ([0,1] if not train or g%2==0 else [1])]
        rows=[make(split,n,lang,m,b,g,v) for n in range(8) for lang in ('en','uk')
              for m in [0,1] for b in [0,1] for g,v in cases]
        assert len(set(r['prompt'] for r in rows))==len(rows)
        Path(split+'.jsonl.gz').write_bytes(gzip.compress(''.join(json.dumps(r,ensure_ascii=False)+'\n'
            for r in rows).encode(),mtime=0))
        print(split,len(rows))
