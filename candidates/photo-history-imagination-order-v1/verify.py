import collections,gzip,json,pathlib,sys
if len(sys.argv)!=2:raise SystemExit('usage verify.py DATA_DIR')
p=pathlib.Path(sys.argv[1])
def rows(path):
 return list(map(json.loads,gzip.open(path,'rt')))
expected={'train':(8208,231,3972),'held-diagnostic':(3120,65,1560)}
for split in expected:
 ii={r['id']:r for r in rows(p/split/'inputs.jsonl.gz')}; kk=rows(p/split/'key.jsonl.gz')
 n,w,pairs=expected[split];assert len(ii)==len(kk)==n and len({r['world'] for r in kk})==w
 groups=collections.defaultdict(list)
 for r in kk:
  a=r['answer']; assert set(ii[r['id']])=={'id','frame_pack','frames','question'}
  if a['status']=='outlined':assert sum(a['runs'])==2304 and len(a['runs'])>=2
  else:assert a=={'status':'target_absent'}
  groups[r['pair']].append(r)
 reciprocal=[v for v in groups.values() if len(v)==2 and {r['answer']['status'] for r in v}=={'outlined','target_absent'}]
 same=[v for v in reciprocal if len({ii[r['id']]['question'] for r in v})==1 and len({ii[r['id']]['frames'][-1] for r in v})==1 and ii[v[0]['id']]['frames']!=ii[v[1]['id']]['frames']]
 assert len(reciprocal)==len(same)==pairs
 print(split,n,w,pairs)
