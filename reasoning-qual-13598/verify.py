"""Check generation, offsets, and solve every added evaluation row."""
import gzip
import json
from pathlib import Path
import subprocess
import sys

assert __debug__
bank,solver=map(Path,sys.argv[1:])
def rows(split):
    with gzip.open(bank/(split+'.jsonl.gz')) as f:
        return list(map(json.loads,f))
base=rows('reverse')
for split in ('absent','distractor','distinct','incomplete'):
    panel=rows(split)
    assert len(panel)==96 and len(set(r['id'] for r in panel))==96
    assert len({r['prompt'] for r in panel})==(72 if split=='incomplete' else 96)
    for a,b in zip(base,panel,strict=True):
        assert a['world_id']==b['world_id'] and b['answer']=='unknown'
        raw=b['prompt'].encode()
        assert all(raw[i-1]==46 for i in b['statement_ends'])
        assert raw[b['question_end']-1]==63
        if split in ('absent','distractor'):
            assert a['statements']==b['statements']
            assert b['question'][1]['trait']=='indigo'
        else:
            assert a['question']==b['question']
            assert len(b['statements'])==4-(split=='incomplete')
    out=subprocess.check_output([solver],input=''.join(r['formal']+'\n' for r in panel),text=True)
    assert out.splitlines()==['unknown']*96
print('384 true unknowns verified across 360 distinct prompts')
