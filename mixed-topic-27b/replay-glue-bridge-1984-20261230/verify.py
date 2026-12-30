"""Rebuild both data files and compare all source IDs, fields and exclusions."""
import tempfile,sys
from build import *
from cap import overlay

prior,fixtures,script=map(Path,sys.argv[1:])
data=ROOT/'data'
with tempfile.TemporaryDirectory() as tmp:
    dest=Path(tmp)
    build(prior,fixtures,script,dest)
    for p in dest.iterdir():
        assert p.read_bytes()==(data/p.name).read_bytes(),p
actual={r['id']:r for r in map(json.loads,gzip.open(data/'train.jsonl.gz'))}
assert len(actual)==1984
source={r['id']:r for f in json.loads((prior/'PLAN.json').read_text())['text_train'] for r in lines(prior/f)}
assert actual.keys()==source.keys()
for key,r in actual.items():
    assert set(r)==set('id group_id topic language prompt response'.split())
    assert all(r[k]==source[key][k] for k in r if k!='group_id')
old=collections.defaultdict(set)
for key,r in actual.items():
    old[source[key]['group_id']].add(r['group_id'])
assert all(len(groups)==1 for groups in old.values())
omit,n,g=overlay(data,89508,74113,'11986')
assert [r['id'] for r in lines(data/'cap-2pct.jsonl')]==omit and (n,g)==(1790,1214)
assert {actual[k]['group_id'] for k in omit}.isdisjoint(r['group_id'] for k,r in actual.items() if k not in omit)
print('All rows, hashes and whole groups verified')
