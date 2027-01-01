"""Bilingual minimal contrasts. Use the #518 abstract worlds generator with new seeds."""
import gzip,json,runpy
from pathlib import Path
old=runpy.run_path(str(Path(__file__).resolve().parent.parent/'reasoning-scope-13833/build.py'))

def make(split,n,lang,missing,base,kind):
    en=lang=='en'
    # Generate disjoint worlds. Retain all nonfocus sentences and the question.
    neg={'simple':1,'nested':2,'true':0,'false':1,'not_true':1,'not_false':2,
         'new_word':1,'new_frame':2}[kind]
    frame=n%2
    r=old['make']('plain'+split,n,lang,frame,base,[1]*neg,missing)
    i=r['focus']
    a,b=r['statements'][i][1].values()
    left,right=old['frames'][lang][frame]
    atom=old['bases'][lang][base].format(b=b)
    if kind in ('simple','nested'):
        body=old['wrap'][lang][1]+' '+atom
        if kind=='nested':
            body=old['wrap'][lang][2]+' '+body
    elif kind=='new_word':
        body=('it is incorrect that ' if en else 'помилково вважати, що ')+atom
    else:
        if kind=='new_frame':
            left='Provided that {a} holds, ' if en else 'За умови, що діє {a}, '
        negative=kind.startswith('not') or kind=='new_frame'
        false=kind.endswith('false') or kind=='new_frame'
        if en:
            body='the claim that '+atom+' is '+('not ' if negative else '')+('false' if false else 'true')
        else:
            body='твердження, що '+atom+', '+('не ' if negative else '')+'є '+('хибним' if false else 'істинним')
    line=(left+body+right).format(a=a)
    ends=[0]+r['statement_ends']+[r['question_end']]
    spans=[r['prompt'].encode()[l:h].decode() for l,h in zip(ends,ends[1:])]
    spans[i]=(' ' if i else '')+line
    text=''.join(spans)
    r.update(prompt=text+('\nAnswer:' if en else '\nВідповідь:'),question_end=len(text.encode()),
             statement_ends=[len(''.join(spans[:j]).encode()) for j in range(1,5)],
             world_id=f'plain13855-{split}-{n}',split=split,kind=kind,
             id=f'plain13855-{split}-{n}-{lang}-{missing}-{base}-{kind}')
    for field in ['ops','order']:
        del r[field]
    return r

if __name__=='__main__':
    for split,kinds in [('train',['true','false','not_true']),
                        ('held',['simple','nested','not_false','new_word','new_frame'])]:
        rows=[make(split,n,lang,m,b,k) for n in range(16 if split=='train' else 8)
              for lang in ('en','uk') for m in [0,1] for b in [0,1] for k in kinds]
        Path(split+'.jsonl.gz').write_bytes(gzip.compress(''.join(json.dumps(r,ensure_ascii=False)+'\n'
            for r in rows).encode(),mtime=0))
        print(split,len(rows))
