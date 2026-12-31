"""Independent comparison of the reformat against the four frozen inputs."""
from pathlib import Path
import collections,gzip,hashlib,json,sys
src,out=map(Path,sys.argv[1:])
sources={}
for name in ('orig-en','orig-uk','swap-en','swap-uk'):
    for row in map(json.loads,gzip.open(src/(name+'.jsonl.gz'),'rt')):
        assert row['id'] not in sources and set(row)=={'id','prompt'}
        sources[row['id']]=row['prompt']
m=json.loads((out/'MANIFEST.json').read_text()); assert m['eval_only'] is True
seen={}; worlds=set()
for s in m['shards']:
    p=out/s['file']; raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==s['sha256'] and len(raw)<=4*1024*1024
    rows=list(map(json.loads,gzip.open(p,'rt')))
    assert len(rows)==s['rows']<=256
    counts=collections.Counter(r['id'].split('/')[0] for r in rows)
    assert set(counts)==set(s['worlds']) and set(counts.values())=={24}
    assert not worlds&set(counts); worlds|=set(counts)
    for r in rows:
        assert set(r)=={'id','prompt','max_new_tokens'} and r['id'] not in seen and r['max_new_tokens']==64
        seen[r['id']]=r['prompt']
    assert sum(r['max_new_tokens'] for r in rows)==s['cap_total']<=32768
assert seen==sources and len(worlds)==192 and len(seen)==4608
print('PASS: 4608 unchanged prompt-only rows; 192 complete worlds; 20 disjoint bounded shards')
