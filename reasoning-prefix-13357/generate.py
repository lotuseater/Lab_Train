"""Build evaluation copies only, preserving byte boundaries."""
import gzip
import json
from pathlib import Path
import sys
prefixes=dict(bare='',space=' ',tab='\t',lf='\n',double='  ',lfspace='\n ',spacelf=' \n')

def read(path):
    with gzip.open(path) as f:
        return list(map(json.loads,f))

if __name__=='__main__':
    data=Path(sys.argv[1])
    probe=[r for r in read(data/'reasoning-boundary-13341/held/probe.jsonl.gz')
           if r['space']==0 and r['position']==0]
    fork=data/'reasoning-fork-13320'
    extra=[r for family in ['shared','independent'] for depth in ['dev','long']
           for edit in ['','cut_','reroute_']
           for r in read(fork/family/(edit+depth+'.jsonl.gz'))[16:24]]
    assert len(probe)==64 and len(extra)==96
    for name,p in prefixes.items():
        with gzip.open(name+'.jsonl.gz','wt') as f:
            for r in probe+extra:
                assert not r['prompt'][0].isspace()
                x=dict(r,prompt=p+r['prompt'],statement_ends=[j+len(p) for j in r['statement_ends']],
                       question_end=r['question_end']+len(p),split=name)
                print(json.dumps(x,ensure_ascii=False),file=f)
