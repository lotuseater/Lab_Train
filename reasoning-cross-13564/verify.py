"""Check the generated factorial design and replay identity. Supply the C++ solve_fields executable."""
import gzip
import json
from pathlib import Path
import subprocess
import sys

assert __debug__
base,out,solver=map(Path,sys.argv[1:])
def load(path):
    with gzip.open(path) as f:
        return list(map(json.loads,f))

original=load(base)
held=load(out/'probe.jsonl.gz')
assert len(held)==96
def names(rows):
    return {s[1]['who'] for r in rows for s in r['statements'] if 'who' in s[1]}

def check(rows,cross):
    assert len(set(r['id'] for r in rows))==len(rows)
    for r in rows:
        raw=r['prompt'].encode()
        assert raw[r['question_end']-1:r['question_end']]==b'?'
        assert len(r['statement_ends'])==4 and all(raw[k-1:k]==b'.' for k in r['statement_ends'])
    for start in range(0,len(rows),8):
        group=rows[start:start+8]
        assert len({r['world_id'] for r in group})==1
        assert all(a['formal']==b['formal'] for a,b in zip(group[::2],group[1::2]))
        for lang in (0,1):
            a,b,c,d=group[lang::2]
            if cross:
                assert a['answer']!=b['answer']
                assert c['answer']==d['answer']
                for x,y in ((a,c),(b,d)):
                    assert x['statements']==y['statements'] and x['question']!=y['question']
                    assert x['prompt'].splitlines()[0]==y['prompt'].splitlines()[0]
            else:
                assert a['question']==b['question']==c['question']==d['question']
            for x,y in ((a,b),(c,d)):
                assert x['question']==y['question']
                assert sum(s!=t for s,t in zip(x['statements'],y['statements']))==1
    answers=subprocess.check_output([solver],input=''.join(r['formal']+'\n' for r in rows),text=True)
    assert answers.splitlines()==[r['answer'] for r in rows]

check(held,True)
for arm in ('control','joint'):
    rows=load(out/(arm+'.jsonl.gz'))
    assert len(rows)==1024 and rows[:384]==original[:384] and rows[768:]==original[768:]
    assert names(held).isdisjoint(names(rows))
    assert {r['prompt'] for r in held}.isdisjoint(r['prompt'] for r in rows)
    check(rows[384:768],arm=='joint')
print('verified 384 + 384 training variants, 96 held, 640 unchanged replay per arm')
