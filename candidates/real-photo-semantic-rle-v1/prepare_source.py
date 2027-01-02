"""Materialize metadata/mask inputs from the already reviewed Lab_Train packs."""
import base64, hashlib, json, pathlib, sys
repo=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
packs={'v1':('real-photo-referents-v1','16ae203061e5404b5640017f37b4d0c40945f677'),
       'v2':('real-photo-referents-v2','36e37729515fc9757e29dbe62e5e433c10686aee'),
       'sem':('real-photo-semantic-referents-v1','b1b8bdaefc5b965cde1542df1af7891a90aaed7a')}
files={'v1':['sources.jsonl']+[f'{s}/{f}.jsonl' for s in ('train','held') for f in ('input','key','targets')],
       'v2':['sources.jsonl','train/targets.jsonl','held/targets.jsonl'],
       'sem':[f'{s}/{f}.jsonl' for s in ('train','held') for f in ('input','key')]}
rows={k:{f:[json.loads(line) for line in (repo/'candidates'/packs[k][0]/'data'/f).read_text().splitlines()]
         for f in fs} for k,fs in files.items()}
masks=[]
for k,src in (('v1','v1'),('sem','v2')):
 for sp in ('train','held'):
  wanted={r['target_id'] for r in rows[k][sp+'/key.jsonl'] if r['status']=='outlined'}
  for r in rows[src][sp+'/targets.jsonl']:
   if r['target_id'] not in wanted: continue
   raw=(repo/'candidates'/packs[src][0]/'data'/r['mask']).read_bytes()
   assert hashlib.sha256(raw).hexdigest()==r['mask_sha256']
   masks.append(dict(k=k,sp=sp,base=packs[src][0],pin=packs[src][1],path=r['mask'],
        target=r['target_id'],sha256=r['mask_sha256'],b64=base64.b64encode(raw).decode(),
        blob=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()))
(out/'source.json').write_text(json.dumps(dict(p=rows,m=masks),ensure_ascii=False))
