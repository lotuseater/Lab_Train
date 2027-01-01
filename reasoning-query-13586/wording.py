"""Alternative to subject changes. Reorder question words at the same indices."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

assert __debug__
source,out=map(Path,sys.argv[1:])
assert hashlib.sha256(source.read_bytes()).hexdigest()=='4ee15e89fd74b5fa56e41cbdc489ee4d5873d3f36877a97d17f1466ef0883a0a'
with gzip.open(source) as f:
    rows=list(map(json.loads,f))
for i in range(384,768,4):
    offset=2*((i//4)%2)
    for r in rows[i+offset:i+offset+2]:
        who=r['question'][1]['who']
        trait=r['question'][1]['trait']
        uk=r['wording']['language']=='uk'
        question=f'Позначка {trait} належить {who}?' if uk else f'Does the {trait} badge belong to {who}?'
        statements,_,suffix=r['prompt'].splitlines()
        text=statements+'\n'+question
        r['question_end']=len(text.encode())
        r['prompt']=text+'\n'+suffix
        r['id']='word13586/'+r['id']
out.write_bytes(gzip.compress(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows).encode(),mtime=0))
