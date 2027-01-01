import gzip
import json
from collections import Counter, defaultdict
import subprocess
import sys

assert __debug__
with gzip.open(sys.argv[1]) as f:
    rows = list(map(json.loads,f))
assert len({r['prompt'] for r in rows}) == len(rows) == 240
assert Counter(r['answer'] for r in rows)==dict(true=80,false=80,unknown=80)
out = subprocess.check_output([sys.argv[2]],input=''.join(r['formal']+'\n' for r in rows),text=True)
assert out.splitlines() == [r['answer'] for r in rows]
pairs = defaultdict(list)
premises = defaultdict(set)
for r in rows:
    group = (r['world_id'],r['wording']['language'])
    pairs[group,r['form']].append(r)
    text = r['prompt'].encode()
    assert text[r['question_end']-1] == 63 and all(text[i-1]==46 for i in r['statement_ends'])
    premises[group].add((text[:r['statement_ends'][-1]],r['formal'].split('; q_logic')[0]))
assert len(premises)==24 and all(len(v)==1 for v in premises.values())
assert len(pairs)==120
for (_,form),(x,y) in pairs.items():
    assert x['answer']!=y['answer'] and x['side']==0 and y['side']==1
    a,b=[r['question'][1]['trait'] for r in (x,y)]
    assert len(a)==len(b)==4 and a!=b
    q,t=[r['prompt'].splitlines()[1] for r in (x,y)]
    assert q.count(a)==1 and q.count(b)==int(form!='plain')
    assert q.replace(a,'@').replace(b,a).replace('@',b)==t
    if form!='plain':
        assert (q.index(b)<q.index(a)) == (form in ('first','early'))
        assert Counter(q.replace(',', '').replace('?', '').split()) == Counter(t.replace(',', '').replace('?', '').split())
print('240 solved, 12 groups, 96 matched two-trait and 24 plain pairs')
