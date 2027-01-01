"""Change only the query subject in one of the two signed m100 variants."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

assert __debug__
source,out=map(Path,sys.argv[1:])
assert hashlib.sha256(source.read_bytes()).hexdigest()=='4ee15e89fd74b5fa56e41cbdc489ee4d5873d3f36877a97d17f1466ef0883a0a'
with gzip.open(source) as f:
    rows=list(map(json.loads,f))
for i in range(384,768,4):
    # Balance which sign changes within each 32-world block.
    offset=2*((i//4)%2)
    for r in rows[i+offset:i+offset+2]:
        assert r['family'].startswith('rule-')
        args=r['question'][1]
        name=args['who']
        people={s[1]['who'] for s in r['statements'] if s[0]=='r_fact'}
        assert name in people and len(people)==2
        new,=people-{name}
        facts,query,suffix=r['prompt'].splitlines()
        assert query.count(name)==1
        text=facts+'\n'+query.replace(name,new)
        r['prompt']=text+'\n'+suffix
        r['question_end']=len(text.encode())
        args['who']=new
        r['answer']={'true':'false','false':'true'}[r['answer']]
        r['formal']=r['formal'].split('q_logic(')[0]+f"q_logic({new}, {args['trait']}) => {r['answer']}."
        r['id']='query13586/'+r['id']
assert sum(r['answer']=='true' for r in rows[384:768])==192
out.write_bytes(gzip.compress(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows).encode(),mtime=0))
